import hashlib
from dataclasses import dataclass
from typing import Optional

@dataclass
class Chunk:
    chunk_id: str
    doc_type: str
    source_name: str
    page: Optional[int]
    section: Optional[str]
    chunk_index: int
    text: str
    char_start: Optional[int] = None
    char_end: Optional[int] = None

def _normalize_text(text: str) -> str:
    # Lowercase, collapse whitespace, strip
    return " ".join(text.lower().split())

def generate_chunk_id(source_name, page, chunk_index, text, target_words, overlap_words):
    norm_text = _normalize_text(text)
    key = f"{source_name}|{page}|{chunk_index}|{norm_text}|{target_words}|{overlap_words}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]

def extract_headings(page_text: str) -> Optional[str]:
    # Heuristic: lines that are short, title-cased, or end with ":"
    lines = [l.strip() for l in page_text.splitlines() if l.strip()]
    for line in lines:
        if len(line) < 80 and (line.istitle() or line.endswith(":")):
            return line
    return None

def chunk_page_text(
    page_text: str,
    *,
    target_words: int = 350,
    overlap_words: int = 60,
    source_name: str = "",
    doc_type: str = "",
    page: Optional[int] = None,
    section: Optional[str] = None
) -> list[Chunk]:
    """
    API-ready: Chunk a page of text into overlapping word windows.
    Args:
        page_text: str, the text of the page
        target_words: int, target number of words per chunk
        overlap_words: int, number of words to overlap between chunks
        source_name: str, document name
        doc_type: str, "plan" or "regulation"
        page: int or None, page number
        section: str or None, section/heading
    Returns:
        list of Chunk dataclass instances
    """
    words = page_text.split()
    if not words:
        return []
    out = []
    start = 0
    char_idx = 0
    while start < len(words):
        end = min(len(words), start + target_words)
        chunk_words = words[start:end]
        chunk_text = " ".join(chunk_words)
        # Find char_start/char_end in original text (best-effort)
        if chunk_text:
            idx_in_text = page_text.find(chunk_words[0], char_idx)
            char_start = idx_in_text if idx_in_text != -1 else None
            char_end = char_start + len(chunk_text) if char_start is not None else None
            char_idx = char_end if char_end is not None else char_idx
        else:
            char_start = char_end = None
        chunk_id = generate_chunk_id(
            source_name, page, len(out), chunk_text, target_words, overlap_words
        )
        out.append(
            Chunk(
                chunk_id=chunk_id,
                doc_type=doc_type,
                source_name=source_name,
                page=page,
                section=section,
                chunk_index=len(out),
                text=chunk_text,
                char_start=char_start,
                char_end=char_end,
            )
        )
        if end == len(words):
            break
        start = max(0, end - overlap_words)
    return out
