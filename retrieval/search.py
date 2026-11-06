"""Retrieval services shared by the UI, RAG pipeline, MCP server and evaluation.

keyword_search: PostgreSQL full-text search (baseline). Query words are OR-ed (stop words
    are dropped by the 'english' config) and ranked by ts_rank_cd.
vector_search:  ChromaDB cosine similarity over OpenAI embeddings; metadata joined from PostgreSQL.

Usage: python -m retrieval.search "what is the shared responsibility model" [--method vector|keyword|hybrid] [--top-k 5]
"""
import argparse
import re
import sys
import time
from dataclasses import dataclass, replace

import psycopg

from ingestion.config import connect
from retrieval.embed import Embedder, OpenAIEmbedder
from retrieval.vector_store import get_collection

MAX_TOP_K = 20
METHODS = ("keyword", "vector", "hybrid")
HYBRID_POOL = MAX_TOP_K  # candidates taken from each retriever before fusion

_SELECT = """SELECT c.chunk_id, c.document_id, d.title, c.page_number, c.section_label,
                    c.text, c.vector_id"""


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    document_id: int
    document_title: str
    page_number: int | None
    section_label: str | None
    text: str
    vector_id: str
    method: str  # 'keyword' | 'vector' | 'hybrid'
    rank: int  # 1-based
    score: float  # keyword: ts_rank_cd; vector: cosine similarity (1 - distance)


def validate(query: str, top_k: int) -> str:
    query = query.strip()
    if not query:
        raise ValueError("query must not be empty")
    if not 1 <= top_k <= MAX_TOP_K:
        raise ValueError(f"top_k must be between 1 and {MAX_TOP_K}")
    return query


def keyword_search(conn: psycopg.Connection, query: str, top_k: int = 5) -> list[Hit]:
    query = validate(query, top_k)
    terms = list(dict.fromkeys(re.findall(r"[a-z0-9]+", query.lower())))  # alnum only: safe for to_tsquery
    if not terms:
        return []
    rows = conn.execute(
        f"""WITH q AS (SELECT to_tsquery('english', %s) AS query)
            {_SELECT}, ts_rank_cd(c.text_tsv, q.query) AS score
            FROM document_chunks c JOIN documents d USING (document_id), q
            WHERE c.text_tsv @@ q.query
            ORDER BY score DESC, c.chunk_id LIMIT %s""",
        (" | ".join(terms), top_k),
    ).fetchall()
    return [Hit(*r[:7], "keyword", rank, float(r[7])) for rank, r in enumerate(rows, start=1)]


def vector_search(
    conn: psycopg.Connection, collection, embedder: Embedder, query: str, top_k: int = 5,
    query_embedding: list[float] | None = None,
) -> list[Hit]:
    """`query_embedding` lets a caller that searches several queries embed them in one batched API call."""
    query = validate(query, top_k)
    embedding = query_embedding if query_embedding is not None else embedder.embed([query])[0]
    result = collection.query(query_embeddings=[embedding], n_results=top_k)
    ids, distances = result["ids"][0], result["distances"][0]
    if not ids:
        return []
    rows = {
        r[6]: r
        for r in conn.execute(
            f"""{_SELECT} FROM document_chunks c JOIN documents d USING (document_id)
                WHERE c.vector_id = ANY(%s)""",
            (ids,),
        )
    }
    return [
        Hit(*rows[i][:7], "vector", rank, 1.0 - dist)
        for rank, (i, dist) in enumerate(zip(ids, distances, strict=True), start=1)
        if i in rows  # skip vectors whose chunk was deleted from PostgreSQL but not yet from Chroma
    ]


def fuse_hits(result_lists: list[list[Hit]], top_k: int, method: str | None = None) -> list[Hit]:
    """Reciprocal rank fusion (k=60) of ranked hit lists: a passage found by several lists, or ranked high by
    one, comes first. Ranks are renumbered. With `method` set, hits are relabeled and `score` becomes the fused
    RRF score; otherwise a hit keeps the score from the list that produced it first."""
    scores: dict[int, float] = {}
    first: dict[int, Hit] = {}
    for hits in result_lists:
        for h in hits:
            scores[h.chunk_id] = scores.get(h.chunk_id, 0.0) + 1.0 / (60 + h.rank)
            first.setdefault(h.chunk_id, h)
    order = sorted(scores, key=lambda cid: (-scores[cid], first[cid].rank))[:top_k]
    extra = (lambda cid: {"method": method, "score": scores[cid]}) if method else (lambda cid: {})
    return [replace(first[cid], rank=i, **extra(cid)) for i, cid in enumerate(order, start=1)]


def hybrid_search(conn: psycopg.Connection, collection, embedder: Embedder, query: str, top_k: int = 5,
                  query_embedding: list[float] | None = None) -> list[Hit]:
    """Keyword and vector search fused with reciprocal rank fusion: exact terms (service names, numbers) and
    meaning both contribute."""
    query = validate(query, top_k)
    return fuse_hits(
        [keyword_search(conn, query, HYBRID_POOL),
         vector_search(conn, collection, embedder, query, HYBRID_POOL, query_embedding)],
        top_k, method="hybrid")


def search_by_method(conn: psycopg.Connection, collection, embedder: Embedder, method: str, query: str, top_k: int = 5,
                     query_embedding: list[float] | None = None) -> list[Hit]:
    """Dispatch on method name ('keyword', 'vector' or 'hybrid')."""
    if method == "keyword":
        return keyword_search(conn, query, top_k)
    if method == "vector":
        return vector_search(conn, collection, embedder, query, top_k, query_embedding)
    if method == "hybrid":
        return hybrid_search(conn, collection, embedder, query, top_k, query_embedding)
    raise ValueError("method must be 'vector', 'keyword' or 'hybrid'")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("query")
    parser.add_argument("--method", choices=list(METHODS), default="vector")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    start = time.perf_counter()
    with connect() as conn:
        if args.method == "keyword":
            hits = keyword_search(conn, args.query, args.top_k)
        else:
            embedder = OpenAIEmbedder()
            search = hybrid_search if args.method == "hybrid" else vector_search
            hits = search(conn, get_collection(embedder.model), embedder, args.query, args.top_k)
    elapsed_ms = (time.perf_counter() - start) * 1000
    for h in hits:
        where = f"p.{h.page_number}" + (f" · {h.section_label}" if h.section_label else "")
        print(f"{h.rank}. [{h.score:.3f}] {h.document_title} ({where}) {h.vector_id}\n   {h.text[:160]}...")
    print(f"{len(hits)} hits, {elapsed_ms:.0f} ms ({args.method})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
