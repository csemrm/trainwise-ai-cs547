"""Load document + chunk metadata into PostgreSQL.

One transaction per document (all-or-nothing). Re-running is idempotent: an unchanged
content hash is skipped; a changed hash replaces the document and its chunks.
Vectors are not written here; `stale_vector_ids` tells the vector step what to delete.

Usage: python -m ingestion.load [--raw corpus/raw] [--catalog corpus/catalog.json]
"""
import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import psycopg

from ingestion.chunk import Chunk, chunk_pages
from ingestion.config import connect
from ingestion.extract import clean_pages, extract_raw_pages


@dataclass(frozen=True)
class DocumentMeta:
    file_name: str
    title: str
    category: str
    topic_codes: list[str]
    version: str = "1.0"


@dataclass
class LoadResult:
    file_name: str
    status: str  # inserted | replaced | skipped | error
    chunks: int = 0
    stale_vector_ids: list[str] = field(default_factory=list)
    error: str | None = None


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def upsert_topics(conn: psycopg.Connection, topics: list[dict]) -> None:
    with conn.transaction():
        for t in topics:
            conn.execute(
                """INSERT INTO topics (topic_code, title, category) VALUES (%s, %s, %s)
                   ON CONFLICT (topic_code) DO UPDATE SET title = EXCLUDED.title, category = EXCLUDED.category""",
                (t["code"], t["title"], t["category"]),
            )


def load_document(
    conn: psycopg.Connection,
    meta: DocumentMeta,
    file_path: str,
    content_hash: str,
    chunks: list[Chunk],
) -> LoadResult:
    """Atomically insert (or replace) one document with its chunks and topic links.
    Raises on any failure; the transaction is rolled back and nothing is left behind."""
    with conn.transaction():
        # serialize concurrent loads of the same document
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (file_path,))
        row = conn.execute(
            "SELECT document_id, content_hash FROM documents WHERE file_path = %s", (file_path,)
        ).fetchone()
        stale: list[str] = []
        status = "inserted"
        if row:
            if row[1] == content_hash:
                return LoadResult(meta.file_name, "skipped")
            stale = [
                r[0]
                for r in conn.execute(
                    "SELECT vector_id FROM document_chunks WHERE document_id = %s", (row[0],)
                )
            ]
            conn.execute("DELETE FROM documents WHERE document_id = %s", (row[0],))  # cascades to chunks
            status = "replaced"

        document_id = conn.execute(
            """INSERT INTO documents (title, category, file_path, version, content_hash)
               VALUES (%s, %s, %s, %s, %s) RETURNING document_id""",
            (meta.title, meta.category, file_path, meta.version, content_hash),
        ).fetchone()[0]

        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO document_chunks
                   (document_id, chunk_index, page_number, section_label, text, vector_id)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [
                    (document_id, c.chunk_index, c.page_number, c.section_label, c.text, c.vector_id)
                    for c in chunks
                ],
            )

        linked = conn.execute(
            """INSERT INTO document_topics (document_id, topic_id)
               SELECT %s, topic_id FROM topics WHERE topic_code = ANY(%s)""",
            (document_id, meta.topic_codes),
        ).rowcount
        if linked != len(set(meta.topic_codes)):
            raise ValueError(f"unknown topic code in {meta.topic_codes} for {meta.file_name}")

    return LoadResult(meta.file_name, status, len(chunks), stale)


def ingest_catalog(conn: psycopg.Connection, catalog_path: str, raw_dir: str) -> list[LoadResult]:
    catalog = json.loads(Path(catalog_path).read_text())
    upsert_topics(conn, catalog["topics"])
    results: list[LoadResult] = []
    for doc in catalog["documents"]:
        meta = DocumentMeta(
            file_name=doc["file"],
            title=doc["title"],
            category=doc["category"],
            topic_codes=doc["topics"],
            version=catalog["version"],
        )
        pdf = Path(raw_dir) / doc["file"]
        try:
            if not pdf.is_file():
                raise FileNotFoundError(f"{pdf} (run corpus/download.sh)")
            chunks = chunk_pages(clean_pages(extract_raw_pages(pdf)), pdf.stem)
            if not chunks:
                raise ValueError("no text extracted")
            results.append(load_document(conn, meta, f"corpus/raw/{pdf.name}", sha256_file(pdf), chunks))
        except Exception as exc:  # record and continue; failed document was rolled back
            results.append(LoadResult(meta.file_name, "error", error=f"{type(exc).__name__}: {exc}"))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--raw", default="corpus/raw")
    parser.add_argument("--catalog", default="corpus/catalog.json")
    args = parser.parse_args()

    with connect() as conn:
        results = ingest_catalog(conn, args.catalog, args.raw)
    for r in results:
        detail = r.error or f"chunks={r.chunks}" + (f" stale_vectors={len(r.stale_vector_ids)}" if r.stale_vector_ids else "")
        print(f"{r.status:9s} {r.file_name:58s} {detail}")
    failed = sum(r.status == "error" for r in results)
    print(f"{len(results) - failed} ok, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
