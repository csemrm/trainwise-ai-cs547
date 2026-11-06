"""MCP tool tests: every call goes through a real MCP client/server session (protocol layer included)."""
import asyncio
import sys
from contextlib import nullcontext
from pathlib import Path

import psycopg
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

from ingestion.chunk import Chunk
from ingestion.index import index_chunks
from ingestion.load import DocumentMeta, load_document, upsert_topics
from mcp_server.server import Services, create_server
from retrieval.vector_store import get_collection
from tests.fakes import FakeEmbedder

ROOT = Path(__file__).resolve().parent.parent

SECURITY_TEXTS = [
    "The shared responsibility model divides security duties between AWS and the customer.",
    "AWS Identity and Access Management controls who can access which resources.",
    "Encryption at rest and in transit protects customer data.",
]


def make_chunks(texts, prefix, start_page=1, per_page=1):
    return [
        Chunk(i, start_page + i // per_page, f"Section {chr(65 + (i // per_page) % 26)}", t, 10, f"{prefix}-{i:05d}")
        for i, t in enumerate(texts)
    ]


@pytest.fixture
def env(db, tmp_path):
    upsert_topics(db, [{"code": "T1", "title": "Security", "category": "exam_domain"}])
    load_document(db, DocumentMeta("sec.pdf", "Security Doc", "security", ["T1"]), "corpus/raw/sec.pdf",
                  "a" * 64, make_chunks(SECURITY_TEXTS, "sec"))
    long_texts = [f"Pricing paragraph number {i} about on-demand instances." for i in range(25)]
    load_document(db, DocumentMeta("price.pdf", "Pricing Doc", "pricing", ["T1"]), "corpus/raw/price.pdf",
                  "b" * 64, make_chunks(long_texts, "price", per_page=5))
    embedder = FakeEmbedder()
    collection = get_collection("fake", path=str(tmp_path / "chroma"))
    index_chunks(db, collection, embedder)
    return Services(connect_fn=lambda: nullcontext(db), embedder=embedder, collection=collection)


def call(services_or_server, tool, args=None):
    server = create_server(services_or_server) if isinstance(services_or_server, Services) else services_or_server

    async def run():
        async with Client(server) as client:
            return await client.call_tool(tool, args or {})

    return asyncio.run(run())


def text(result) -> str:
    return result.content[0].text


def test_server_exposes_documented_tools_and_schemas(env):
    async def run():
        async with Client(create_server(env)) as client:
            return (await client.list_tools()).tools

    tools = {t.name: t for t in asyncio.run(run())}
    assert set(tools) == {"search_documents", "get_document", "list_documents"}
    assert tools["search_documents"].input_schema["required"] == ["query"]
    assert tools["get_document"].input_schema["required"] == ["document_id"]
    assert "top_k" in tools["search_documents"].input_schema["properties"]
    assert tools["search_documents"].description and tools["get_document"].description


@pytest.mark.parametrize("method", ["vector", "keyword"])
def test_search_documents_returns_ranked_cited_passages(env, method):
    r = call(env, "search_documents", {"query": "shared responsibility model security AWS", "top_k": 2, "method": method})
    assert not r.is_error
    data = r.structured_content
    assert data["method"] == method and data["count"] == 2 and data["elapsed_ms"] >= 0
    first = data["results"][0]
    assert first["vector_id"] == "sec-00000" and first["rank"] == 1
    assert {"chunk_id", "document_id", "document_title", "page_number", "section_label", "score", "text"} <= first.keys()
    assert first["document_title"] == "Security Doc" and first["page_number"] == 1
    assert data["results"][0]["score"] >= data["results"][1]["score"]


def test_search_defaults_to_vector_top5(env):
    data = call(env, "search_documents", {"query": "on-demand pricing"}).structured_content
    assert data["method"] == "vector" and data["top_k"] == 5 and data["count"] == 5


@pytest.mark.parametrize(
    "args,expected",
    [
        ({"query": ""}, "query must not be empty"),
        ({"query": "   "}, "query must not be empty"),
        ({"query": "x", "top_k": 0}, "top_k must be between 1 and 20"),
        ({"query": "x", "top_k": 21}, "top_k must be between 1 and 20"),
        ({"query": "x", "method": "fuzzy"}, "method"),
        ({}, "query"),
        ({"query": "x", "top_k": "many"}, "top_k"),
    ],
)
def test_search_documents_invalid_input_gives_clear_error(env, args, expected):
    r = call(env, "search_documents", args)
    assert r.is_error and expected in text(r)


def test_get_document_returns_metadata_and_passages(env):
    data = call(env, "get_document", {"document_id": 1}).structured_content
    doc = data["document"]
    assert (doc["title"], doc["category"], doc["topics"], doc["chunk_count"]) == ("Security Doc", "security", ["T1"], 3)
    assert [p["text"] for p in data["passages"]] == SECURITY_TEXTS
    assert (data["total_matching"], data["truncated"]) == (3, False)


def test_get_document_filters_by_page_and_section(env):
    by_page = call(env, "get_document", {"document_id": 1, "page": 2}).structured_content
    assert [p["page_number"] for p in by_page["passages"]] == [2]
    by_section = call(env, "get_document", {"document_id": 1, "section": "section c"}).structured_content
    assert [p["section_label"] for p in by_section["passages"]] == ["Section C"]


def test_get_document_pagination_with_offset(env):
    first = call(env, "get_document", {"document_id": 2}).structured_content
    assert (first["returned"], first["total_matching"], first["truncated"]) == (20, 25, True)
    rest = call(env, "get_document", {"document_id": 2, "offset": 20}).structured_content
    assert (rest["returned"], rest["truncated"]) == (5, False)
    assert rest["passages"][0]["chunk_index"] == 20


@pytest.mark.parametrize(
    "args,expected",
    [
        ({"document_id": 999}, "not found"),
        ({"document_id": 0}, "positive integer"),
        ({"document_id": 1, "page": 99}, "no passages"),
        ({"document_id": 1, "page": 0}, "positive integer"),
        ({"document_id": 1, "section": "nope"}, "no passages"),
        ({"document_id": 1, "section": "%"}, "no passages"),  # LIKE wildcards are escaped
        ({"document_id": 1, "offset": -1}, "offset"),
        ({"document_id": "abc"}, "document_id"),
        ({}, "document_id"),
    ],
)
def test_get_document_invalid_input_gives_clear_error(env, args, expected):
    r = call(env, "get_document", args)
    assert r.is_error and expected in text(r)


def test_list_documents(env):
    data = call(env, "list_documents").structured_content
    assert data["count"] == 2
    assert [d["title"] for d in data["documents"]] == ["Security Doc", "Pricing Doc"]
    assert data["documents"][1]["chunk_count"] == 25 and data["documents"][0]["topics"] == ["T1"]


def test_database_outage_is_reported_without_leaking_secrets(env):
    def boom():
        raise psycopg.OperationalError("connection to host=db password=SECRET123 failed")

    r = call(Services(connect_fn=boom, embedder=env.embedder, collection=env.collection),
             "search_documents", {"query": "anything"})
    assert r.is_error and "Database unavailable" in text(r) and "SECRET123" not in text(r)


def test_embedding_api_failure_is_reported_with_fallback_hint(env):
    class BrokenEmbedder:
        model = "broken"

        def embed(self, texts):
            raise RuntimeError("401 key sk-LEAKME")

    r = call(Services(connect_fn=env.connect_fn, embedder=BrokenEmbedder(), collection=env.collection),
             "search_documents", {"query": "anything"})
    assert r.is_error and "keyword" in text(r) and "sk-LEAKME" not in text(r)
    # keyword search still works with the same broken embedder
    ok = call(Services(connect_fn=env.connect_fn, embedder=BrokenEmbedder(), collection=env.collection),
              "search_documents", {"query": "encryption", "method": "keyword"})
    assert not ok.is_error


def test_stdio_transport_starts_and_lists_tools():
    """Spawns the real server process; also proves nothing else writes to stdout."""
    params = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server"], cwd=str(ROOT))

    async def run():
        async with Client(params) as client:
            return [t.name for t in (await client.list_tools()).tools]

    assert sorted(asyncio.run(run())) == ["get_document", "list_documents", "search_documents"]
