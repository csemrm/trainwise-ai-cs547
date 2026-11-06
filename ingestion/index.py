"""Embed chunks from PostgreSQL into ChromaDB, keyed by document_chunks.vector_id.

Idempotent: only chunks that are missing from Chroma, or whose text changed (text_sha
differs), are embedded; vectors for chunks no longer in PostgreSQL are deleted.

Usage: python -m ingestion.index
"""
import hashlib
import sys
from dataclasses import dataclass

import psycopg

from ingestion.config import connect
from retrieval.embed import BATCH_SIZE, Embedder, OpenAIEmbedder
from retrieval.vector_store import get_collection


@dataclass
class IndexResult:
    added: int = 0
    deleted: int = 0
    unchanged: int = 0


def text_sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def index_chunks(conn: psycopg.Connection, collection, embedder: Embedder) -> IndexResult:
    rows = conn.execute(
        "SELECT vector_id, chunk_id, document_id, text FROM document_chunks ORDER BY chunk_id"
    ).fetchall()
    wanted = {r[0]: r for r in rows}
    existing = collection.get(include=["metadatas"])
    indexed = {i: (m or {}).get("text_sha") for i, m in zip(existing["ids"], existing["metadatas"], strict=True)}

    stale = [i for i in indexed if i not in wanted]
    for i in range(0, len(stale), 500):
        collection.delete(ids=stale[i : i + 500])

    todo = [r for r in rows if indexed.get(r[0]) != text_sha(r[3])]
    for i in range(0, len(todo), BATCH_SIZE):
        batch = todo[i : i + BATCH_SIZE]
        collection.upsert(
            ids=[r[0] for r in batch],
            embeddings=embedder.embed([r[3] for r in batch]),
            metadatas=[{"chunk_id": r[1], "document_id": r[2], "text_sha": text_sha(r[3])} for r in batch],
        )
    return IndexResult(added=len(todo), deleted=len(stale), unchanged=len(rows) - len(todo))


def main() -> int:
    embedder = OpenAIEmbedder()
    collection = get_collection(embedder.model)
    with connect() as conn:
        result = index_chunks(conn, collection, embedder)
    print(f"model={embedder.model} added={result.added} deleted={result.deleted} "
          f"unchanged={result.unchanged} total_in_chroma={collection.count()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
