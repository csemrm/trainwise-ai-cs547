"""Pure metric and grading functions (no I/O), so they are unit-tested.

Relevance is page-level: a retrieved chunk is relevant if its (document file stem, PDF page) is listed under
the question's `relevant` annotation. Annotations were written from the document text before any run.
"""
import re


def _stem(word: str) -> str:
    """Crude suffix stripping so 'paying'/'pays' match 'pay' and 'reserved'/'reserve' match each other.
    Applied identically to phrases and answers, so it cannot favor either retrieval method."""
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word[:-1] if word.endswith("e") and len(word) > 3 else word


def normalize(text: str) -> str:
    """Lowercase, hyphens as spaces, collapsed whitespace, words stemmed."""
    return " ".join(_stem(w) for w in text.lower().replace("-", " ").split())


def relevant_pages(question: dict, files: dict[str, str]) -> set[tuple[str, int]]:
    return {(files[key], page) for key, pages in question["relevant"].items() for page in pages}


def retrieval_metrics(hit_pages: list[tuple[str, int]], relevant: set[tuple[str, int]], k: int) -> dict | None:
    """hit_pages: ranked (file stem, page) of retrieved chunks. None when the question has no relevance labels.
    precision@k: share of the k slots that are relevant (missing slots count as misses).
    hit@k: any relevant in top k. mrr: 1/rank of first relevant.
    recall@k (capped): distinct relevant pages found / min(#relevant pages, k), because k slots cannot hold more."""
    if not relevant:
        return None
    top = hit_pages[:k]
    flags = [p in relevant for p in top]
    first = next((i for i, f in enumerate(flags, start=1) if f), None)
    found = {p for p in top if p in relevant}
    return {
        "precision": sum(flags) / k,
        "hit": float(any(flags)),
        "mrr": 1 / first if first else 0.0,
        "recall": len(found) / min(len(relevant), k),
    }


def relevance_grade(hit_pages: list[tuple[str, int]], relevant: set[tuple[str, int]], k: int) -> int | None:
    """0 none relevant in top k, 1 some relevant, 2 the rank-1 passage is relevant."""
    if not relevant:
        return None
    top = hit_pages[:k]
    if top and top[0] in relevant:
        return 2
    return 1 if any(p in relevant for p in top) else 0


def element_coverage(answer: str, elements: list[list[str]]) -> tuple[float, list[str]]:
    """Fraction of key elements present (any alternative phrase matches) and the missed elements."""
    text = normalize(answer)
    missed = [alts[0] for alts in elements if not any(normalize(a) in text for a in alts)]
    return (1.0 if not elements else (len(elements) - len(missed)) / len(elements)), missed


def grade_correctness(question: dict, answer_text: str, sufficient: bool) -> tuple[str | None, str]:
    """Automatic first-pass grade plus a note. None means 'needs human review' (ambiguous questions)."""
    if question["grading"] == "manual":
        return None, "manual review required"
    if question["type"] == "unanswerable":
        if not sufficient:
            return "correct", "refused as unsupported"
        trap = [t for t in question.get("trap_phrases", []) if t in answer_text]
        return "incorrect", "answered an unanswerable question" + (f" (used trap figure {trap})" if trap else "")
    if not sufficient:
        return "incorrect", "false refusal: documents contain the answer"
    coverage, missed = element_coverage(answer_text, question["elements"])
    if coverage == 1.0:
        return "correct", "all key elements present"
    note = f"missing: {', '.join(missed)}"
    return ("partially_correct" if coverage >= 0.5 else "incorrect"), note


def grade_citations(
    question: dict, cited_pages: list[tuple[str, int]], relevant: set[tuple[str, int]], sufficient: bool
) -> int | None:
    """2 every cited passage is on an annotated relevant page, 1 some are, 0 none (or no citations on an answer).
    None for refusals and manually graded questions."""
    if question["grading"] == "manual" or not sufficient:
        return 0 if (sufficient and question["type"] == "unanswerable") else None
    if not cited_pages or not relevant:
        return 0
    good = sum(p in relevant for p in cited_pages)
    return 2 if good == len(cited_pages) else (1 if good else 0)
