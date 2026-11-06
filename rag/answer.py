"""Retrieval-augmented answering with verified evidence.

Flow: retrieve top-k passages -> LLM answers only from them (structured JSON with exact quotes) ->
  1. every citation label is checked against the labels actually supplied;
  2. every quote must appear verbatim in the passage it is attributed to (checked in code);
  3. a second, independent model call judges whether the cited passages really support the answer
     (a name in a link list does not);
-> the answer is kept only if all three hold; otherwise a safe "insufficient evidence" reply is returned.

Usage: python -m rag.ask "question" [--method vector|keyword] [--top-k 5] [--no-log] [--no-verify]
"""
import re
import time
import unicodedata
from dataclasses import dataclass, field, replace

import psycopg

from rag.choices import parse_choices
from rag.clarify import CLARIFICATION, needs_clarification
from rag.llm import VERDICTS, GenerationError, Generator  # noqa: F401  (re-exported for callers)
from rag.prompt import (
    MAX_QUESTION_CHARS,
    MAX_QUOTE_CHARS,
    MAX_REWRITE_QUERIES,
    MIN_QUOTE_CHARS,
    MULTIPLE_CHOICE_RULES,
    NO_EVIDENCE,
    REWRITE_MIN_WORDS,
    REWRITE_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    VERIFY_SYSTEM_PROMPT,
    build_user_prompt,
    build_verify_prompt,
    label,
)
from retrieval.embed import Embedder
from retrieval.search import Hit, keyword_search, vector_search

_CITATION = re.compile(r"\[(S\d+)\]")
_LABEL = re.compile(r"S\d+")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_URL = re.compile(r"<?(?:https?|ftp)://[^\s>)]*>?|www\.[^\s>)]+", re.IGNORECASE)
_QUOTE_EDGES = " \t\r\n\"'“”‘’…"  # wrapping quote marks / ellipses, not sentence punctuation
_MAX_CLAIMS, _MAX_NOTE_CHARS = 5, 300
_MAX_CLARIFICATION_CHARS = 200
MULTIPLE_CHOICE_MIN_PASSAGES = 8  # a multiple-choice question searches the stem and each option; read more passages
# AWS papers end every best practice with "Resources / Related documents: • Service A • Service B" link lists.
# A name there says nothing about what the service does, so such text is never accepted as evidence.
_LINK_LIST = re.compile(r"\b(related (documents|videos|examples|best practices|tools|blogs)|further reading|see also)\b", re.IGNORECASE)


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


@dataclass(frozen=True)
class Quote:
    label: str
    text: str  # exact words, verified to occur in the cited passage
    hit: Hit


@dataclass
class Answer:
    question: str
    text: str
    sufficient: bool  # True only if the answer is supported by valid citations, verified quotes and the verifier
    citations: list[Citation]
    retrieved: list[Hit]
    method: str
    top_k: int
    model: str
    invalid_citations: list[str] = field(default_factory=list)  # labels the model invented (removed)
    retrieval_ms: int = 0
    total_ms: int = 0
    question_id: int | None = None  # set when logged
    quotes: list[Quote] = field(default_factory=list)  # verbatim evidence, each checked against its passage
    rejected_quotes: int = 0  # quotes the model gave that do not occur in the passage (discarded)
    verification: dict | None = None  # {verdict, unsupported_claims, reason} from the verifier call
    refusal_reason: str | None = None  # why the safe reply was used (None when answered)
    search_queries: list[str] = field(default_factory=list)  # rewritten queries searched in addition to the question
    choice: str | None = None  # multiple choice: letter of the option the passages support
    options: dict[str, str] | None = None  # multiple choice: parsed {letter: option text}
    clarification: str | None = None  # too-vague question: a short question back to the user (plain text)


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


