"""Aggregate several evaluation runs of the same question set (language models are not fully deterministic, so a
single run can move by a few questions). Reports mean and min-max across runs per method.

Usage: python -m evaluation.aggregate evaluation/results/run4-hybrid evaluation/results/run4-hybrid-b ... [--out FILE]
"""
import argparse
import json
import statistics
from pathlib import Path


def per_run_stats(results: list[dict], method: str) -> dict:
    rs = [r for r in results if r["method"] == method]
    graded = [r for r in rs if r["correctness"]]
    answerable = [r for r in graded if r["type"] != "unanswerable"]
    unanswerable = [r for r in graded if r["type"] == "unanswerable"]
    cites = [r["citation_grade"] for r in rs if r["sufficient"] and r["citation_grade"] is not None]
    return {
        "correct": sum(r["correctness"] == "correct" for r in graded),
        "partial": sum(r["correctness"] == "partially_correct" for r in graded),
        "incorrect": sum(r["correctness"] == "incorrect" for r in graded),
        "false_refusals": sum(not r["sufficient"] for r in answerable),
        "answerable": len(answerable),
        "unanswerable_refused": sum(r["correctness"] == "correct" for r in unanswerable),
        "unanswerable": len(unanswerable),
        "citation": statistics.mean(cites) if cites else None,
        "median_ms": statistics.median(r["total_ms"] for r in rs),
        "graded": len(graded),
    }


def span(values: list[float], digits: int = 1) -> str:
    values = [v for v in values if v is not None]
    if not values:
        return "n/a"
    lo, hi, mean = min(values), max(values), statistics.mean(values)
    if lo == hi:
        return f"{mean:.{digits}f}"
    return f"{mean:.{digits}f} ({lo:.{digits}f}-{hi:.{digits}f})"


def aggregate(run_dirs: list[Path]) -> str:
    runs = [json.loads((d / "results.json").read_text()) for d in run_dirs]
    methods = runs[0]["meta"].get("methods") or ["keyword", "vector"]
    n_graded = per_run_stats(runs[0]["results"], methods[0])["graded"]
    lines = [f"# Aggregate over {len(runs)} runs\n",
             "Mean (min-max) per method across repeated runs of the same questions; "
             f"{n_graded} auto-graded questions per run. Runs: " + ", ".join(d.name for d in run_dirs) + "\n",
             "| method | correct | partial | incorrect | false refusals | unanswerable refused | citation grade | median end-to-end ms |",
             "|---|---|---|---|---|---|---|---|"]
    for m in methods:
        stats = [per_run_stats(r["results"], m) for r in runs]
        lines.append(
            f"| {m} | {span([s['correct'] for s in stats])} | {span([s['partial'] for s in stats])} | "
            f"{span([s['incorrect'] for s in stats])} | {span([s['false_refusals'] for s in stats])} of {stats[0]['answerable']} | "
            f"{span([s['unanswerable_refused'] for s in stats])} of {stats[0]['unanswerable']} | "
            f"{span([s['citation'] for s in stats], 2)} | {span([s['median_ms'] for s in stats], 0)} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("dirs", nargs="+")
    parser.add_argument("--out")
    args = parser.parse_args()
    text = aggregate([Path(d) for d in args.dirs])
    if args.out:
        Path(args.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
