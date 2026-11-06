"""Create a CSV for human review of an evaluation run.

Includes every answer that needs a human decision: ambiguous questions (no automatic grade) plus every answer the
automatic check marked partially correct or incorrect (it can be too strict or too lenient). Fill the human_* columns,
then record the final grades in docs/evaluation.md.

Usage: python -m evaluation.grading_sheet evaluation/results/run4-hybrid [--out FILE]
"""
import argparse
import csv
import json
from pathlib import Path

COLUMNS = ["qid", "type", "method", "question", "expected", "answer", "citations", "auto_grade", "auto_note",
           "human_grade (correct / partially_correct / incorrect / acceptable / not_acceptable)", "human_note"]


def needs_review(r: dict) -> bool:
    return r["correctness"] in (None, "partially_correct", "incorrect") and not r.get("error")


def build_rows(results: list[dict]) -> list[list[str]]:
    rows = []
    for r in results:
        if not needs_review(r):
            continue
        cites = "; ".join(f"[{c['label']}] {c['title']} p.{c['page']}" for c in r["citations"])
        quotes = " | ".join(f"p.{q['page']}: {q['text'][:200]}" for q in r.get("quotes", []))
        rows.append([r["qid"], r["type"], r["method"], r["question"], r["expected"], r["answer"][:1200],
                     (cites + (" || quotes: " + quotes if quotes else "")) or "none",
                     r["correctness"] or "manual", r["correctness_note"], "", ""])
    return sorted(rows, key=lambda x: (x[0], x[2]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("run_dir")
    parser.add_argument("--out")
    args = parser.parse_args()
    run = Path(args.run_dir)
    rows = build_rows(json.loads((run / "results.json").read_text())["results"])
    out = Path(args.out) if args.out else run / "grading_sheet.csv"
    with open(out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f"wrote {out} ({len(rows)} answers to review)")


if __name__ == "__main__":
    main()
