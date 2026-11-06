"""Turn raw run records into the Markdown summary (pure function; unit-tested)."""
import statistics
from collections import Counter

METHODS = ("keyword", "vector")


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def fmt(value, digits=2):
    return "n/a" if value is None else f"{value:.{digits}f}"


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def summarize(results: list[dict], sweep: dict, meta: dict) -> str:
    methods = tuple(meta.get("methods") or METHODS)
    out = ["# Evaluation results\n",
           f"Run: {meta['timestamp']} · answer model `{meta['model']}` · embeddings `{meta['embedding_model']}` · "
           f"top-k {meta['top_k']} · {meta['n_questions']} questions × {len(methods)} methods. Single run, temperature 0.\n"]
    def by(m):
        return [r for r in results if r["method"] == m]

    # 1. retrieval quality
    def labeled(rs):
        return [r["retrieval"] for r in rs if r["retrieval"]]

    rows = []
    for m in methods:
        ret = labeled(by(m))
        rows.append([m, len(ret)] + [fmt(mean(x[k] for x in ret)) for k in ("precision", "hit", "mrr", "recall")])
    out += ["## Retrieval quality (answerable questions with page-level relevance labels)\n",
            table(["method", "n", f"Precision@{meta['top_k']}", f"Hit@{meta['top_k']}", "MRR", f"Recall@{meta['top_k']} (capped)"], rows), ""]

    # 2. top-k sweep
    if sweep:
        rows = []
        for m in methods:
            for k, vals in sorted(sweep[m].items(), key=lambda kv: int(kv[0])):
                rows.append([m, k, fmt(mean(v["hit"] for v in vals)), fmt(mean(v["precision"] for v in vals)),
                             fmt(mean(v["recall"] for v in vals))])
        out += ["## Number of retrieved passages (retrieval only)\n", table(["method", "k", "Hit@k", "Precision@k", "Recall@k (capped)"], rows), ""]

    # 3. answer quality
    rows = []
    for m in methods:
        rs = by(m)
        graded = [r for r in rs if r["correctness"]]
        c = Counter(r["correctness"] for r in graded)
        answerable = [r for r in graded if r["type"] != "unanswerable"]
        unans = [r for r in graded if r["type"] == "unanswerable"]
        false_ref = sum(1 for r in answerable if not r["sufficient"])
        safe = sum(1 for r in unans if r["correctness"] == "correct")
        cit = mean(r["citation_grade"] for r in rs if r["sufficient"] and r["citation_grade"] is not None)
        rows.append([m, f"{c['correct']}/{c['partially_correct']}/{c['incorrect']}", f"{false_ref}/{len(answerable)}",
                     f"{safe}/{len(unans)}", fmt(cit), f"{statistics.median(r['retrieval_ms'] for r in rs):.0f}",
                     f"{statistics.median(r['total_ms'] for r in rs):.0f}"])
    out += ["## Answer quality (auto-graded questions)\n",
            table(["method", "correct/partial/incorrect", "false refusals", "unanswerable refused", "citation grade (0-2)",
                   "median retrieval ms", "median end-to-end ms"], rows), ""]

    # 3b. why answers were refused (verification layers)
    reasons = sorted({r["refusal_reason"] for r in results if r.get("refusal_reason")})
    if reasons:
        rows = [[why] + [sum(1 for r in by(m) if r.get("refusal_reason") == why) for m in methods] for why in reasons]
        verdicts = {m: Counter((r.get("verification") or {}).get("verdict") for r in by(m) if r.get("verification")) for m in methods}
        out += ["## Why answers were refused (counts)\n", table(["reason", *methods], rows),
                "", "Verifier verdicts on answers that reached verification: "
                + "; ".join(f"{m}: " + ", ".join(f"{k} {v}" for k, v in sorted(verdicts[m].items())) for m in methods), ""]

    # 4. by type
    types = sorted({r["type"] for r in results})
    rows = []
    for t in types:
        row = [t]
        for m in methods:
            rs = [r for r in by(m) if r["type"] == t]
            c = Counter(r["correctness"] or "manual" for r in rs)
            row.append(f"{c['correct']}c {c['partially_correct']}p {c['incorrect']}i" + (f" {c['manual']}m" if c["manual"] else ""))
        rows.append(row)
    out += ["## Correctness by question type (c=correct, p=partial, i=incorrect, m=manual review)\n",
            table(["type", *methods], rows), ""]

    # 5. per question
    rows = []
    for qid in sorted({r["qid"] for r in results}):
        for m in methods:
            r = next(x for x in results if x["qid"] == qid and x["method"] == m)
            ret = r["retrieval"]
            rows.append([qid, r["type"], m, r["correctness"] or "manual", "n/a" if r["citation_grade"] is None else r["citation_grade"],
                         fmt(ret["hit"], 0) if ret else "n/a", r["retrieval_ms"], r["total_ms"], r["correctness_note"]])
    out += ["## Per question\n", table(["id", "type", "method", "correctness", "citation", "hit@k", "retr ms", "total ms", "note"], rows), ""]

    # 6. manual review
    manual = [r for r in results if r["correctness"] is None]
    if manual:
        out.append("## Needs human review (ambiguous questions)\n")
        for r in manual:
            cites = ", ".join(f"{c['title']} p.{c['page']}" for c in r["citations"]) or "none"
            out += [f"**{r['qid']} · {r['method']}** — {r['question']}", f"- expected behavior: {r['expected']}",
                    f"- answered (sufficient={r['sufficient']}): {r['answer'][:500]}", f"- citations: {cites}", ""]

    # 7. failures
    bad = [r for r in results if r["correctness"] in ("incorrect", "partially_correct") or r["error"]]
    out.append("## Failures and partial answers\n")
    if not bad:
        out.append("None.\n")
    for r in bad:
        out += [f"**{r['qid']} · {r['method']}** — {r['correctness'] or 'error'}: {r['correctness_note'] or r['error']}",
                f"- question: {r['question']}", f"- answer: {r['answer'][:400] or '(none)'}", ""]

    out += ["## Limitations\n",
            "- Correctness is a first-pass automatic check (key phrases per annotated element); the team must review the "
            "per-question table and the manual items before reporting final grades.",
            "- Relevance is judged per PDF page from annotations written before the run; a correct passage on an unlisted page counts as a miss.",
            "- 15 questions, one run, one corpus: differences between methods are indicative, not statistically significant.",
            "- Q03 and Q13 were run during development (Q13's failure led to a prompt rule), so they are not blind tests.",
            "- Latency excludes one warm-up query (model and index load); vector latency includes the OpenAI embedding call.",
            "- Chunk size was not varied (fixed 450-token sentence-aware chunks within a page).", ""]
    return "\n".join(out)
