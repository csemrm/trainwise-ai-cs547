"""Sentence-aware, token-bounded chunking with overlap. Chunks never cross pages,
so every chunk cites exactly one page."""
import re
from dataclasses import dataclass

import tiktoken

from ingestion.extract import Page

_ENC = tiktoken.get_encoding("cl100k_base")  # token counter only; approximate for other models
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")

DEFAULT_MAX_TOKENS = 450
DEFAULT_OVERLAP_TOKENS = 75


@dataclass(frozen=True)
class Chunk:
    chunk_index: int
    page_number: int
    section_label: str | None
    text: str
    token_count: int
    vector_id: str  # stable id shared with ChromaDB: "<doc_slug>-<chunk_index:05d>"


def count_tokens(text: str) -> int:
    return len(_ENC.encode(text))


def _sentences(text: str, max_tokens: int) -> list[str]:
    out: list[str] = []
    for sentence in (s.strip() for s in _SENTENCE_SPLIT.split(text)):
        if not sentence:
            continue
        if count_tokens(sentence) <= max_tokens:
            out.append(sentence)
        else:  # no sentence boundaries (tables, code): hard split on tokens
            ids = _ENC.encode(sentence)
            out.extend(_ENC.decode(ids[i : i + max_tokens]) for i in range(0, len(ids), max_tokens))
    return out


def chunk_text(
    text: str,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> list[str]:
    if overlap_tokens >= max_tokens:
        raise ValueError("overlap_tokens must be smaller than max_tokens")
    sentences = _sentences(text, max_tokens)
    counts = [count_tokens(s) for s in sentences]
    n = len(sentences)
    chunks: list[str] = []
    start = 0
    while start < n:
        end, total = start, 0
        while end < n and (end == start or total + counts[end] <= max_tokens):
            total += counts[end]
            end += 1
        chunks.append(" ".join(sentences[start:end]))
        if end >= n:
            break
        # carry whole trailing sentences (<= overlap_tokens) into the next chunk
        back, carried = end, 0
        while back > start + 1 and carried + counts[back - 1] <= overlap_tokens:
            back -= 1
            carried += counts[back]
        start = back
    return chunks


def chunk_pages(
    pages: list[Page],
    doc_slug: str,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in pages:
        for text in chunk_text(page.text, max_tokens, overlap_tokens):
            index = len(chunks)
            chunks.append(
                Chunk(
                    chunk_index=index,
                    page_number=page.number,
                    section_label=page.section,
                    text=text,
                    token_count=count_tokens(text),
                    vector_id=f"{doc_slug}-{index:05d}",
                )
            )
    return chunks
