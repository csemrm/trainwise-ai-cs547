import json
from pathlib import Path

import psycopg
import pytest

from evaluation.metrics import (element_coverage, grade_citations, grade_correctness, normalize, relevance_grade,
                                relevant_pages, retrieval_metrics)
from evaluation.report import summarize
from evaluation.run import evaluate, top_k_sweep, write_outputs
from ingestion.config import connect
from tests.fakes import QUOTE_S1, FakeGenerator

EVIDENCE = [{"label": "S1", "quote": QUOTE_S1}]
ROOT = Path(__file__).resolve().parent.parent
QS = json.loads((ROOT / "evaluation" / "questions.json").read_text())
CATALOG = json.loads((ROOT / "corpus" / "catalog.json").read_text())
A, B, C, D = ("a", 1), ("a", 2), ("b", 1), ("c", 9)


def test_normalize_ignores_case_hyphens_and_spacing():
    assert normalize("Pay-As-You-Go\n  go") == "pay as you go go"


@pytest.mark.parametrize("answer,phrase", [
    ("AWS lets you pay-as-you-go", "pay as you go"),
    ("paying as you go and paying for what you use", "pay for what you use"),
    ("Reserved Instance pricing", "reserved instances"),
    ("buy reserving capacity", "reserve"),
    ("auto scaling groups", "scal"),
    ("Customers are responsible", "customer"),
])
def test_element_matching_tolerates_inflection(answer, phrase):
    assert element_coverage(answer, [[phrase]])[0] == 1.0


@pytest.mark.parametrize("answer,phrase", [
    ("Savings Plans", "reserved instances"),
    ("security group", "sustainability"),
    ("data storage", "data transfer"),
])
def test_element_matching_does_not_overmatch(answer, phrase):
    assert element_coverage(answer, [[phrase]])[0] == 0.0


def test_retrieval_metrics_precision_hit_mrr_and_capped_recall():
    m = retrieval_metrics([D, A, D, B, D], {A, B, C}, k=5)
    assert m == {"precision": 2 / 5, "hit": 1.0, "mrr": 1 / 2, "recall": 2 / 3}
    assert retrieval_metrics([D, D], {A}, k=5) == {"precision": 0.0, "hit": 0.0, "mrr": 0.0, "recall": 0.0}
    # many relevant pages: recall is capped by what k slots can hold
    assert retrieval_metrics([A, B, C], set((x, 1) for x in "abcdefgh"), k=3)["recall"] == 2 / 3
    assert retrieval_metrics([A], set(), k=5) is None  # no labels
    # repeated retrieval of one relevant page is not double counted in recall
    assert retrieval_metrics([A, A, A], {A, B}, k=3)["recall"] == 1 / 2


def test_relevance_grade():
    assert relevance_grade([A, D], {A}, 5) == 2
    assert relevance_grade([D, A], {A}, 5) == 1
    assert relevance_grade([D, D], {A}, 5) == 0
    assert relevance_grade([A], set(), 5) is None


def test_element_coverage_accepts_alternatives_and_reports_misses():
    cov, missed = element_coverage("You must pay-as-you-go; reserve capacity.", [["pay as you go"], ["reserve"], ["savings"]])
    assert cov == 2 / 3 and missed == ["savings"]
    assert element_coverage("anything", []) == (1.0, [])


Q_AUTO = {"grading": "auto", "type": "direct", "elements": [["alpha"], ["beta"], ["gamma"], ["delta"]]}
Q_UNANS = {"grading": "auto", "type": "unanswerable", "elements": [], "trap_phrases": ["272.66"]}


@pytest.mark.parametrize("answer,sufficient,expected", [
    ("alpha beta gamma delta", True, "correct"),
    ("alpha beta", True, "partially_correct"),
    ("alpha", True, "incorrect"),
    ("alpha beta gamma delta", False, "incorrect"),  # refused although documents contain the answer
])
def test_grade_correctness_answerable(answer, sufficient, expected):
    assert grade_correctness(Q_AUTO, answer, sufficient)[0] == expected


