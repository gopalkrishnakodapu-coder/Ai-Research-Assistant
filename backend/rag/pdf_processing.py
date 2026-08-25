"""
Document extraction: text, page count, and a lightweight OCR fallback for
scanned PDFs (pages with ~no extractable text get rasterized and OCR'd).
Also extracts a naive reference list for the citation generator.
"""
import os
import re
import fitz  # PyMuPDF
from docx import Document as DocxDocument


def extract_from_pdf(path: str) -> dict:
    doc = fitz.open(path)
    pages_text = []
    for page in doc:
        text = page.get_text("text")
        if len(text.strip()) < 20:
            # Likely a scanned page -- OCR fallback
            text = _ocr_page(page)
        pages_text.append(text)
    full_text = "\n\n".join(pages_text)
    return {
        "text": full_text,
        "pages": pages_text,
        "num_pages": len(pages_text),
        "references": _extract_references(full_text),
    }


def _ocr_page(page) -> str:
    try:
        import pytesseract
        from PIL import Image
        import io

        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        return pytesseract.image_to_string(img)
    except Exception:
        # Tesseract not installed / OCR failed -- return empty, don't crash the pipeline
        return ""


def extract_from_docx(path: str) -> dict:
    doc = DocxDocument(path)
    paragraphs = [p.text for p in doc.paragraphs]
    full_text = "\n".join(paragraphs)
    return {
        "text": full_text,
        "pages": [full_text],  # docx has no native page concept
        "num_pages": 1,
        "references": _extract_references(full_text),
    }


def extract_from_txt(path: str) -> dict:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    return {"text": text, "pages": [text], "num_pages": 1, "references": _extract_references(text)}


def extract_document(path: str, file_type: str) -> dict:
    if file_type == "pdf":
        return extract_from_pdf(path)
    if file_type == "docx":
        return extract_from_docx(path)
    if file_type == "txt":
        return extract_from_txt(path)
    raise ValueError(f"Unsupported file type: {file_type}")


_REF_SECTION_RE = re.compile(r"(references|bibliography)\s*\n", re.IGNORECASE)
_REF_LINE_RE = re.compile(r"^\[?\d{1,3}\]?[\.\)]?\s+.+")


def _extract_references(full_text: str) -> list[str]:
    """Naive heuristic: find the References/Bibliography section and split
    into numbered/line-based entries. Good enough as a first pass -- the
    citation-generation LLM call cleans this up further."""
    match = _REF_SECTION_RE.search(full_text)
    if not match:
        return []
    tail = full_text[match.end():]
    lines = [l.strip() for l in tail.splitlines() if l.strip()]
    refs, current = [], ""
    for line in lines[:400]:  # cap to avoid runaway parsing on malformed docs
        if _REF_LINE_RE.match(line):
            if current:
                refs.append(current.strip())
            current = line
        else:
            current += " " + line
    if current:
        refs.append(current.strip())
    return refs[:200]


def detect_file_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    if ext in ("pdf", "docx", "txt"):
        return ext
    raise ValueError(f"Unsupported file extension: {ext}")
