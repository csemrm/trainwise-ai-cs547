"""Run the demo questions through the real pipeline and save a transcript (backup for the live demo).

Usage: python -m evaluation.demo_capture [--out docs/demo-capture.md]
Costs a few cents. Answers vary slightly between runs: re-run before presenting if you want a fresh backup.
"""
import argparse
from datetime import datetime
from pathlib import Path

from ingestion.config import connect
from rag.answer import answer_question
from rag.llm import GenerationError, OpenAIChat
from retrieval.embed import OpenAIEmbedder
from retrieval.vector_store import get_collection

ROOT = Path(__file__).resolve().parent.parent
MC = ("A company runs its workloads on premises. The company wants to compare the cost of running its workloads on "
      "premises with the cost of running the workloads on AWS.\nWhich AWS service will meet this requirement?\n"
      "A. AWS Cost Explorer\nB. AWS Budgets\nC. AWS Pricing Calculator\nD. AWS Trusted Advisor")
DEMOS = [
    ("1. Direct, one document", "Who is responsible for patching the guest operating system on an Amazon EC2 instance?", "vector"),
    ("2. Multi-document", "How does the shared responsibility model apply to sustainability and to security?", "vector"),
    ("3. Different wording", "How can I avoid having too little or too much infrastructure when my demand is hard to predict?", "vector"),
    ("4. Ambiguous", "Tell me about security.", "vector"),
    ("5. Unanswerable (vector)", "Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?", "vector"),
    ("5. Unanswerable (keyword)", "Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?", "keyword"),
    ("5. Unanswerable (hybrid)", "Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?", "hybrid"),
    ("Bonus: vague question", "How much does it cost?", "vector"),
    ("Bonus: exam-style multiple choice", MC, "vector"),
    ("Bonus: registration fee (not in the documents)", "What is the registration fee for the Cloud Practitioner exam?", "vector"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT / "docs" / "demo-capture.md"))
    args = parser.parse_args()
    embedder, generator = OpenAIEmbedder(), OpenAIChat()
    collection = get_collection(embedder.model)
    lines = ["# Demo transcript (backup)\n", f"Captured {datetime.now():%Y-%m-%d %H:%M} with `{generator.model}` and "
             f"`{embedder.model}`, top-k 5, verification on. Real output of the pipeline; answers vary slightly between runs.\n"]
    with connect() as conn:
        for title, question, method in DEMOS:
            lines.append(f"## {title}\n\n**Question:** {question.replace(chr(10), ' ')}\n\n**Method:** {method}\n")
            try:
                ans = answer_question(conn, collection, embedder, generator, question, 5, method, rewrite=True)
            except (ValueError, GenerationError) as exc:
                lines.append(f"**Error:** {exc}\n")
                continue
            if ans.choice and ans.options:
                lines.append(f"**Best-supported option:** {ans.choice}. {ans.options[ans.choice]}\n")
            lines.append(f"**Answer:** {ans.text}\n")
            if ans.clarification:
                lines.append(f"**Asks back:** {ans.clarification}\n")
            if ans.refusal_reason:
                lines.append(f"**Withheld because:** `{ans.refusal_reason}`\n")
            for q in ans.quotes:
                lines.append(f"> “{q.text}”  \n> {q.hit.document_title}, page {q.hit.page_number}\n")
            if ans.verification:
                lines.append(f"**Verification:** {ans.verification['verdict']}\n")
            lines.append(f"*{ans.total_ms} ms end to end ({ans.retrieval_ms} ms retrieval)*\n")
    Path(args.out).write_text("\n".join(lines))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
