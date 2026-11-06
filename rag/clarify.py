"""Cheap, deterministic check for questions that name no subject ("How much does it cost?", "What does it do?").

Language models tend to silently restate such a question as a narrower one they can answer (even a stronger
verifier model did, in our tests), so instead of guessing we ask what the user means before searching.
A pronoun-only subject plus almost no content words is the rule; it is deliberately conservative.
"""
import re

CLARIFICATION = "Which AWS service or topic do you mean?"

_PRONOUN = re.compile(r"\b(it|its|this|that|these|those|they|them|one|ones)\b", re.IGNORECASE)
_WORDS = re.compile(r"[a-z0-9']+")
_FUNCTION_WORDS = frozenset("""
a an and are as at be been but by can could did do does for from get got had has have how i if in into is it its
just me much many more most my of on one ones or our please should so some tell than that the their them these
they this those to us was we were what when where which who whom why will with would you your about
""".split())
MAX_CONTENT_WORDS = 2  # at most this many content words besides the pronoun


def needs_clarification(question: str) -> bool:
    """True when the question has no concrete subject: a bare pronoun and at most two other content words,
    or no content words at all."""
    words = _WORDS.findall(question.lower())
    content = [w for w in words if w not in _FUNCTION_WORDS]
    if not content:
        return True  # nothing but function words, for example "what is it?"
    return bool(_PRONOUN.search(question)) and len(content) <= MAX_CONTENT_WORDS
