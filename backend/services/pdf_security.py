from pathlib import Path
import fitz  # PyMuPDF


def is_pdf_encrypted(pdf_path: Path) -> bool:
    """Return True if the PDF requires a password to open."""
    with fitz.open(pdf_path) as doc:
        return bool(doc.needs_pass)


def verify_pdf_password(pdf_path: Path, password: str) -> bool:
    """Validate a PDF password without persisting it."""
    with fitz.open(pdf_path) as doc:
        if not doc.needs_pass:
            return True
        return bool(doc.authenticate(password))
