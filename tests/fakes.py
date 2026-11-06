import hashlib
import math
import re

from ingestion.chunk import Chunk


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder; records what it embedded (no API calls)."""

    model = "fake"

    def __init__(self):
        self.embedded: list[str] = []
        self.calls = 0  # number of embed() invocations (API calls)

    def embed(self, texts):
        self.calls += 1
        self.embedded.extend(texts)
        out = []
        for text in texts:
            vec = [0.0] * 64
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


DEFAULT_VERIFICATION = object()  # sentinel: lets a test pass None as a (malformed) verifier output


class FakeGenerator:
    """Returns a canned model response and records the prompts it was given."""

    model = "fake-llm"

    def __init__(self, response=None, error: Exception | None = None, verification=DEFAULT_VERIFICATION,
                 verify_error=None, rewritten=(), rewrite_error=None):
        self.rewritten = rewritten
        self.rewrite_error = rewrite_error
        self.rewrite_calls: list[tuple[str, str]] = []
        self.response = response
        self.error = error
        self.verification = ({"verdict": "supported", "unsupported_claims": [], "reason": "stated explicitly"}
                             if verification is DEFAULT_VERIFICATION else verification)
        self.verify_error = verify_error
        self.calls: list[tuple[str, str]] = []
        self.verify_calls: list[tuple[str, str]] = []

    def generate(self, system, user):
        self.calls.append((system, user))
        if self.error:
            raise self.error
        return self.response

    def rewrite(self, system, user):
        self.rewrite_calls.append((system, user))
        if self.rewrite_error:
            raise self.rewrite_error
        return {"search_queries": self.rewritten}

    def verify(self, system, user):
        self.verify_calls.append((system, user))
        if self.verify_error:
            raise self.verify_error
        return self.verification


QUOTE_S1 = "The shared responsibility model divides security duties between AWS and the customer."

SECURITY_TEXTS = [
    "The shared responsibility model divides security duties between AWS and the customer.",
    "AWS Identity and Access Management controls who can access which resources.",
    "Encryption at rest and in transit protects customer data.",
]


def make_chunks(texts, prefix, start_page=1, per_page=1):
    return [
        Chunk(i, start_page + i // per_page, f"Section {chr(65 + (i // per_page) % 26)}", t, 10, f"{prefix}-{i:05d}")
        for i, t in enumerate(texts)
    ]