def _match_form(text: str) -> str:
    """Comparison form: NFKC (fixes ligatures), unified quotes/dashes, lowercase, single spaces."""
    text = unicodedata.normalize("NFKC", text)
    for src, dst in (("‘", "'"), ("’", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-")):
        text = text.replace(src, dst)
    return re.sub(r"\s+", " ", text).strip().lower()


def _skeleton(text: str) -> str:
    """Letters and digits only, lowercase (NFKC first). Comparing skeletons checks that the same words appear in the
    same order while ignoring punctuation, bullets, spacing and PDF glyph noise (a curly apostrophe that the model
    reproduces as a control character, for instance). It cannot make up or reorder words."""
    return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKC", text).lower())


_ELLIPSIS = re.compile(r"\.{3,}|…|\[\s*\.\.\.\s*\]")
_MIN_FRAGMENT = 10  # alphanumeric characters; tiny fragments such as "AWS" cannot stitch a quote together


def _occurs_verbatim(quote: str, passage: str) -> bool:
    """Every ellipsis-separated fragment of the quote must occur in the passage, in order."""
    haystack, position = _skeleton(passage), 0
    fragments = [_skeleton(f) for f in _ELLIPSIS.split(quote)]
    fragments = [f for f in fragments if f]
    if not fragments:
        return False
    for fragment in fragments:
        if len(fragment) < _MIN_FRAGMENT:
            return False
        found = haystack.find(fragment, position)
        if found < 0:
            return False
        position = found + len(fragment)
    return True


def verify_quotes(raw_evidence, by_label: dict[str, Hit], cited: set[str]) -> tuple[list[Quote], int]:
    """Keep only quotes attributed to a cited passage that occur verbatim in that passage's text.
    Returns (verified quotes, number rejected). The model cannot fabricate 'exact text'."""
    if not isinstance(raw_evidence, list):
        return [], 0
    verified: list[Quote] = []
    rejected = 0
    seen: set[tuple[str, str]] = set()
    for item in raw_evidence:
        lab = item.get("label") if isinstance(item, dict) else None
        text = item.get("quote") if isinstance(item, dict) else None
        if not (isinstance(lab, str) and isinstance(text, str)):
            rejected += 1
            continue
        text = text.strip(_QUOTE_EDGES)  # shown to the user as given, punctuation included
        form = _skeleton(text)
        ok = (lab in cited and lab in by_label and MIN_QUOTE_CHARS <= len(text) <= MAX_QUOTE_CHARS
              and not _LINK_LIST.search(text) and _occurs_verbatim(text, by_label[lab].text))
        if not ok:
            rejected += 1
        elif (lab, form) not in seen:
            seen.add((lab, form))
            verified.append(Quote(lab, text, by_label[lab]))
    return verified, rejected


def _clean_verification(raw: dict) -> dict:
    """Normalize verifier output; anything unexpected counts as 'unsupported' (fail closed)."""
    verdict = raw.get("verdict") if isinstance(raw, dict) else None
    claims = raw.get("unsupported_claims") if isinstance(raw, dict) else None
    reason = raw.get("reason") if isinstance(raw, dict) else None
    return {
        "verdict": verdict if verdict in VERDICTS else "unsupported",
        "unsupported_claims": [sanitize_answer(c)[:_MAX_NOTE_CHARS] for c in claims if isinstance(c, str)][:_MAX_CLAIMS]
        if isinstance(claims, list) else [],
        "reason": sanitize_answer(reason)[:_MAX_NOTE_CHARS] if isinstance(reason, str) else "",
    }


def _search(conn, collection, embedder, method: str, query: str, top_k: int) -> list[Hit]:
    if method == "keyword":
        return keyword_search(conn, query, top_k)
    return vector_search(conn, collection, embedder, query, top_k)


def _fuse(result_lists: list[list[Hit]], top_k: int) -> list[Hit]:
    """Reciprocal rank fusion of several result lists (k=60): passages found by more than one query,
    or ranked high by one, come first. A hit keeps the score from the query that found it first."""
    scores: dict[int, float] = {}
    first: dict[int, Hit] = {}
    for hits in result_lists:
        for h in hits:
            scores[h.chunk_id] = scores.get(h.chunk_id, 0.0) + 1.0 / (60 + h.rank)
            first.setdefault(h.chunk_id, h)
    order = sorted(scores, key=lambda cid: (-scores[cid], first[cid].rank))[:top_k]
    return [replace(first[cid], rank=i) for i, cid in enumerate(order, start=1)]


def answer_question(
    conn: psycopg.Connection,
    collection,
    embedder: Embedder,
    generator: Generator,
    question: str,
    top_k: int = 5,
    method: str = "vector",
    verify: bool = True,
    rewrite: bool = False,
    clarify: bool = True,
) -> Answer:
    """Raises ValueError for bad input and GenerationError / backend errors for outages. Verification
    errors also raise (fail closed): an answer is never returned without its verification. Query
    rewriting (long questions only) is an enhancement and fails open to the question as written."""
    question = question.strip()
    if not question:
        raise ValueError("question must not be empty")
    if len(question) > MAX_QUESTION_CHARS:
        raise ValueError(f"question must be at most {MAX_QUESTION_CHARS} characters")
    if method not in ("vector", "keyword"):
        raise ValueError("method must be 'vector' or 'keyword'")

    start = time.perf_counter()
    parsed = parse_choices(question)
    if clarify and not parsed and needs_clarification(question):
        # no concrete subject: ask what the user means instead of letting a model reinterpret the question
        return Answer(question, NO_EVIDENCE, False, [], [], method, top_k, generator.model,
                      total_ms=round((time.perf_counter() - start) * 1000),
                      refusal_reason="needs_clarification", clarification=CLARIFICATION)
    stem, options = parsed if parsed else (question, None)  # multiple choice: search the stem and every option
    k = max(top_k, MULTIPLE_CHOICE_MIN_PASSAGES) if options else top_k
    search_queries: list[str] = []
    if rewrite and len(stem.split()) >= REWRITE_MIN_WORDS:
        try:
            proposed = generator.rewrite(REWRITE_SYSTEM_PROMPT, f"Question: {stem}")
            proposed = proposed.get("search_queries") if isinstance(proposed, dict) else None
            for q in proposed if isinstance(proposed, list) else []:
                q = sanitize_answer(q).strip()[:300] if isinstance(q, str) else ""
                if q and q.lower() != stem.lower() and q not in search_queries:
                    search_queries.append(q)
            search_queries = search_queries[:MAX_REWRITE_QUERIES]
        except GenerationError:
            pass  # enhancement only: fall back to the question as written
    option_queries = list(options.values()) if options else []
    searches = [stem] + option_queries + search_queries
    found = [_search(conn, collection, embedder, method, q, k) for q in searches]
    hits = found[0] if len(found) == 1 else _fuse(found, k)
    retrieval_ms = round((time.perf_counter() - start) * 1000)  # includes the rewrite call when used

    def result(text, sufficient, citations, reason=None, invalid=(), quotes=(), rejected=0, verification=None, choice=None,
               clarification=None):
        return Answer(question, text, sufficient, citations, hits, method, top_k, generator.model,
                      list(invalid), retrieval_ms, round((time.perf_counter() - start) * 1000),
                      quotes=list(quotes), rejected_quotes=rejected, verification=verification, refusal_reason=reason,
                      search_queries=search_queries, choice=choice, options=options, clarification=clarification)

    if not hits:  # nothing to ground an answer on: do not call the model at all
        return result(NO_EVIDENCE, False, [], "no_passages")

    system = SYSTEM_PROMPT + (MULTIPLE_CHOICE_RULES if options else "")
    raw = generator.generate(system, build_user_prompt(stem, hits, options))
    by_label = {label(i): hit for i, hit in enumerate(hits, start=1)}
    text, valid, invalid = check_citations(raw, set(by_label))

    if raw.get("sufficient_evidence") is not True or not text:
        clarify = raw.get("clarification")
        clarify = sanitize_answer(clarify).strip()[:_MAX_CLARIFICATION_CHARS] if isinstance(clarify, str) else ""
        if clarify and raw.get("sufficient_evidence") is not True:  # asking back beats guessing on a vague question
            return result(NO_EVIDENCE, False, [], "needs_clarification", invalid, clarification=clarify)
        return result(NO_EVIDENCE, False, [], "model_insufficient", invalid)
    choice = None
    if options:
        picked = raw.get("choice")
        picked = picked.strip().strip(".)(").upper() if isinstance(picked, str) else ""
        if picked not in options:  # must name one of the offered letters
            return result(NO_EVIDENCE, False, [], "invalid_choice", invalid)
        choice = picked
        # the explanation is part of the answer: same citation checks, and the verifier sees it too
        explanation, exp_valid, exp_invalid = check_citations(
            {"answer": raw.get("explanation"), "used_sources": []}, set(by_label))
        if explanation:
            text = f"{text}\n\n{explanation}"
            valid += [lab for lab in exp_valid if lab not in valid]
            invalid += [lab for lab in exp_invalid if lab not in invalid]
    if not valid:
        return result(NO_EVIDENCE, False, [], "no_valid_citation", invalid)
    quotes, rejected = verify_quotes(raw.get("evidence"), by_label, set(valid))
    if not quotes:
        return result(NO_EVIDENCE, False, [], "no_verified_quote", invalid, rejected=rejected)

    verification = None
    if verify:
        cited = [(lab, by_label[lab]) for lab in valid]
        verification = _clean_verification(
            generator.verify(VERIFY_SYSTEM_PROMPT, build_verify_prompt(stem, text, cited, options, choice)))
        if verification["verdict"] == "unsupported":
            return result(NO_EVIDENCE, False, [], "verification_failed", invalid, rejected=rejected, verification=verification)
    return result(text, True, [Citation(lab, by_label[lab]) for lab in valid], None, invalid, quotes, rejected,
                  verification, choice)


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
