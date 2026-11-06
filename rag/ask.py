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
    parser.add_argument("question")
    parser.add_argument("--method", choices=["vector", "keyword"], default="vector")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--no-log", action="store_true", help="do not store the question in PostgreSQL")
    args = parser.parse_args()

    embedder = OpenAIEmbedder()
    try:
        with connect() as conn:
            ans = answer_question(conn, get_collection(embedder.model), embedder, OpenAIChat(),
                                  args.question, args.top_k, args.method)
            if not args.no_log:
                log_answer(conn, ans)
    except (ValueError, GenerationError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(ans.text, "\n")
    for c in ans.citations:
        h = c.hit
        print(f"[{c.label}] {h.document_title}, p.{h.page_number}" + (f" ({h.section_label})" if h.section_label else ""))
    print(f"\nsufficient={ans.sufficient} invalid_citations={ans.invalid_citations} retrieval={ans.retrieval_ms}ms "
          f"total={ans.total_ms}ms model={ans.model} logged_id={ans.question_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
