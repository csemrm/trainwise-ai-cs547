"""Retrieval services shared by the UI, RAG pipeline, MCP server and evaluation.

keyword_search: PostgreSQL full-text search (baseline). Query words are OR-ed (stop words
    are dropped by the 'english' config) and ranked by ts_rank_cd.
vector_search:  ChromaDB cosine similarity over OpenAI embeddings; metadata joined from PostgreSQL.

Usage: python -m retrieval.search "what is the shared responsibility model" [--method vector|keyword] [--top-k 5]
"""
import argparse
import re
import sys
import time
from dataclasses import dataclass

import psycopg

from ingestion.config import connect
from retrieval.embed import Embedder, OpenAIEmbedder
from retrieval.vector_store import get_collection

MAX_TOP_K = 20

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
    method: str  # 'keyword' | 'vector'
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
    conn: psycopg.Connection, collection, embedder: Embedder, query: str, top_k: int = 5
) -> list[Hit]:
    query = validate(query, top_k)
    result = collection.query(query_embeddings=embedder.embed([query]), n_results=top_k)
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("query")
    parser.add_argument("--method", choices=["vector", "keyword"], default="vector")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    start = time.perf_counter()
    with connect() as conn:
        if args.method == "keyword":
            hits = keyword_search(conn, args.query, args.top_k)
        else:
            embedder = OpenAIEmbedder()
            hits = vector_search(conn, get_collection(embedder.model), embedder, args.query, args.top_k)
    elapsed_ms = (time.perf_counter() - start) * 1000
    for h in hits:
        where = f"p.{h.page_number}" + (f" · {h.section_label}" if h.section_label else "")
        print(f"{h.rank}. [{h.score:.3f}] {h.document_title} ({where}) {h.vector_id}\n   {h.text[:160]}...")
    print(f"{len(hits)} hits, {elapsed_ms:.0f} ms ({args.method})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
