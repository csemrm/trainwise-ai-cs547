"""Run the fixed question set through both retrieval methods and write results.

Usage: python -m evaluation.run [--top-k 5] [--out evaluation/results/<timestamp>] [--no-db]
Needs: docker compose up -d, ingestion done, OPENAI_API_KEY. Costs a few cents (30 answers + embeddings).
Writes results.json, results.csv, summary.md; records answers in questions/retrieval_results/evaluation_results.
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

from evaluation.metrics import grade_citations, grade_correctness, relevance_grade, relevant_pages, retrieval_metrics
from evaluation.report import METHODS, summarize
from ingestion.config import connect
from rag.answer import answer_question, log_answer
from rag.llm import OpenAIChat
from retrieval.embed import OpenAIEmbedder
from retrieval.search import search_by_method
from retrieval.vector_store import get_collection

ROOT = Path(__file__).resolve().parent.parent
SWEEP_KS = (3, 5, 10)


def stems_by_title() -> dict[str, str]:
    catalog = json.loads((ROOT / "corpus" / "catalog.json").read_text())
    return {d["title"]: Path(d["file"]).stem for d in catalog["documents"]}


def evaluate(conn, collection, embedder, generator, qs: dict, top_k: int, log_to_db: bool,
             title_stem: dict[str, str] | None = None, methods: tuple[str, ...] = METHODS) -> list[dict]:
    files, title_stem = qs["files"], title_stem or stems_by_title()
    def page_of(hit):
        return (title_stem[hit.document_title], hit.page_number)

    results = []
    for q in qs["questions"]:
        relevant = relevant_pages(q, files)
        for method in methods:
            rec = {"qid": q["id"], "type": q["type"], "question": q["question"], "expected": q["expected"],
                   "method": method, "top_k": top_k, "answer": "", "sufficient": False, "error": None,
                   "citations": [], "retrieved": [], "retrieval": None, "relevance_grade": None, "correctness": None,
                   "correctness_note": "", "citation_grade": None, "retrieval_ms": 0, "total_ms": 0,
                   "invalid_citations": [], "refusal_reason": None, "verification": None, "quotes": [],
                   "rejected_quotes": 0}
            try:
                ans = answer_question(conn, collection, embedder, generator, q["question"], top_k, method)
            except Exception as exc:  # recorded, not fatal: one failed call must not lose the whole run
                rec["error"] = f"{type(exc).__name__}: {exc}"
                rec["correctness_note"] = rec["error"]
                results.append(rec)
                continue
            pages = [page_of(h) for h in ans.retrieved]
            rec.update(
                answer=ans.text, sufficient=ans.sufficient, invalid_citations=ans.invalid_citations,
                refusal_reason=ans.refusal_reason, verification=ans.verification, rejected_quotes=ans.rejected_quotes,
                quotes=[{"label": q.label, "page": q.hit.page_number, "title": q.hit.document_title, "text": q.text}
                        for q in ans.quotes],
                retrieval_ms=ans.retrieval_ms, total_ms=ans.total_ms,
                retrieved=[{"rank": h.rank, "title": h.document_title, "page": h.page_number, "score": round(h.score, 4),
                            "relevant": page_of(h) in relevant} for h in ans.retrieved],
                citations=[{"label": c.label, "title": c.hit.document_title, "page": c.hit.page_number,
                            "relevant": page_of(c.hit) in relevant} for c in ans.citations],
                retrieval=retrieval_metrics(pages, relevant, top_k), relevance_grade=relevance_grade(pages, relevant, top_k),
            )
            rec["correctness"], rec["correctness_note"] = grade_correctness(q, ans.text, ans.sufficient)
            rec["citation_grade"] = grade_citations(q, [page_of(c.hit) for c in ans.citations], relevant, ans.sufficient)
            if log_to_db:
                qid = log_answer(conn, ans)
                conn.execute(
                    """INSERT INTO evaluation_results (question_id, method, relevance_grade, correctness_grade, citation_grade, notes)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       ON CONFLICT (question_id, method) DO UPDATE SET relevance_grade = EXCLUDED.relevance_grade,
                       correctness_grade = EXCLUDED.correctness_grade, citation_grade = EXCLUDED.citation_grade, notes = EXCLUDED.notes""",
                    (qid, method, rec["relevance_grade"], rec["correctness"], rec["citation_grade"],
                     f"{q['id']}: {rec['correctness_note']}"),
                )
            results.append(rec)
    return results


def top_k_sweep(conn, collection, embedder, qs: dict, methods: tuple[str, ...] = METHODS) -> dict:
    """Retrieval-only: fetch top 10 once per method/question, score at k = 3, 5, 10."""
    files, title_stem = qs["files"], stems_by_title()
    sweep = {m: {str(k): [] for k in SWEEP_KS} for m in methods}
    for q in qs["questions"]:
        relevant = relevant_pages(q, files)
        if not relevant:
            continue
        for method in methods:
            hits = search_by_method(conn, collection, embedder, method, q["question"], 10)
            pages = [(title_stem[h.document_title], h.page_number) for h in hits]
            for k in SWEEP_KS:
                sweep[method][str(k)].append(retrieval_metrics(pages, relevant, k))
    return sweep


def write_outputs(out_dir: Path, results: list[dict], sweep: dict, meta: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps({"meta": meta, "results": results, "sweep": sweep}, indent=2))
    (out_dir / "summary.md").write_text(summarize(results, sweep, meta))
    with open(out_dir / "results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["qid", "type", "method", "sufficient", "correctness", "citation_grade", "relevance_grade", "precision",
                    "hit", "mrr", "recall", "retrieval_ms", "total_ms", "note"])
        for r in results:
            m = r["retrieval"] or {}
            w.writerow([r["qid"], r["type"], r["method"], r["sufficient"], r["correctness"], r["citation_grade"],
                        r["relevance_grade"], m.get("precision"), m.get("hit"), m.get("mrr"), m.get("recall"),
                        r["retrieval_ms"], r["total_ms"], r["correctness_note"]])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--out")
    parser.add_argument("--questions", default=str(ROOT / "evaluation" / "questions.json"),
                        help="question set (default: the 15-question development set; see also heldout_questions.json)")
    parser.add_argument("--methods", default=",".join(METHODS), help="comma-separated: keyword,vector,hybrid")
    parser.add_argument("--no-db", action="store_true", help="do not record answers/grades in PostgreSQL")
    args = parser.parse_args()

    qs = json.loads(Path(args.questions).read_text())
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = Path(args.out or ROOT / "evaluation" / "results" / stamp)
    methods = tuple(m.strip() for m in args.methods.split(",") if m.strip())
    if not methods or any(m not in ("keyword", "vector", "hybrid") for m in methods):
        parser.error("--methods must list keyword, vector and/or hybrid")
    embedder, generator = OpenAIEmbedder(), OpenAIChat()
    collection = get_collection(embedder.model)
    with connect() as conn:
        for method in methods:  # warm-up (model/index load) so it does not skew latency; not recorded
            answer_question(conn, collection, embedder, generator, "What is Amazon S3?", args.top_k, method)
        results = evaluate(conn, collection, embedder, generator, qs, args.top_k, not args.no_db, methods=methods)
        sweep = top_k_sweep(conn, collection, embedder, qs, methods)
    meta = {"timestamp": stamp, "model": generator.model, "embedding_model": embedder.model, "top_k": args.top_k,
            "n_questions": len(qs["questions"]), "methods": list(methods)}
    write_outputs(out_dir, results, sweep, meta)
    errors = [r for r in results if r["error"]]
    print(f"wrote {out_dir}  ({len(results)} runs, {len(errors)} errors)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
