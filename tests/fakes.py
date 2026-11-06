import hashlib
import math
import re

from ingestion.chunk import Chunk


class FakeEmbedder:
    """Deterministic bag-of-words hashing embedder; records what it embedded (no API calls)."""

    model = "fake"

    def __init__(self):
        self.embedded: list[str] = []

    def embed(self, texts):
        self.embedded.extend(texts)
        out = []
        for text in texts:
            vec = [0.0] * 64
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


class FakeGenerator:
    """Returns a canned model response and records the prompts it was given."""

    model = "fake-llm"

    def __init__(self, response=None, error: Exception | None = None):
        self.response = response
        self.error = error
        self.calls: list[tuple[str, str]] = []

    def generate(self, system, user):
        self.calls.append((system, user))
        if self.error:
            raise self.error
        return self.response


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
