from typing import List, Dict, Tuple


def _split(text: str, separators: List[str], chunk_size: int, overlap: int) -> List[str]:
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    sep = separators[0] if separators else ""
    parts = text.split(sep) if sep else list(text)

    chunks: List[str] = []
    current = ""
    for part in parts:
        candidate = current + sep + part if current else part
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current.strip())
            if len(part) > chunk_size and len(separators) > 1:
                chunks.extend(_split(part, separators[1:], chunk_size, overlap))
                current = ""
            else:
                current = part
    if current.strip():
        chunks.append(current.strip())

    if overlap > 0 and len(chunks) > 1:
        overlapped = [chunks[0]]
        for i in range(1, len(chunks)):
            prev_tail = chunks[i - 1][-overlap:]
            overlapped.append((prev_tail + " " + chunks[i]).strip())
        return overlapped
    return chunks


def split_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    separators = ["\n\n", "\n", ". ", " "]
    return _split(text, separators, chunk_size, overlap)


def chunk_document(pages: List[Tuple[int, str]], chunk_size: int, overlap: int) -> List[Dict]:
    results = []
    for page_num, text in pages:
        if not text.strip():
            continue
        for chunk in split_text(text, chunk_size, overlap):
            if chunk.strip():
                results.append({"text": chunk, "page": page_num})
    return results
