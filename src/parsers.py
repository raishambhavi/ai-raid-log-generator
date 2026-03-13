"""
Parse meeting transcripts and notes from various formats: .txt, .docx, and raw text.
"""

from pathlib import Path


def read_text_file(path: Path) -> str:
    """Read plain text file with common encodings."""
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not decode {path} with common encodings.")


def read_docx(path: Path) -> str:
    """Extract text from a Word (.docx) document."""
    try:
        from docx import Document
    except ImportError:
        raise ImportError("python-docx is required for .docx files. Install with: pip install python-docx")
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs)


def read_pdf(path: Path) -> str:
    """Extract text from a PDF document."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError("pypdf is required for .pdf files. Install with: pip install pypdf")
    reader = PdfReader(path)
    parts = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            parts.append(text)
    return "\n".join(parts)


def load_transcript(source: str | Path) -> str:
    """
    Load transcript from file or use string as-is.
    Supports: .txt, .docx. Other extensions are treated as text if content is passed as path.
    """
    if isinstance(source, str) and len(source) > 2:
        # Check if it looks like a path
        p = Path(source)
        if p.exists() and p.is_file():
            source = p
        else:
            # Treat as raw transcript text
            return source.strip()
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return read_text_file(path).strip()
    if suffix in (".docx", ".doc"):
        if suffix == ".doc":
            raise ValueError(".doc (binary Word) is not supported. Please save as .docx or export to .txt")
        return read_docx(path).strip()
    if suffix == ".pdf":
        return read_pdf(path).strip()
    # Default: try as text
    try:
        return read_text_file(path).strip()
    except Exception:
        raise ValueError(
            f"Unsupported format: {suffix}. Use .txt, .docx, .pdf, or pass raw text."
        )
