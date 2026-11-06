"""PDF text extraction and cleaning that preserves page provenance."""
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf

_PAGE_NUMBER = re.compile(r"^\d{1,4}$")
_WHITESPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class Page:
    number: int  # 1-based physical PDF page (not the printed page label)
    text: str
    section: str | None  # running footer title (e.g. "SEC02-BP03 Store and use secrets securely")


def extract_raw_pages(path: str | Path) -> list[str]:
    with pymupdf.open(path) as doc:
        return [page.get_text() for page in doc]


def clean_pages(
    raw_pages: list[str], header_lines: int = 3, header_ratio: float = 0.3
) -> list[Page]:
    """Drop repeated running headers, split off footer (section title + page number),
    normalize ligatures (NFKC: 'ﬁ' -> 'fi') and whitespace. Empty pages are skipped."""
    pages_lines = [
        [ln.strip() for ln in unicodedata.normalize("NFKC", text).splitlines() if ln.strip()]
        for text in raw_pages
    ]
    # a line that repeats near the top of many pages is a running header
    counts = Counter(ln for lines in pages_lines for ln in set(lines[:header_lines]))
    threshold = max(3, header_ratio * len(raw_pages))
    headers = {ln for ln, c in counts.items() if c >= threshold}

    pages: list[Page] = []
    for index, lines in enumerate(pages_lines, start=1):
        body = [ln for ln in lines[:header_lines] if ln not in headers] + lines[header_lines:]
        section = None
        if body and _PAGE_NUMBER.match(body[-1]):
            body.pop()
            if body and len(body[-1]) <= 100 and not body[-1].endswith((".", ":", ",", ";")):
                section = body.pop()
        text = _WHITESPACE.sub(" ", " ".join(body)).strip()
        if text:
            pages.append(Page(number=index, text=text, section=section))
    return pages
