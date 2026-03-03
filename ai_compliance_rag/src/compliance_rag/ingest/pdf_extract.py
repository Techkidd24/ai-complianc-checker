"""
PDF extraction utility.

Responsible for extracting text and metadata from PDF files (bytes or file-like objects).
Reads PDF input; outputs dict with pages and optional metadata.
"""

import logging
from typing import List, Dict, Optional
from pypdf import PdfReader
from pypdf.errors import PdfReadError

def extract_pdf_pages(
    pdf_bytes,
    include_metadata: bool = False
) -> Dict[str, object]:
    """
    API-ready: Extracts text from each page of a PDF file (from bytes or file-like object).

    Args:
        pdf_bytes: bytes or file-like object (not a file path).
        include_metadata (bool): Whether to include PDF metadata (title, author, etc.).

    Returns:
        dict: {
            "pages": List[{"page": int, "text": str}],
            "metadata": dict (optional, if include_metadata=True)
        }
    """
    result = {}
    try:
        # Accept both bytes and file-like objects
        if hasattr(pdf_bytes, "read"):
            reader = PdfReader(pdf_bytes)
        else:
            import io
            reader = PdfReader(io.BytesIO(pdf_bytes))
        pages = []
        for i, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            
            text = " ".join(text.split())
            if text:
                pages.append({"page": i, "text": text})
        result["pages"] = pages

        if include_metadata:
            meta = {}
            if reader.metadata:
                for k, v in reader.metadata.items():
                    if v:
                        meta[k] = str(v)
            result["metadata"] = meta

    except (PdfReadError, Exception) as e:
        logging.error(f"Failed to extract PDF: {e}")
        result["pages"] = []
        if include_metadata:
            result["metadata"] = {}

    return result
