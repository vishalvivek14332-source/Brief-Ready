import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from config.settings import settings

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024  # 5 MB upload cap
ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_PDF_MIMES = {
    "",
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
}
ALLOWED_DOCX_MIMES = {
    "",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
    "application/x-zip-compressed",
    "application/octet-stream",
}


class DocumentValidationError(Exception):
    """Raised when an uploaded file fails extension, MIME, size, or emptiness checks."""


class DocumentExtractionError(Exception):
    """Raised when a document is encrypted, corrupted, or yields no readable text."""


@dataclass
class ExtractedDocument:
    """In-memory extraction result with metadata."""

    filename: str
    file_type: str
    file_size: int
    extracted_text: str
    character_count: int
    truncated: bool = False


def sanitize_filename(raw_filename: str | None) -> str:
    """Return a safe basename without directory traversal characters."""
    base = Path(raw_filename or "").name.strip()
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base)
    return cleaned or "uploaded_document"


def _normalize_extracted_text(raw_text: str) -> str:
    """Normalize line endings and collapse excessive blank lines without altering wording."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_pdf_text(raw_bytes: bytes) -> str:
    if not raw_bytes.lstrip().startswith(b"%PDF-"):
        raise DocumentValidationError(
            "Invalid PDF file: file signature does not match a valid PDF document."
        )
    try:
        reader = PdfReader(io.BytesIO(raw_bytes))
    except PdfReadError as exc:
        raise DocumentExtractionError(
            "The uploaded PDF file appears to be corrupted or unreadable."
        ) from exc
    except Exception as exc:
        raise DocumentExtractionError(
            "Unable to read the uploaded PDF document."
        ) from exc

    if getattr(reader, "is_encrypted", False):
        raise DocumentExtractionError(
            "This PDF document is password-protected or encrypted. Please upload an unlocked PDF."
        )

    pages_text: list[str] = []
    try:
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages_text.append(page_text)
    except Exception as exc:
        raise DocumentExtractionError(
            "Failed to extract text from the PDF pages. The file may be damaged or encrypted."
        ) from exc

    return _normalize_extracted_text("\n\n".join(pages_text))


def _extract_docx_text(raw_bytes: bytes) -> str:
    # OLE2 compound binary header indicates encrypted DOCX or legacy .doc
    if raw_bytes.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        raise DocumentExtractionError(
            "This DOCX file is password-protected or uses legacy binary formatting. Please upload an unprotected .docx file."
        )

    if not raw_bytes.startswith(b"PK"):
        raise DocumentValidationError(
            "Invalid DOCX file: file signature does not match a valid Word (.docx) archive."
        )

    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            if "word/document.xml" not in zf.namelist():
                raise DocumentValidationError(
                    "Invalid DOCX file: missing Word document content."
                )
    except DocumentValidationError:
        raise
    except zipfile.BadZipFile as exc:
        raise DocumentExtractionError(
            "The uploaded DOCX file appears to be corrupted."
        ) from exc

    try:
        doc = Document(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise DocumentExtractionError(
            "Unable to open the uploaded DOCX document."
        ) from exc

    chunks: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            chunks.append(text)

    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                chunks.append(" | ".join(row_cells))

    return _normalize_extracted_text("\n\n".join(chunks))


def extract_document_text(
    raw_bytes: bytes,
    filename: str | None,
    content_type: str | None = None,
    max_chars: int | None = None,
) -> ExtractedDocument:
    """Validate and extract text from PDF or DOCX bytes strictly in memory."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            "Unsupported file type. Please upload a .pdf or .docx document."
        )

    mime = (content_type or "").split(";")[0].strip().lower()
    if ext == ".pdf" and mime not in ALLOWED_PDF_MIMES:
        raise DocumentValidationError(
            f"Invalid MIME type '{mime}' for a PDF document."
        )
    if ext == ".docx" and mime not in ALLOWED_DOCX_MIMES:
        raise DocumentValidationError(
            f"Invalid MIME type '{mime}' for a DOCX document."
        )

    file_size = len(raw_bytes)
    if file_size == 0:
        raise DocumentValidationError("The uploaded document is empty.")
    if file_size > MAX_DOCUMENT_BYTES:
        raise DocumentValidationError(
            f"File exceeds the {MAX_DOCUMENT_BYTES // (1024 * 1024)} MB size limit."
        )

    if ext == ".pdf":
        extracted = _extract_pdf_text(raw_bytes)
        file_type = "pdf"
    else:
        extracted = _extract_docx_text(raw_bytes)
        file_type = "docx"

    if not extracted or len(extracted.strip()) < settings.MIN_REQUEST_CHARS:
        raise DocumentExtractionError(
            "No readable requirement text could be extracted from this document. "
            "If this is a scanned or image-only PDF, please paste the text manually."
        )

    limit = max_chars if max_chars is not None else settings.MAX_REQUEST_CHARS
    truncated = len(extracted) > limit
    if truncated:
        extracted = extracted[:limit].rstrip()

    return ExtractedDocument(
        filename=safe_name,
        file_type=file_type,
        file_size=file_size,
        extracted_text=extracted,
        character_count=len(extracted),
        truncated=truncated,
    )
