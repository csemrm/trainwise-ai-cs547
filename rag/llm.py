"""LLM client. Anything with `generate(system, user) -> dict` and a `model` attribute can be swapped in."""
import json
import os
from typing import Protocol

from ingestion.config import load_env

DEFAULT_MODEL = "gpt-4.1-mini"

ANSWER_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "grounded_answer",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "sufficient_evidence": {"type": "boolean"},
                "answer": {"type": "string"},
                "used_sources": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["sufficient_evidence", "answer", "used_sources"],
            "additionalProperties": False,
        },
    },
}


class GenerationError(RuntimeError):
    """The language model call failed or returned unusable output."""


class Generator(Protocol):
    model: str

    def generate(self, system: str, user: str) -> dict: ...


class OpenAIChat:
    def __init__(self, model: str | None = None, client=None):
        load_env()
        self.model = model or os.getenv("OPENAI_MODEL", DEFAULT_MODEL)
        if client is None:
            from openai import OpenAI

            if not os.getenv("OPENAI_API_KEY"):
                raise RuntimeError("OPENAI_API_KEY is not set (add it to .env)")
            client = OpenAI()
        self.client = client

    def generate(self, system: str, user: str) -> dict:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=0,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                response_format=ANSWER_SCHEMA,
            )
            message = response.choices[0].message
        except Exception as exc:  # network, auth, rate limit, invalid model...
            raise GenerationError(f"language model request failed ({type(exc).__name__})") from exc
        if getattr(message, "refusal", None):
            raise GenerationError("the language model refused to answer")
        try:
            data = json.loads(message.content or "")
        except json.JSONDecodeError as exc:
            raise GenerationError("language model returned malformed JSON") from exc
        if not isinstance(data, dict):
            raise GenerationError("language model returned an unexpected structure")
        return data
