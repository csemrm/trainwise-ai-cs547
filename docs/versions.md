# Software versions and access dates

Use these in the report's references and the slide deck. Versions are the ones the evaluation results were produced with (checked 2026-11-06).

| Component | Version | Reference |
|---|---|---|
| Python | 3.12.3 | python.org/doc |
| PostgreSQL | 16.15 (Docker image `postgres:16`) | postgresql.org/docs/16 |
| ChromaDB (Python client) | 1.5.9 | docs.trychroma.com |
| MCP Python SDK (`mcp`) | 2.3.0 | modelcontextprotocol.io |
| OpenAI Python SDK (`openai`) | 3.46.0 | platform.openai.com/docs |
| psycopg | 3.3.8 | psycopg.org/psycopg3/docs |
| PyMuPDF | 2.1 | pymupdf.readthedocs.io |
| tiktoken | 0.14.0 | github.com/openai/tiktoken |
| Streamlit | 1.67.0 | docs.streamlit.io |
| pytest | 9.2.0 | docs.pytest.org |
| ruff | 0.17.4 | docs.astral.sh/ruff |
| Docker Engine | 28.3.2 | docs.docker.com |

Models (API names): answer, rewrite and verification: `gpt-4.1-mini` (the verifier can be set separately with `OPENAI_VERIFY_MODEL`); embeddings: `text-embedding-3-small`.

AWS source documents: downloaded 2026-11-05; titles, URLs and SHA-256 hashes are in `corpus/MANIFEST.md`.

Access date for the web documentation links above: replace with the date your team last opened each page.

Exact dependency ranges are pinned in `requirements.txt` and `requirements-dev.txt`; to record the full resolved set for your submission run `.venv/bin/pip freeze > docs/requirements-lock.txt`.
