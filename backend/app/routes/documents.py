import hashlib
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

from ..config import Settings
from ..database import get_db
from ..processing import ProcessingError, detect_file_type, process_file
from ..repository import delete_document, get_live_document, save_document, serialize_document

logger = logging.getLogger(__name__)
router = APIRouter()

# Parsing runs in its own thread so a slow file can be stopped waiting on.
executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="parser")

LANGUAGES = {"auto", "en", "ur"}
CHUNK_SIZE = 1024 * 1024
NOT_FOUND = "This document is no longer available. Please upload it again."


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


@router.post("/documents", status_code=201)
def upload_document(
    file: UploadFile = File(...),
    language: str = Form("auto"),
    notes: bool = Form(False),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if language not in LANGUAGES:
        raise HTTPException(400, "The document language must be auto, en, or ur.")

    document_id = str(uuid.uuid4())
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    temporary_path = settings.upload_dir / f"{document_id}.upload"
    try:
        fingerprint = _store_upload(file, temporary_path, settings.max_upload_bytes)
        file_type = detect_file_type(temporary_path)
        if file_type is None:
            raise HTTPException(400, "Please choose a PDF or PPTX file.")
        storage_path = temporary_path.with_suffix(f".{file_type}")
        temporary_path.replace(storage_path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise

    filename = file.filename or f"document.{file_type}"
    try:
        extracted, sections = executor.submit(
            process_file,
            storage_path,
            file_type,
            filename,
            language,
            settings.max_pages,
            notes,
        ).result(timeout=settings.processing_timeout_seconds)
        document = save_document(
            db,
            document_id=document_id,
            title=extracted.title,
            original_filename=filename,
            fingerprint=fingerprint,
            file_type=file_type,
            page_count=extracted.page_count,
            storage_path=storage_path,
            sections=sections,
            retention_hours=settings.retention_hours,
        )
    except ProcessingError as error:
        storage_path.unlink(missing_ok=True)
        raise HTTPException(400, str(error)) from error
    except TimeoutError as error:
        storage_path.unlink(missing_ok=True)
        logger.warning("Processing %s timed out", document_id)
        raise HTTPException(500, "Processing took too long. Please try a smaller file.") from error
    except Exception as error:
        storage_path.unlink(missing_ok=True)
        # Log the failure type only; document text never goes to the logs.
        logger.error("Processing %s failed: %s", document_id, type(error).__name__)
        raise HTTPException(500, "Processing failed. Please try again.") from error

    logger.info("Processed document %s: %s, %s pages", document_id, file_type, extracted.page_count)
    return serialize_document(db, document)


def _store_upload(file: UploadFile, path: Path, max_bytes: int) -> str:
    """Copy the upload under a random name, enforce the size limit and return its SHA-256."""
    digest = hashlib.sha256()
    size = 0
    with path.open("wb") as output:
        while chunk := file.file.read(CHUNK_SIZE):
            size += len(chunk)
            if size > max_bytes:
                raise HTTPException(413, f"The file must be {max_bytes // (1024 * 1024)} MB or smaller.")
            digest.update(chunk)
            output.write(chunk)
    if size == 0:
        raise HTTPException(400, "This file is empty.")
    return digest.hexdigest()


@router.get("/documents/{document_id}")
def read_document(document_id: str, db: Session = Depends(get_db)):
    document = get_live_document(db, document_id)
    if document is None:
        raise HTTPException(404, NOT_FOUND)
    return serialize_document(db, document)


@router.delete("/documents/{document_id}", status_code=204)
def remove_document(document_id: str, db: Session = Depends(get_db)):
    document = get_live_document(db, document_id)
    if document is not None:
        delete_document(db, document)
    return Response(status_code=204)
