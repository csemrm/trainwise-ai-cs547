"""Read-only status queries for the admin page (kept separate from Streamlit so they are unit-tested)."""
from dataclasses import dataclass

import psycopg


@dataclass(frozen=True)
class DocumentRow:
    document_id: int
    title: str
    category: str
    version: str
    hash_prefix: str
    ingested_at: str
    chunks: int


@dataclass(frozen=True)
class Status:
    documents: list[DocumentRow]
    chunk_count: int
    vector_count: int
    question_count: int

    @property
    def in_sync(self) -> bool:
        """True when every chunk in PostgreSQL has exactly one vector (and no stale vectors remain)."""
        return self.chunk_count == self.vector_count


def collect_status(conn: psycopg.Connection, collection) -> Status:
    rows = conn.execute(
        """SELECT d.document_id, d.title, d.category, d.version, left(d.content_hash, 12),
                  to_char(d.ingested_at, 'YYYY-MM-DD HH24:MI'), count(c.chunk_id)
           FROM documents d LEFT JOIN document_chunks c USING (document_id)
           GROUP BY d.document_id ORDER BY d.document_id"""
    ).fetchall()
    questions = conn.execute("SELECT count(*) FROM questions").fetchone()[0]
    docs = [DocumentRow(*r) for r in rows]
    return Status(docs, sum(d.chunks for d in docs), collection.count(), questions)