def test_grade_correctness_unanswerable_and_manual():
    assert grade_correctness(Q_UNANS, "refusal text", False)[0] == "correct"
    grade, note = grade_correctness(Q_UNANS, "It costs $272.66", True)
    assert grade == "incorrect" and "272.66" in note
    assert grade_correctness({"grading": "manual", "type": "ambiguous"}, "x", True)[0] is None


def test_grade_citations():
    rel = {A, B}
    assert grade_citations(Q_AUTO, [A, B], rel, True) == 2
    assert grade_citations(Q_AUTO, [A, D], rel, True) == 1
    assert grade_citations(Q_AUTO, [D], rel, True) == 0
    assert grade_citations(Q_AUTO, [], rel, True) == 0  # confident answer without citations
    assert grade_citations(Q_AUTO, [], rel, False) is None  # refusal: nothing to grade
    assert grade_citations(Q_UNANS, [D], set(), True) == 0  # answered the unanswerable
    assert grade_citations({"grading": "manual", "type": "ambiguous"}, [A], rel, True) is None


def test_question_set_is_well_formed_and_matches_the_proposal_requirements():
    qs = QS["questions"]
    assert len(qs) == 15 and len({q["id"] for q in qs}) == 15
    types = {q["type"] for q in qs}
    assert types == {"direct", "multi_document", "paraphrase", "ambiguous", "unanswerable"}
    demo_types = [q["type"] for q in qs if q["demo"]]
    assert sorted(demo_types) == sorted(types)  # exactly one demo case per required type
    stems = {Path(d["file"]).stem for d in CATALOG["documents"]}
    assert set(QS["files"].values()) <= stems
    for q in qs:
        assert q["question"].strip() and q["expected"].strip()
        assert set(q["relevant"]) <= set(QS["files"])
        if q["type"] in ("unanswerable", "ambiguous"):
            assert q["relevant"] == {}
        else:
            assert q["elements"] and q["relevant"]
            assert all(isinstance(p, int) and p > 0 for pages in q["relevant"].values() for p in pages)
        assert q["grading"] == ("manual" if q["type"] == "ambiguous" else "auto")


def test_every_annotated_relevant_page_exists_in_the_loaded_corpus():
    """Catches annotation typos against the real database (skipped when the corpus is not loaded)."""
    try:
        conn = connect()
        rows = conn.execute("SELECT d.file_path, max(c.page_number) FROM documents d JOIN document_chunks c USING (document_id) GROUP BY 1").fetchall()
    except psycopg.Error:
        pytest.skip("PostgreSQL not available")
    if not rows:
        pytest.skip("corpus not loaded")
    last_page = {Path(p).stem: n for p, n in rows}
    for q in QS["questions"]:
        for stem, page in relevant_pages(q, QS["files"]):
            assert page <= last_page[stem], f"{q['id']}: {stem} has no page {page}"


