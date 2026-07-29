"""Document text extraction.

Supports PDF, DOCX, TXT and raw email (.eml/.msg-as-text) content. No OCR is
performed - this extracts the embedded text layer only, which is sufficient for
the digital complaint documents this system ingests.
"""
from __future__ import annotations

import io
from email import message_from_bytes
from email import policy

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ExtractionError(RuntimeError):
    """Raised when a document cannot be read."""


def extract_text(filename: str, data: bytes) -> str:
    """Dispatch to the correct extractor based on file extension."""
    ext = _extension(filename)
    if ext not in settings.allowed_extensions:
        raise ExtractionError(
            f"Unsupported file type '{ext}'. "
            f"Allowed: {', '.join(settings.allowed_extensions)}"
        )

    logger.info("Extracting text from %s (%s bytes)", filename, len(data))

    if ext == ".pdf":
        text = _extract_pdf(data)
    elif ext == ".docx":
        text = _extract_docx(data)
    elif ext in (".eml", ".msg"):
        text = _extract_email(data)
    else:  # .txt and any plain-text fallback
        text = _extract_txt(data)

    text = text.strip()
    if not text:
        raise ExtractionError(
            "No readable text found in the document (scanned images require OCR, "
            "which is not enabled)."
        )
    return text


# --------------------------------------------------------------------------- #
# Per-format extractors
# --------------------------------------------------------------------------- #
def _extract_pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise ExtractionError("pypdf is not installed.") from exc

    reader = PdfReader(io.BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages)


def _extract_docx(data: bytes) -> str:
    try:
        import docx  # python-docx
    except ImportError as exc:  # pragma: no cover
        raise ExtractionError("python-docx is not installed.") from exc

    document = docx.Document(io.BytesIO(data))
    parts: list[str] = [p.text for p in document.paragraphs]

    # Include table cell text - complaint forms often embed data in tables.
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _extract_email(data: bytes) -> str:
    msg = message_from_bytes(data, policy=policy.default)
    header_lines = []
    for header in ("From", "To", "Date", "Subject"):
        value = msg.get(header)
        if value:
            header_lines.append(f"{header}: {value}")

    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body += part.get_content()
    else:
        body = msg.get_content()

    return "\n".join(header_lines) + "\n\n" + (body or "")


def _extract_txt(data: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _extension(filename: str) -> str:
    idx = filename.rfind(".")
    return filename[idx:].lower() if idx != -1 else ""
