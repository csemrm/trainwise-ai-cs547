"""Add a user-supplied PDF to the corpus: validate it, save it into corpus/raw and register it in catalog.json.

Loading and indexing stay separate admin steps (``ingestion.load`` / ``ingestion.index``). Existing files are never
overwritten, and the catalog is rewritten atomically in the same one-document-per-line layout it already uses.
"""
import json
import os
import re
import tempfile
from pathlib import Path

import fitz  # PyMuPDF

MAX_BYTES = 50 * 1024 * 1024
# Must match the CHECK constraint on documents.category in database/sql/01_schema.sql.
CATEGORIES = ("exam_guide", "overview", "security", "pricing", "adoption", "well_architected")


def slugify(name: str) -> str:
    """Lower-case ``[a-z0-9-]`` slug (no extension, no path parts); raises if nothing usable is left."""
    stem = Path(name.replace("\\", "/")).name
    if stem.lower().endswith(".pdf"):
        stem = stem[:-4]
    slug = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")[:80].strip("-")
    if not slug:
        raise ValueError("Could not derive a safe file name; use letters or digits in the name")
    return slug


def validate_pdf(data: bytes) -> int:
    """Return the page count, or raise ValueError if ``data`` is not a readable, non-empty PDF."""
    if len(data) > MAX_BYTES:
        raise ValueError("File is larger than the 50 MB limit")
    if not data.startswith(b"%PDF"):
        raise ValueError("File is not a PDF")
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                raise ValueError("PDF is password protected")
            if doc.page_count == 0:
                raise ValueError("PDF has no pages")
            if not any(page.get_text().strip() for page in doc):
                raise ValueError("PDF has no extractable text (scanned images are not supported)")
            return doc.page_count
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"PDF could not be read ({type(exc).__name__})") from exc


def _dump(catalog: dict) -> str:
    topics = ",\n".join("    " + json.dumps(t, ensure_ascii=False) for t in catalog["topics"])
    docs = ",\n".join("    " + json.dumps(d, ensure_ascii=False) for d in catalog["documents"])
    return (f'{{\n  "version": {json.dumps(catalog["version"])},\n  "topics": [\n{topics}\n  ],\n'
            f'  "documents": [\n{docs}\n  ]\n}}\n')


def _atomic_write(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".part")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def add_pdf(data: bytes, file_stem: str, title: str, category: str, topics: list[str],
            raw_dir: str | Path, catalog_path: str | Path) -> str:
    """Validate and register one PDF; returns the stored file name. Raises ValueError on any bad input."""
    title = title.strip()
    if not title or len(title) > 200:
        raise ValueError("Title is required (max 200 characters)")
    if category not in CATEGORIES:
        raise ValueError(f"Category must be one of {', '.join(CATEGORIES)}")
    if not topics:
        raise ValueError("Pick at least one topic")
    file_name = f"{slugify(file_stem)}.pdf"
    raw, catalog_file = Path(raw_dir), Path(catalog_path)
    catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    known = {t["code"] for t in catalog["topics"]}
    if not set(topics) <= known:
        raise ValueError(f"Unknown topic code(s): {sorted(set(topics) - known)}")
    if any(d["file"] == file_name for d in catalog["documents"]) or (raw / file_name).exists():
        raise ValueError(f"{file_name} already exists in the corpus; rename the file")
    validate_pdf(data)
    raw.mkdir(parents=True, exist_ok=True)
    (raw / file_name).write_bytes(data)
    catalog["documents"].append({"file": file_name, "title": title, "category": category, "topics": list(topics)})
    try:
        _atomic_write(catalog_file, _dump(catalog))
    except BaseException:
        (raw / file_name).unlink(missing_ok=True)  # keep PDF and catalog consistent
        raise
    return file_name
