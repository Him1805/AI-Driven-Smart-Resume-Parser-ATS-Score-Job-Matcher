"""
Secure file upload handler: validation, storage, and text extraction
from PDF, DOCX, DOC, TXT, and RTF files.
"""
import os
import uuid
import logging
import chardet
from flask import current_app
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
    "txt": "text/plain",
    "rtf": "application/rtf",
}


def allowed_file(filename: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_uploaded_file(file_obj) -> dict:
    """
    Validate, rename (UUID), and persist the uploaded file.
    Returns a dict with keys: filename, original_filename, file_path, file_type, file_size.
    Raises ValueError on invalid input.
    """
    original_filename = secure_filename(file_obj.filename)
    if not original_filename:
        raise ValueError("No file selected.")

    if not allowed_file(original_filename):
        raise ValueError(
            f"Unsupported file type. Allowed types: "
            f"{', '.join(current_app.config['ALLOWED_EXTENSIONS']).upper()}"
        )

    ext = original_filename.rsplit(".", 1)[-1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    file_path = os.path.join(upload_folder, unique_name)

    file_obj.save(file_path)
    file_size = os.path.getsize(file_path)

    if file_size > current_app.config["MAX_CONTENT_LENGTH"]:
        os.remove(file_path)
        raise ValueError("File exceeds the 10 MB size limit.")

    return {
        "filename": unique_name,
        "original_filename": original_filename,
        "file_path": file_path,
        "file_type": ext,
        "file_size": file_size,
    }


def extract_text_from_file(file_path: str, file_type: str) -> str:
    """
    Extract plain text from a resume file.
    Returns raw text string.
    """
    ext = file_type.lower()
    try:
        if ext == "pdf":
            return _extract_pdf(file_path)
        elif ext == "docx":
            return _extract_docx(file_path)
        elif ext == "doc":
            return _extract_doc(file_path)
        elif ext == "txt":
            return _extract_txt(file_path)
        elif ext == "rtf":
            return _extract_rtf(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    except Exception as exc:
        logger.error("Text extraction failed for %s: %s", file_path, exc)
        raise


# ── Individual extractors ────────────────────────────────────────────────────

def _extract_pdf(path: str) -> str:
    """Try pdfplumber first (better layout), fall back to PyMuPDF."""
    text = ""
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            pages = []
            for page in pdf.pages:
                pg_text = page.extract_text()
                if pg_text:
                    pages.append(pg_text)
            text = "\n".join(pages)
    except Exception as e:
        logger.warning("pdfplumber failed (%s), trying PyMuPDF", e)

    if not text.strip():
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(path)
            pages = [page.get_text() for page in doc]
            text = "\n".join(pages)
            doc.close()
        except Exception as e2:
            logger.error("PyMuPDF also failed: %s", e2)
            raise RuntimeError("Could not extract text from PDF.") from e2

    return text.strip()


def _extract_docx(path: str) -> str:
    from docx import Document
    doc = Document(path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    # Also extract from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text.strip())
    return "\n".join(paragraphs)


def _extract_doc(path: str) -> str:
    """
    Attempt to convert legacy .doc to text via python-docx (some .doc files work),
    then fall back to antiword or unoconv CLI tools if present.
    """
    # Try python-docx first (sometimes works with .doc)
    try:
        return _extract_docx(path)
    except Exception:
        pass

    # Try antiword
    try:
        import subprocess
        result = subprocess.run(
            ["antiword", path], capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (FileNotFoundError, Exception):
        pass

    # Try unoconv
    try:
        import subprocess, tempfile
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp:
            tmp_path = tmp.name
        result = subprocess.run(
            ["unoconv", "-f", "txt", "-o", tmp_path, path],
            capture_output=True, timeout=60,
        )
        if os.path.exists(tmp_path):
            with open(tmp_path, "rb") as f:
                raw = f.read()
            os.unlink(tmp_path)
            encoding = chardet.detect(raw)["encoding"] or "utf-8"
            return raw.decode(encoding, errors="replace").strip()
    except (FileNotFoundError, Exception):
        pass

    raise RuntimeError(
        "Could not read .doc file. Please convert to .docx or .pdf and re-upload."
    )


def _extract_txt(path: str) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    encoding = chardet.detect(raw)["encoding"] or "utf-8"
    return raw.decode(encoding, errors="replace").strip()


def _extract_rtf(path: str) -> str:
    from striprtf.striprtf import rtf_to_text
    with open(path, "rb") as f:
        raw = f.read()
    encoding = chardet.detect(raw)["encoding"] or "utf-8"
    rtf_content = raw.decode(encoding, errors="replace")
    return rtf_to_text(rtf_content).strip()


def delete_file(file_path: str) -> bool:
    """Safely remove a stored resume file."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
    except Exception as e:
        logger.error("Could not delete file %s: %s", file_path, e)
    return False
