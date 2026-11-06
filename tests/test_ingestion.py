import pytest

from ingestion.chunk import chunk_pages, chunk_text, count_tokens
from ingestion.extract import Page, clean_pages


def _raw_page(n: int, body: str, section: str | None = None) -> str:
    footer = f"{section}\n{n}\n" if section else f"{n}\n"
    return f"How AWS Pricing Works\nAWS Whitepaper\n{body}\n{footer}"


def test_clean_removes_repeated_header_and_footer():
    raw = [_raw_page(i, f"Body text {i}.", "Migration Evaluator") for i in range(1, 6)]
    pages = clean_pages(raw)
    assert [p.text for p in pages] == [f"Body text {i}." for i in range(1, 6)]
    assert pages[0].section == "Migration Evaluator"
    assert [p.number for p in pages] == [1, 2, 3, 4, 5]


def test_clean_normalizes_ligatures():
    raw = [_raw_page(i, f"Cost-eﬀective ﬁne-grained access {i}.") for i in range(1, 5)]
    assert clean_pages(raw)[0].text == "Cost-effective fine-grained access 1."


def test_clean_skips_empty_pages_but_keeps_page_numbers():
    raw = [_raw_page(1, "One."), "", _raw_page(3, "Three."), _raw_page(4, "Four.")]
    assert [p.number for p in clean_pages(raw)] == [1, 3, 4]


def test_footer_body_line_with_period_is_kept():
    raw = [_raw_page(i, "Line one.\nA full sentence ends here.") for i in range(1, 5)]
    page = clean_pages(raw)[0]
    assert page.section is None
    assert page.text.endswith("A full sentence ends here.")


SENTENCE = "AWS provides on-demand compute and storage services. "


def test_chunks_respect_max_tokens_and_overlap():
    text = SENTENCE * 200
    chunks = chunk_text(text, max_tokens=100, overlap_tokens=30)
    assert len(chunks) > 1
    assert all(count_tokens(c) <= 100 for c in chunks)
    # overlap: end of chunk i reappears at start of chunk i+1
    assert chunks[0].split(". ")[-2] in chunks[1]


def test_short_text_is_single_chunk():
    assert chunk_text("Just one sentence.") == ["Just one sentence."]


def test_no_sentence_boundaries_is_hard_split():
    text = "word " * 500
    chunks = chunk_text(text, max_tokens=100, overlap_tokens=10)
    assert all(count_tokens(c) <= 100 for c in chunks)
    assert len(chunks) >= 5


def test_overlap_must_be_smaller_than_max():
    with pytest.raises(ValueError):
        chunk_text("x", max_tokens=10, overlap_tokens=10)


def test_chunk_pages_assigns_provenance_and_stable_ids():
    pages = [Page(3, SENTENCE * 80, "Sec A"), Page(7, "Short page.", None)]
    chunks = chunk_pages(pages, "doc", max_tokens=100, overlap_tokens=20)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    assert chunks[0].vector_id == "doc-00000"
    assert chunks[0].page_number == 3 and chunks[0].section_label == "Sec A"
    assert chunks[-1].page_number == 7 and chunks[-1].section_label is None
    assert len({c.vector_id for c in chunks}) == len(chunks)
    # deterministic: same input, same ids and text
    assert chunks == chunk_pages(pages, "doc", max_tokens=100, overlap_tokens=20)
