"""Admin page: status helper and the Streamlit page (driven headlessly with fakes)."""
from contextlib import nullcontext
from pathlib import Path

import psycopg
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import app.services as services_module
from app.admin_data import collect_status
from app.services import AppServices
from ingestion.load import LoadResult
from tests.fakes import FakeGenerator

PAGE = str(Path(__file__).resolve().parent.parent / "app" / "pages" / "1_Admin.py")


def test_status_reports_documents_counts_and_sync(corpus):
    status = collect_status(corpus.db, corpus.collection)
    assert [d.title for d in status.documents] == ["Security Doc", "Pricing Doc"]
    assert [d.chunks for d in status.documents] == [3, 25] and status.chunk_count == 28
    assert status.vector_count == 28 and status.in_sync and status.question_count == 0
    assert status.documents[0].hash_prefix == "a" * 12 and len(status.documents[0].ingested_at) == 16
    corpus.collection.delete(ids=["sec-00000"])
    assert not collect_status(corpus.db, corpus.collection).in_sync  # a missing vector is visible


@pytest.fixture
def make_page(corpus, monkeypatch):
    def build(enabled=True, connect_fn=None):
        st.cache_resource.clear()
        monkeypatch.setattr("ingestion.config.load_env", lambda *a, **k: None)  # never read a real .env
        monkeypatch.setattr(services_module, "build_services", lambda: AppServices(
            connect_fn or (lambda: nullcontext(corpus.db)), corpus.embedder, corpus.collection, FakeGenerator()))
        if enabled:
            monkeypatch.setenv("ADMIN_ENABLED", "true")
        else:
            monkeypatch.delenv("ADMIN_ENABLED", raising=False)
        at = AppTest.from_file(PAGE, default_timeout=30)
        at.run()
        return at

    return build


def test_page_is_disabled_by_default_and_shows_no_controls(make_page):
    at = make_page(enabled=False)
    assert not at.exception and any("disabled" in w.value for w in at.warning)
    assert not at.button and not at.metric  # nothing is queried or offered


def test_page_loads_dotenv_before_checking_the_flag(make_page, monkeypatch):
    """Regression: ADMIN_ENABLED set only in .env was ignored because nothing had loaded .env yet."""
    monkeypatch.delenv("ADMIN_ENABLED", raising=False)
    loaded = []

    def fake_load_env(path=".env"):
        loaded.append(Path(path).name)
        monkeypatch.setenv("ADMIN_ENABLED", "true")  # what load_env does with a .env containing the flag

    at = make_page(enabled=False)  # starts with the flag unset and load_env stubbed out
    assert any("disabled" in w.value for w in at.warning)
    monkeypatch.setattr("ingestion.config.load_env", fake_load_env)
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    assert loaded == [".env"] and not at.exception
    assert not any("disabled" in w.value for w in at.warning) and at.metric


def test_enabled_page_shows_metrics_table_and_sync_state(make_page):
    at = make_page()
    assert not at.exception
    assert [(m.label, m.value) for m in at.metric] == [
        ("Documents", "2"), ("Chunks (PostgreSQL)", "28"), ("Vectors (ChromaDB)", "28"), ("Questions logged", "0")]
    assert any("in sync" in s.value for s in at.success)
    assert len(at.dataframe) >= 1


def test_load_button_runs_the_loader_and_reports_each_document(make_page, monkeypatch):
    calls = []

    def fake_ingest(conn, catalog, raw):
        calls.append((Path(catalog).name, Path(raw).name))
        return [LoadResult("a.pdf", "inserted", 10), LoadResult("b.pdf", "skipped")]

    monkeypatch.setattr("ingestion.load.ingest_catalog", fake_ingest)
    at = make_page()
    next(b for b in at.button if b.label == "Load documents").click()
    at.run()
    assert not at.exception and calls == [("catalog.json", "raw")]
    assert any("2 ok, 0 failed" in s.value for s in at.success)


def test_load_failures_are_shown_as_errors(make_page, monkeypatch):
    monkeypatch.setattr("ingestion.load.ingest_catalog",
                        lambda *a: [LoadResult("a.pdf", "inserted", 1), LoadResult("b.pdf", "error", error="FileNotFoundError: x")])
    at = make_page()
    next(b for b in at.button if b.label == "Load documents").click()
    at.run()
    assert any("1 ok, 1 failed" in e.value for e in at.error)


def test_loader_crash_shows_a_safe_message(make_page, monkeypatch):
    def boom(*a):
        raise RuntimeError("password=SECRET123 at /private/path")

    monkeypatch.setattr("ingestion.load.ingest_catalog", boom)
    at = make_page()
    next(b for b in at.button if b.label == "Load documents").click()
    at.run()
    assert any("Loading failed (RuntimeError)" in e.value for e in at.error)
    assert not any("SECRET123" in e.value for e in at.error)


def test_index_button_needs_confirmation_then_updates_incrementally(make_page, corpus):
    at = make_page()
    update = next(b for b in at.button if b.label == "Update vector index")
    assert update.disabled  # protected until the cost checkbox is ticked
    at.checkbox[0].check()
    at.run()
    before = corpus.embedder.calls
    next(b for b in at.button if b.label == "Update vector index").click()
    at.run()
    assert not at.exception and any("Added 0, deleted 0, unchanged 28" in s.value for s in at.success)
    assert corpus.embedder.calls == before  # nothing changed, so nothing was embedded


def test_index_embeds_only_missing_vectors(make_page, corpus):
    corpus.collection.delete(ids=["sec-00001"])
    at = make_page()
    assert any("differ" in w.value for w in at.warning)
    at.checkbox[0].check()
    at.run()
    next(b for b in at.button if b.label == "Update vector index").click()
    at.run()
    assert any("Added 1, deleted 0, unchanged 27" in s.value for s in at.success)


def test_database_outage_shows_a_visible_error_without_secrets(make_page):
    def boom():
        raise psycopg.OperationalError("password=SECRET123")

    at = make_page(connect_fn=boom)
    assert any("Could not read the corpus status" in e.value for e in at.error)
    assert not any("SECRET123" in e.value for e in at.error)
