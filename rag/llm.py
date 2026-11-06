"""LLM client. Anything with `generate(system, user) -> dict`, `verify(system, user) -> dict` and a
`model` attribute can be swapped in (tests use a fake)."""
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
                "choice": {"type": "string"},  # letter of the chosen option for multiple-choice questions, else ""
                "explanation": {"type": "string"},  # multiple choice: why the passages support the choice, else ""
                "clarification": {"type": "string"},  # signal only ("vague" when the question is too vague, else ""); never shown
                "evidence": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"label": {"type": "string"}, "quote": {"type": "string"}},
                        "required": ["label", "quote"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["sufficient_evidence", "answer", "used_sources", "choice", "explanation", "clarification", "evidence"],
            "additionalProperties": False,
        },
    },
}

VERDICTS = ("supported", "partially_supported", "unsupported")

VERIFY_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "support_check",
        "strict": True,
        "schema": {
            "type": "object",
            # order matters: the model writes its reasoning first, then commits to a verdict
            "properties": {
                "reason": {"type": "string"},
                "unsupported_claims": {"type": "array", "items": {"type": "string"}},
                "verdict": {"type": "string", "enum": list(VERDICTS)},
            },
            "required": ["reason", "unsupported_claims", "verdict"],
            "additionalProperties": False,
        },
    },
}


REWRITE_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "search_queries",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"search_queries": {"type": "array", "items": {"type": "string"}}},
            "required": ["search_queries"],
            "additionalProperties": False,
        },
    },
}


class GenerationError(RuntimeError):
    """The language model call failed or returned unusable output."""


class Generator(Protocol):
    model: str

    def generate(self, system: str, user: str) -> dict: ...

    def verify(self, system: str, user: str) -> dict: ...

    def rewrite(self, system: str, user: str) -> dict: ...


class OpenAIChat:
    def __init__(self, model: str | None = None, client=None, verify_model: str | None = None):
        load_env()
        self.model = model or os.getenv("OPENAI_MODEL", DEFAULT_MODEL)
        # the support check can use a stronger model than answer generation (OPENAI_VERIFY_MODEL)
        self.verify_model = verify_model or os.getenv("OPENAI_VERIFY_MODEL") or self.model
        if client is None:
            from openai import OpenAI

            if not os.getenv("OPENAI_API_KEY"):
                raise RuntimeError("OPENAI_API_KEY is not set (add it to .env)")
            client = OpenAI()
        self.client = client

    def _complete(self, system: str, user: str, schema: dict, model: str | None = None) -> dict:
        try:
            response = self.client.chat.completions.create(
                model=model or self.model,
                temperature=0,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                response_format=schema,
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

    def generate(self, system: str, user: str) -> dict:
        return self._complete(system, user, ANSWER_SCHEMA)

    def verify(self, system: str, user: str) -> dict:
        return self._complete(system, user, VERIFY_SCHEMA, self.verify_model)

    def rewrite(self, system: str, user: str) -> dict:
        return self._complete(system, user, REWRITE_SCHEMA)
