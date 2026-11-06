import uuid
from collections import namedtuple
from pathlib import Path

import psycopg
import pytest

from ingestion.config import connect
from ingestion.index import index_chunks
from ingestion.load import DocumentMeta, load_document, upsert_topics
from retrieval.vector_store import get_collection
from tests.fakes import SECURITY_TEXTS, FakeEmbedder, make_chunks

Corpus = namedtuple("Corpus", "db embedder collection")

SQL_DIR = Path(__file__).resolve().parent.parent / "database" / "sql"


@pytest.fixture
def db():
    """Connection pinned to a throwaway schema with the real DDL; dropped afterwards."""
    try:
        conn = connect()
    except psycopg.OperationalError:
        pytest.skip("PostgreSQL not available (docker compose up -d)")
    schema = f"test_{uuid.uuid4().hex[:8]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}")
    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        conn.execute(sql_file.read_text())
    yield conn
    conn.execute("SET search_path TO public")
    conn.execute(f"DROP SCHEMA {schema} CASCADE")
    conn.close()


@pytest.fixture
def corpus(db, tmp_path):
    """Two small documents (3 + 25 chunks) loaded into the throwaway schema and indexed with the fake embedder."""
    upsert_topics(db, [{"code": "T1", "title": "Security", "category": "exam_domain"}])
    load_document(db, DocumentMeta("sec.pdf", "Security Doc", "security", ["T1"]), "corpus/raw/sec.pdf",
                  "a" * 64, make_chunks(SECURITY_TEXTS, "sec"))
    long_texts = [f"Pricing paragraph number {i} about on-demand instances." for i in range(25)]
    load_document(db, DocumentMeta("price.pdf", "Pricing Doc", "pricing", ["T1"]), "corpus/raw/price.pdf",
                  "b" * 64, make_chunks(long_texts, "price", per_page=5))
    embedder = FakeEmbedder()
    collection = get_collection("fake", path=str(tmp_path / "chroma"))
    index_chunks(db, collection, embedder)
    return Corpus(db, embedder, collection)
