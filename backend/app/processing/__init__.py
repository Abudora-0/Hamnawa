import zipfile
from pathlib import Path

from .model import ExtractedDocument, ProcessingError
from .pdf_extractor import extract_pdf
from .pptx_extractor import extract_pptx
from .structure import build_sections

__all__ = ["ProcessingError", "detect_file_type", "process_file"]


def detect_file_type(path: Path) -> str | None:
    """Identify a PDF or PPTX by its content, never by the file name."""
    with path.open("rb") as file:
        head = file.read(1024)
    if b"%PDF-" in head:
        return "pdf"
    if head.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(path) as archive:
                if any(name.startswith("ppt/") for name in archive.namelist()):
                    return "pptx"
        except zipfile.BadZipFile:
            return None
    return None


def process_file(
    path: Path,
    file_type: str,
    filename: str,
    language: str = "auto",
    max_pages: int = 200,
    include_notes: bool = False,
) -> tuple[ExtractedDocument, list[dict]]:
    if file_type == "pdf":
        document = extract_pdf(path, filename, language, max_pages)
    else:
        document = extract_pptx(path, filename, max_pages, include_notes)
    return document, build_sections(document.elements, document.title)
