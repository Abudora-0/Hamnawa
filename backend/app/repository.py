import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from .models import ContentBlock, Document, Section

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    # Stored as naive UTC so MySQL DATETIME and SQLite behave the same.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def save_document(
    db: Session,
    *,
    document_id: str,
    title: str,
    original_filename: str,
    fingerprint: str,
    file_type: str,
    page_count: int,
    storage_path: Path,
    sections: list[dict],
    retention_hours: int,
) -> Document:
    now = utc_now()
    document = Document(
        id=document_id,
        title=title[:255],
        original_filename=original_filename[:255],
        fingerprint=fingerprint,
        file_type=file_type,
        page_count=page_count,
        storage_path=str(storage_path),
        status="ready",
        created_at=now,
        expires_at=now + timedelta(hours=retention_hours),
    )
    _add_sections(document, sections, parent=None)
    db.add(document)
    db.commit()
    return document


def _add_sections(document: Document, sections: list[dict], parent: Section | None) -> None:
    for order_no, data in enumerate(sections, start=1):
        section = Section(
            title=data["title"][:500],
            level=data["level"],
            order_no=order_no,
            start_location=data["location"],
            parent=parent,
        )
        section.blocks = [
            ContentBlock(
                kind=block["kind"],
                text=block["text"],
                location=block["location"],
                order_no=block_order,
            )
            for block_order, block in enumerate(data["blocks"], start=1)
        ]
        document.sections.append(section)
        _add_sections(document, data["children"], parent=section)


def get_live_document(db: Session, document_id: str) -> Document | None:
    document = db.get(Document, document_id)
    if document is None or document.expires_at <= utc_now():
        return None
    return document


def delete_document(db: Session, document: Document) -> None:
    _remove_file(Path(document.storage_path))
    db.delete(document)
    db.commit()


def serialize_document(db: Session, document: Document) -> dict:
    sections = db.scalars(
        select(Section)
        .where(Section.document_id == document.id)
        .options(selectinload(Section.blocks))
    ).all()
    children: dict[int | None, list[Section]] = {}
    for section in sections:
        children.setdefault(section.parent_id, []).append(section)
    for siblings in children.values():
        siblings.sort(key=lambda section: section.order_no)

    # Ids are numbered in reading order, so the same file always gets the same ids.
    counters = {"section": 0, "block": 0}

    def build(section: Section) -> dict:
        counters["section"] += 1
        data = {
            "id": counters["section"],
            "title": section.title,
            "level": section.level,
            "location": section.start_location,
            "blocks": [],
            "children": [],
        }
        for block in section.blocks:
            counters["block"] += 1
            data["blocks"].append(
                {
                    "id": counters["block"],
                    "kind": block.kind,
                    "text": block.text,
                    "location": block.location,
                }
            )
        data["children"] = [build(child) for child in children.get(section.id, [])]
        return data

    return {
        "id": document.id,
        "title": document.title,
        "file_type": document.file_type,
        "page_count": document.page_count,
        "status": document.status,
        "fingerprint": document.fingerprint,
        "created_at": _iso(document.created_at),
        "expires_at": _iso(document.expires_at),
        "sections": [build(section) for section in children.get(None, [])],
    }


def _iso(value: datetime) -> str:
    return value.replace(microsecond=0).isoformat() + "Z"


def cleanup_expired(session_factory: sessionmaker[Session], upload_dir: Path, speech_cache_dir: Path, retention_hours: int) -> int:
    """Delete expired documents, their files and old cached speech. Returns the document count."""
    with session_factory() as db:
        expired = db.scalars(
            select(Document).where(Document.expires_at < utc_now())
        ).all()
        for document in expired:
            _remove_file(Path(document.storage_path))
            db.delete(document)
        db.commit()

    cutoff = utc_now().timestamp() - retention_hours * 3600
    if speech_cache_dir.exists():
        for path in speech_cache_dir.glob("*.mp3"):
            if path.stat().st_mtime < cutoff:
                _remove_file(path)

    _remove_orphan_files(session_factory, upload_dir, cutoff)
    if expired:
        logger.info("Deleted %s expired documents", len(expired))
    return len(expired)


def _remove_orphan_files(session_factory: sessionmaker[Session], upload_dir: Path, cutoff: float) -> None:
    # Files left behind by a crash during processing have no database row.
    if not upload_dir.exists():
        return
    with session_factory() as db:
        known = {Path(path).name for path in db.scalars(select(Document.storage_path))}
    for path in upload_dir.iterdir():
        if path.is_file() and path.name not in known and path.stat().st_mtime < cutoff:
            _remove_file(path)


def _remove_file(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning("Could not delete %s", path.name)
