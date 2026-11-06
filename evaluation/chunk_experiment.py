"""Chunk-size experiment (retrieval only). Builds alternative chunkings of the corpus in memory, embeds them
into throwaway Chroma collections and scores vector search on the labeled questions (development + held-out).
Does not touch PostgreSQL or the real index. Costs a few cents of OpenAI embeddings.

Usage: python -m evaluation.chunk_experiment [--out evaluation/results/chunk-experiment]

A chunk counts as relevant when it covers at least one annotated relevant page of the right document. Chunks that
span pages cover several pages, so they get slightly more chances to be relevant; read their numbers with that in mind.
"""
import argparse
import json
import statistics
from dataclasses import dataclass
from pathlib import Path

import chromadb

from ingestion.chunk import _sentences, count_tokens
from ingestion.extract import clean_pages, extract_raw_pages
from retrieval.embed import OpenAIEmbedder

ROOT = Path(__file__).resolve().parent.parent
QUESTION_FILES = [ROOT / "evaluation" / "questions.json", ROOT / "evaluation" / "heldout_questions.json"]
TOP_K = 5
CONFIGS = [  # (name, max tokens, overlap tokens, may span pages)
    ("page-bound 250", 250, 40, False),
    ("page-bound 450 (current)", 450, 75, False),
    ("page-bound 800", 800, 120, False),
    ("spanning 450", 450, 75, True),
    ("spanning 800", 800, 120, True),
]


@dataclass(frozen=True)
class Piece:
    doc: str
    text: str
    first_page: int
    last_page: int
    tokens: int


def windows(counts: list[int], max_tokens: int, overlap: int) -> list[tuple[int, int]]:
    """Same sliding-window rule as ingestion.chunk.chunk_text, over precomputed sentence token counts."""
    n, start, out = len(counts), 0, []
    while start < n:
        end, total = start, 0
        while end < n and (end == start or total + counts[end] <= max_tokens):
            total += counts[end]
            end += 1
        out.append((start, end))
        if end >= n:
            break
        back, carried = end, 0
        while back > start + 1 and carried + counts[back - 1] <= overlap:
            back -= 1
            carried += counts[back]
        start = back
    return out


def chunk_document(doc: str, pages, max_tokens: int, overlap: int, span: bool) -> list[Piece]:
    tagged = [(s, p.number) for p in pages for s in _sentences(p.text, max_tokens)]
    groups = [tagged] if span else [[t for t in tagged if t[1] == p.number] for p in pages]
    pieces = []
    for group in groups:
        counts = [count_tokens(s) for s, _ in group]
        for a, b in windows(counts, max_tokens, overlap):
            text = " ".join(s for s, _ in group[a:b])
            pieces.append(Piece(doc, text, group[a][1], group[b - 1][1], count_tokens(text)))
    return pieces


def load_questions() -> list[dict]:
    out = []
    for path in QUESTION_FILES:
        data = json.loads(path.read_text())
        for q in data["questions"]:
            if q["relevant"]:
                relevant = {(data["files"][k], page) for k, pages in q["relevant"].items() for page in pages}
                out.append({"id": q["id"], "question": q["question"], "relevant": relevant, "set": "held-out" if data.get("heldout") else "dev"})
    return out


def score(retrieved: list[Piece], relevant: set[tuple[str, int]]) -> dict:
    flags = [any((p.doc, pg) in relevant for pg in range(p.first_page, p.last_page + 1)) for p in retrieved]
    first = next((i for i, f in enumerate(flags, start=1) if f), None)
    covered = {(p.doc, pg) for p in retrieved for pg in range(p.first_page, p.last_page + 1)} & relevant
    return {"hit": float(any(flags)), "precision": sum(flags) / TOP_K, "mrr": 1 / first if first else 0.0,
            "recall": len(covered) / min(len(relevant), TOP_K)}


def embed_all(embedder: OpenAIEmbedder, texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    for i in range(0, len(texts), 100):
        vectors.extend(embedder.embed(texts[i:i + 100]))
    return vectors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT / "evaluation" / "results" / "chunk-experiment"))
    args = parser.parse_args()

    questions = load_questions()
    embedder = OpenAIEmbedder()
    query_vectors = embedder.embed([q["question"] for q in questions[:16]]) + embedder.embed([q["question"] for q in questions[16:]])
    docs = {pdf.stem: clean_pages(extract_raw_pages(pdf)) for pdf in sorted((ROOT / "corpus" / "raw").glob("*.pdf"))}
    client = chromadb.EphemeralClient()

    rows = []
    for index, (name, max_tokens, overlap, span) in enumerate(CONFIGS):
        pieces = [p for doc, pages in docs.items() for p in chunk_document(doc, pages, max_tokens, overlap, span)]
        collection = client.create_collection(f"cfg{index}", metadata={"hnsw:space": "cosine"})
        vectors = embed_all(embedder, [p.text for p in pieces])
        for i in range(0, len(pieces), 500):
            collection.add(ids=[str(j) for j in range(i, min(i + 500, len(pieces)))], embeddings=vectors[i:i + 500])
        per_question = []
        for q, vec in zip(questions, query_vectors, strict=True):
            ids = collection.query(query_embeddings=[vec], n_results=TOP_K)["ids"][0]
            per_question.append({**score([pieces[int(i)] for i in ids], q["relevant"]), "set": q["set"]})
        def mean(key, which=None, data=per_question):
            vals = [r[key] for r in data if which is None or r["set"] == which]
            return sum(vals) / len(vals)
        rows.append({"config": name, "chunks": len(pieces), "mean_tokens": round(statistics.mean(p.tokens for p in pieces)),
                     "hit": mean("hit"), "hit_dev": mean("hit", "dev"), "hit_heldout": mean("hit", "held-out"),
                     "precision": mean("precision"), "mrr": mean("mrr"), "recall": mean("recall"), "n": len(questions)})
        print(f"{name}: chunks={len(pieces)} hit@5={rows[-1]['hit']:.2f}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(rows, indent=2))
    lines = [f"# Chunk-size experiment (vector retrieval only, top-{TOP_K}, {len(questions)} labeled questions)\n",
             "| configuration | chunks | mean tokens | Hit@5 (all) | Hit@5 dev | Hit@5 held-out | Precision@5 | MRR | Recall@5 (capped) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['config']} | {r['chunks']} | {r['mean_tokens']} | {r['hit']:.2f} | {r['hit_dev']:.2f} | "
                     f"{r['hit_heldout']:.2f} | {r['precision']:.2f} | {r['mrr']:.2f} | {r['recall']:.2f} |")
    lines += ["", "Spanning chunks cover several pages, so they have more chances to touch an annotated page; "
              "page-bound rows are the like-for-like comparison. Retrieval only: answer quality was not re-measured."]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
