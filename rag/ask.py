"""Command-line question answering: python -m rag.ask "question" [--method vector|keyword] [--top-k 5] [--no-log]"""
import argparse
import sys

from ingestion.config import connect
from rag.answer import answer_question, log_answer
from rag.llm import GenerationError, OpenAIChat
from retrieval.embed import OpenAIEmbedder
from retrieval.vector_store import get_collection


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("question", help='a question; multiple choice works too: "... A. one B. two C. three"')
    parser.add_argument("--method", choices=["vector", "keyword", "hybrid"], default="vector")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--no-log", action="store_true", help="do not store the question in PostgreSQL")
    parser.add_argument("--no-verify", action="store_true", help="skip the second support check (faster, weaker)")
    parser.add_argument("--verify-model", help="model for the support check (default OPENAI_VERIFY_MODEL or OPENAI_MODEL)")
    parser.add_argument("--no-rewrite", action="store_true", help="never rewrite long questions into a search query")
    args = parser.parse_args()

    embedder = OpenAIEmbedder()
    try:
        with connect() as conn:
            ans = answer_question(conn, get_collection(embedder.model), embedder, OpenAIChat(verify_model=args.verify_model),
                                  args.question, args.top_k, args.method, verify=not args.no_verify,
                                  rewrite=not args.no_rewrite)
            if not args.no_log:
                log_answer(conn, ans)
    except (ValueError, GenerationError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if ans.sufficient and ans.choice and ans.options:
        print(f"Best-supported option: {ans.choice}. {ans.options[ans.choice]}\n")
    print(ans.text, "\n")
    for c in ans.citations:
        h = c.hit
        print(f"[{c.label}] {h.document_title}, p.{h.page_number}" + (f" ({h.section_label})" if h.section_label else ""))
    for q in ans.search_queries:
        print(f"\nsearched also for: {q}")
    if ans.quotes:
        print("\nExact text from the documents:")
        for q in ans.quotes:
            print(f'  [{q.label}] "{q.text}" ({q.hit.document_title}, p.{q.hit.page_number})')
    if ans.verification:
        print(f"\nverification: {ans.verification['verdict']}" + (f" ({ans.verification['reason']})" if ans.verification["reason"] else ""))
    if ans.clarification:
        print(f"\nclarification needed: {ans.clarification}")
    if ans.refusal_reason:
        print(f"\nwithheld: {ans.refusal_reason}" + (f" ({ans.verification['reason']})" if ans.verification and ans.verification["reason"] else ""))
    print(f"\nsufficient={ans.sufficient} invalid_citations={ans.invalid_citations} retrieval={ans.retrieval_ms}ms "
          f"total={ans.total_ms}ms model={ans.model} logged_id={ans.question_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
