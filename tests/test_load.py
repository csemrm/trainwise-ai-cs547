import json
from pathlib import Path

import psycopg
import pytest

from ingestion.chunk import Chunk
from ingestion.load import DocumentMeta, load_document, upsert_topics

ROOT = Path(__file__).resolve().parent.parent
TOPICS = [
    {"code": "T1", "title": "Topic One", "category": "exam_domain"},
    {"code": "T2", "title": "Topic Two", "category": "exam_domain"},
]
META = DocumentMeta("a.pdf", "Doc A", "security", ["T1", "T2"])


def make_chunks(prefix: str, n: int, start_page: int = 1) -> list[Chunk]:
    return [
        Chunk(i, start_page + i, f"Section {i}", f"Encryption keys protect data {prefix} {i}.", 8, f"{prefix}-{i:05d}")
        for i in range(n)
    ]


def count(db, table: str) -> int:
    return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


@pytest.fixture
def topics(db):
    upsert_topics(db, TOPICS)


def test_insert_document_chunks_and_topics(db, topics):
    result = load_document(db, META, "corpus/raw/a.pdf", "a" * 64, make_chunks("a", 3))
    assert (result.status, result.chunks, result.stale_vector_ids) == ("inserted", 3, [])
    assert count(db, "documents") == 1
    assert count(db, "document_chunks") == 3
    assert count(db, "document_topics") == 2


def test_reload_same_hash_is_skipped_without_duplicates(db, topics):
    load_document(db, META, "corpus/raw/a.pdf", "a" * 64, make_chunks("a", 3))
    again = load_document(db, META, "corpus/raw/a.pdf", "a" * 64, make_chunks("a", 3))
    assert again.status == "skipped"
    assert count(db, "documents") == 1 and count(db, "document_chunks") == 3


def test_changed_hash_replaces_and_reports_stale_vectors(db, topics):
    load_document(db, META, "corpus/raw/a.pdf", "a" * 64, make_chunks("old", 3))
    result = load_document(db, META, "corpus/raw/a.pdf", "b" * 64, make_chunks("new", 2))
    assert result.status == "replaced"
    assert sorted(result.stale_vector_ids) == ["old-00000", "old-00001", "old-00002"]
    assert count(db, "documents") == 1 and count(db, "document_chunks") == 2
    assert db.execute("SELECT content_hash FROM documents").fetchone()[0] == "b" * 64
    assert count(db, "document_topics") == 2


def test_failure_mid_load_rolls_back_everything(db, topics):
    bad = make_chunks("a", 2) + [make_chunks("a", 2)[0]]  # duplicate chunk_index and vector_id
    with pytest.raises(psycopg.errors.UniqueViolation):
        load_document(db, META, "corpus/raw/a.pdf", "a" * 64, bad)
    assert count(db, "documents") == 0 and count(db, "document_chunks") == 0


def test_failed_replace_keeps_previous_version(db, topics):
    load_document(db, META, "corpus/raw/a.pdf", "a" * 64, make_chunks("old", 3))
    bad = make_chunks("new", 2) + [make_chunks("new", 2)[0]]
    with pytest.raises(psycopg.errors.UniqueViolation):
        load_document(db, META, "corpus/raw/a.pdf", "b" * 64, bad)
    assert db.execute("SELECT content_hash FROM documents").fetchone()[0] == "a" * 64
    assert count(db, "document_chunks") == 3


def test_unknown_topic_rolls_back(db, topics):
    meta = DocumentMeta("a.pdf", "Doc A", "security", ["T1", "NOPE"])
    with pytest.raises(ValueError):
        load_document(db, meta, "corpus/raw/a.pdf", "a" * 64, make_chunks("a", 1))
    assert count(db, "documents") == 0


def test_invalid_category_rejected_by_check_constraint(db, topics):
    meta = DocumentMeta("a.pdf", "Doc A", "not_a_category", ["T1"])
    with pytest.raises(psycopg.errors.CheckViolation):
        load_document(db, meta, "corpus/raw/a.pdf", "a" * 64, make_chunks("a", 1))
    assert count(db, "documents") == 0


def test_full_text_search_index_finds_loaded_chunks(db, topics):
    load_document(db, META, "corpus/raw/a.pdf", "a" * 64, make_chunks("a", 3))
    hits = db.execute(
        "SELECT count(*) FROM document_chunks WHERE text_tsv @@ plainto_tsquery('english', 'encrypt key')"
    ).fetchone()[0]
    assert hits == 3


def test_catalog_matches_manifest_and_topics():
    catalog = json.loads((ROOT / "corpus" / "catalog.json").read_text())
    manifest = (ROOT / "corpus" / "MANIFEST.md").read_text()
    topic_codes = {t["code"] for t in catalog["topics"]}
    assert len(catalog["documents"]) == 11
    for doc in catalog["documents"]:
        assert f"| {doc['file']} |" in manifest
        assert set(doc["topics"]) <= topic_codes
