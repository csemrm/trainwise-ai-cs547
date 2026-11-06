"""Retrieval-augmented answering with validated citations.

Flow: retrieve top-k passages -> LLM answers only from them (structured JSON) -> every citation
label is checked against the labels actually supplied -> answer is kept only if it still has at
least one valid citation; otherwise a safe "insufficient evidence" reply is returned.

Usage: python -m rag.ask "question" [--method vector|keyword] [--top-k 5] [--no-log]
"""
import re
import time
from dataclasses import dataclass, field

import psycopg

from rag.llm import Generator, GenerationError  # noqa: F401  (re-exported for callers)
from rag.prompt import MAX_QUESTION_CHARS, NO_EVIDENCE, SYSTEM_PROMPT, build_user_prompt, label
from retrieval.embed import Embedder
from retrieval.search import Hit, keyword_search, vector_search

_CITATION = re.compile(r"\[(S\d+)\]")
_LABEL = re.compile(r"S\d+")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_URL = re.compile(r"<?(?:https?|ftp)://[^\s>)]*>?|www\.[^\s>)]+", re.IGNORECASE)


def sanitize_answer(text: str) -> str:
    """Defense in depth only: strip common markdown images, links, autolinks and bare URLs from model output.
    This regex blacklist is NOT sufficient on its own (reference-style images, protocol-relative URLs, entities
    can slip through), so answers must never be rendered as markdown/HTML; the UI uses plain text."""
    text = _IMAGE.sub("", text)
    text = _LINK.sub(lambda m: f"[{m.group(1)}]" if _LABEL.fullmatch(m.group(1)) else m.group(1), text)
    return _URL.sub("[link removed]", text)


@dataclass(frozen=True)
class Citation:
    label: str
    hit: Hit


@dataclass
class Answer:
    question: str
    text: str
    sufficient: bool  # True only if the answer is supported by at least one valid citation
    citations: list[Citation]
    retrieved: list[Hit]
    method: str
    top_k: int
    model: str
    invalid_citations: list[str] = field(default_factory=list)  # labels the model invented (removed)
    retrieval_ms: int = 0
    total_ms: int = 0
    question_id: int | None = None  # set when logged


def check_citations(raw: dict, labels: set[str]) -> tuple[str, list[str], list[str]]:
    """Return (answer text with invalid markers removed, valid labels in order of use, invalid labels)."""
    answer = raw.get("answer")
    answer = sanitize_answer(answer.strip()) if isinstance(answer, str) else ""
    used = raw.get("used_sources")
    # only strict labels (S1, S2...) are ever considered or displayed; anything else is dropped,
    # so model-controlled strings cannot reach the UI through the "invalid citations" warning
    used = [u for u in used if isinstance(u, str) and _LABEL.fullmatch(u)] if isinstance(used, list) else []
    mentioned = _CITATION.findall(answer) + used
    valid: list[str] = []
    invalid: list[str] = []
    for lab in mentioned:
        bucket = valid if lab in labels else invalid
        if lab not in bucket:
            bucket.append(lab)
    for lab in invalid:
        answer = answer.replace(f"[{lab}]", "")
    return re.sub(r"\s{2,}", " ", answer).strip(), valid, invalid


def answer_question(
    conn: psycopg.Connection,
    collection,
    embedder: Embedder,
    generator: Generator,
    question: str,
    top_k: int = 5,
    method: str = "vector",
) -> Answer:
    """Raises ValueError for bad input and GenerationError / backend errors for outages."""
    question = question.strip()
    if not question:
        raise ValueError("question must not be empty")
    if len(question) > MAX_QUESTION_CHARS:
        raise ValueError(f"question must be at most {MAX_QUESTION_CHARS} characters")
    if method not in ("vector", "keyword"):
        raise ValueError("method must be 'vector' or 'keyword'")

    start = time.perf_counter()
    hits = (
        keyword_search(conn, question, top_k)
        if method == "keyword"
        else vector_search(conn, collection, embedder, question, top_k)
    )
    retrieval_ms = round((time.perf_counter() - start) * 1000)

    def result(text, sufficient, citations, invalid=()):
        return Answer(question, text, sufficient, citations, hits, method, top_k, generator.model,
                      list(invalid), retrieval_ms, round((time.perf_counter() - start) * 1000))

    if not hits:  # nothing to ground an answer on: do not call the model at all
        return result(NO_EVIDENCE, False, [])

    raw = generator.generate(SYSTEM_PROMPT, build_user_prompt(question, hits))
    by_label = {label(i): hit for i, hit in enumerate(hits, start=1)}
    text, valid, invalid = check_citations(raw, set(by_label))

    if raw.get("sufficient_evidence") is not True or not text or not valid:
        return result(NO_EVIDENCE, False, [], invalid)
    return result(text, True, [Citation(lab, by_label[lab]) for lab in valid], invalid)


def log_answer(conn: psycopg.Connection, answer: Answer) -> int:
    """Persist the question, its answer, and the retrieved passages (cited flag) in one transaction.
    Only the question text and answer are stored; no user identity."""
    cited = {c.hit.chunk_id for c in answer.citations}
    with conn.transaction():
        question_id = conn.execute(
            "INSERT INTO questions (question_text, answer_text, response_ms) VALUES (%s, %s, %s) RETURNING question_id",
            (answer.question, answer.text, answer.total_ms),
        ).fetchone()[0]
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO retrieval_results (question_id, chunk_id, retrieval_method, rank, score, cited)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [(question_id, h.chunk_id, h.method, h.rank, h.score, h.chunk_id in cited) for h in answer.retrieved],
            )
    answer.question_id = question_id
    return question_id
