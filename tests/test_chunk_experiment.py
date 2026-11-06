import pytest

from evaluation.chunk_experiment import Piece, chunk_document, score, windows
from ingestion.chunk import chunk_pages, chunk_text, count_tokens
from ingestion.extract import Page

SENT = "AWS provides on-demand compute and storage services. "


def test_windows_match_the_production_chunker():
    text = SENT * 120
    sentences = [s for s in text.split(". ") if s]
    counts = [count_tokens(s + ".") for s in sentences]
    pieces = chunk_document("d", [Page(1, text.strip(), None)], 100, 30, span=False)
    production = chunk_text(text.strip(), 100, 30)
    assert [p.text for p in pieces] == production
    assert windows(counts, 100, 30)  # non-empty and terminating


def test_page_bound_chunks_never_cross_pages_and_spanning_ones_do():
    pages = [Page(1, SENT * 12, None), Page(2, SENT * 12, None), Page(3, SENT * 12, None)]
    bound = chunk_document("d", pages, 200, 30, span=False)
    assert all(p.first_page == p.last_page for p in bound)
    spanning = chunk_document("d", pages, 200, 30, span=True)
    assert any(p.last_page > p.first_page for p in spanning)
    assert len(spanning) < len(bound)  # merging pages needs fewer chunks
    prod = chunk_pages(pages, "d", 200, 30)
    assert [p.text for p in bound] == [c.text for c in prod]  # page-bound == the shipped configuration


@pytest.mark.parametrize("n_tokens", [10, 99])
def test_a_single_long_page_respects_the_token_limit(n_tokens):
    pieces = chunk_document("d", [Page(1, "word " * 400, None)], 100, 10, span=False)
    assert pieces and all(p.tokens <= 100 + n_tokens for p in pieces)


def test_score_counts_a_chunk_relevant_if_it_covers_any_annotated_page():
    relevant = {("doc", 5), ("doc", 6)}
    hits = [Piece("doc", "t", 1, 2, 1), Piece("doc", "t", 4, 5, 1), Piece("other", "t", 5, 5, 1)]
    s = score(hits, relevant)
    assert s["hit"] == 1.0 and s["mrr"] == 0.5 and s["precision"] == 1 / 5
    assert s["recall"] == pytest.approx(1 / 2)  # only page 5 of the two annotated pages was covered
    assert score([Piece("doc", "t", 9, 9, 1)], relevant) == {"hit": 0.0, "precision": 0.0, "mrr": 0.0, "recall": 0.0}
