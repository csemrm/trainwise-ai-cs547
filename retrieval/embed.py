"""Embedding client. Anything with `embed(list[str]) -> list[list[float]]` can be swapped in."""
import os
from typing import Protocol

from ingestion.config import load_env

DEFAULT_MODEL = "text-embedding-3-small"
BATCH_SIZE = 100


class Embedder(Protocol):
    model: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenAIEmbedder:
    def __init__(self, model: str | None = None, client=None):
        load_env()
        self.model = model or os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL)
        if client is None:
            from openai import OpenAI

            if not os.getenv("OPENAI_API_KEY"):
                raise RuntimeError("OPENAI_API_KEY is not set (add it to .env)")
            client = OpenAI()  # reads OPENAI_API_KEY; the SDK retries rate limits/transient errors
        self.client = client

    def embed(self, texts: list[str]) -> list[list[float]]:
        if any(not t.strip() for t in texts):
            raise ValueError("cannot embed empty text")
        vectors: list[list[float]] = []
        for i in range(0, len(texts), BATCH_SIZE):
            response = self.client.embeddings.create(model=self.model, input=texts[i : i + BATCH_SIZE])
            vectors.extend(d.embedding for d in sorted(response.data, key=lambda d: d.index))
        return vectors