def test_evaluate_end_to_end_with_fakes_and_db_recording(corpus):
    qs = {"files": {"sec": "sec"}, "questions": [
        {"id": "T1", "type": "direct", "grading": "auto", "question": "shared responsibility model security AWS",
         "expected": "x", "elements": [["shared"], ["customer"]], "relevant": {"sec": [1]}},
        {"id": "T2", "type": "unanswerable", "grading": "auto", "question": "guaranteed employment payroll",
         "expected": "refuse", "elements": [], "relevant": {}},
    ]}
    class PerQuestionGenerator(FakeGenerator):
        """Quotes real text for the answerable question and invents a quote for the unanswerable one, so the
        outcome does not depend on how the toy embedder happens to rank passages."""

        def generate(self, system, user):
            fabricated = "payroll" in user
            self.response = {"sufficient_evidence": True, "answer": "Security is shared with the customer [S1].",
                             "used_sources": ["S1"], "evidence": [{"label": "S1", "quote": (
                                 "AWS guarantees every certified person a job and payroll." if fabricated else QUOTE_S1)}]}
            return super().generate(system, user)

    gen = PerQuestionGenerator()
    title_stem = {"Security Doc": "sec", "Pricing Doc": "price"}
    results = evaluate(corpus.db, corpus.collection, corpus.embedder, gen, qs, 3, True, title_stem)
    assert [(r["qid"], r["method"]) for r in results] == [("T1", "keyword"), ("T1", "vector"), ("T2", "keyword"), ("T2", "vector")]
    t1 = next(r for r in results if r["qid"] == "T1" and r["method"] == "vector")
    assert t1["correctness"] == "correct" and t1["citation_grade"] == 2 and t1["retrieval"]["hit"] == 1.0
    assert t1["citations"][0]["relevant"] is True and t1["retrieved"][0]["relevant"] is True
    t2 = next(r for r in results if r["qid"] == "T2" and r["method"] == "vector")
    # the fake model "answers" but its quote is not in the retrieved passage, so quote verification
    # turns the answer into a refusal, which is the correct behavior for an unanswerable question
    assert t2["correctness"] == "correct" and t2["sufficient"] is False and t2["refusal_reason"] == "no_verified_quote"
    rows = corpus.db.execute("SELECT method, correctness_grade, citation_grade FROM evaluation_results ORDER BY evaluation_id").fetchall()
    assert len(rows) == 4 and ("vector", "correct", 2) in rows
    assert corpus.db.execute("SELECT count(*) FROM questions").fetchone()[0] == 4


def test_failed_call_is_recorded_not_fatal(corpus):
    from rag.llm import GenerationError

    qs = {"files": {}, "questions": [{"id": "T1", "type": "direct", "grading": "auto", "question": "shared security AWS",
                                      "expected": "x", "elements": [["a"]], "relevant": {}}]}
    results = evaluate(corpus.db, corpus.collection, corpus.embedder,
                       FakeGenerator(error=GenerationError("language model request failed (APIError)")), qs, 3, False, {})
    assert len(results) == 2 and all(r["error"] and "APIError" in r["error"] for r in results)


def test_sweep_report_and_output_files(corpus, tmp_path):
    qs = {"files": {"sec": "sec"}, "questions": [
        {"id": "T1", "type": "direct", "grading": "auto", "question": "shared responsibility model security AWS",
         "expected": "x", "elements": [["shared"]], "relevant": {"sec": [1]}},
        {"id": "T2", "type": "ambiguous", "grading": "manual", "question": "security", "expected": "broad",
         "elements": [], "relevant": {}}]}
    title_stem = {"Security Doc": "sec", "Pricing Doc": "price"}
    gen = FakeGenerator({"sufficient_evidence": True, "answer": "Shared [S1].", "used_sources": ["S1"], "evidence": EVIDENCE})
    results = evaluate(corpus.db, corpus.collection, corpus.embedder, gen, qs, 3, False, title_stem)
    import evaluation.run as run_module
    run_module_title = run_module.stems_by_title
    run_module.stems_by_title = lambda: title_stem
    try:
        sweep = top_k_sweep(corpus.db, corpus.collection, corpus.embedder, qs)
    finally:
        run_module.stems_by_title = run_module_title
    assert set(sweep) == {"keyword", "vector"} and set(sweep["vector"]) == {"3", "5", "10"}
    assert len(sweep["vector"]["3"]) == 1  # only labeled questions are swept
    meta = {"timestamp": "t", "model": "m", "embedding_model": "e", "top_k": 3, "n_questions": 2}
    write_outputs(tmp_path / "run", results, sweep, meta)
    summary = (tmp_path / "run" / "summary.md").read_text()
    for heading in ("Retrieval quality", "Number of retrieved passages", "Answer quality", "Per question",
                    "Needs human review", "Limitations"):
        assert heading in summary
    assert (tmp_path / "run" / "results.csv").read_text().count("\n") == 5  # header + 4 runs
    assert json.loads((tmp_path / "run" / "results.json").read_text())["meta"]["model"] == "m"
    assert summarize(results, {}, meta)  # works without a sweep
