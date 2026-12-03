# TrainWise AI

A citation-grounded question-answering assistant for AWS Cloud Practitioner topics, built for **CS 547 Advanced Database Systems, Project 2**. It answers only from 11 public AWS documents, shows the exact words from the documents (with page numbers) that support each answer, checks every answer with a second verification step, says so when the documents do not contain an answer, and exposes search through an MCP server.

**Group 2:** Md Al Amin (162995) · Md Mostafizur Rahman (164069) · Naveena Thalari (164023) · Samarah Hiba (164189)

Stack: PostgreSQL 16 (metadata, full-text baseline, logs) · ChromaDB (vectors) · OpenAI `text-embedding-3-small` and `gpt-4.1-mini` · Streamlit · MCP (Python SDK 2.x) · Docker Compose · pytest.

## Quick start (Docker)

Prerequisites: Docker, an OpenAI API key, `curl`.

```
cp .env.example .env                       # set POSTGRES_PASSWORD and OPENAI_API_KEY
corpus/download.sh                         # downloads and hash-verifies the 11 AWS PDFs into corpus/raw (git-ignored); or use the Admin page (ADMIN_ENABLED=true), step 1
docker compose up -d postgres              # schema loads automatically on first start
docker compose run --rm app python -m ingestion.load     # documents, topics, chunks -> PostgreSQL
docker compose run --rm app python -m ingestion.index    # embeddings -> ChromaDB (about a cent)
docker compose up -d app                   # open http://localhost:8501
```

MCP server on demand: `docker compose run --rm -T mcp`. In Claude Code, `.mcp.json` registers it (see [mcp_server/README.md](mcp_server/README.md)).

Security note: PostgreSQL and the UI are published on `127.0.0.1` only. The UI has no authentication and each question spends OpenAI credits, so do not expose it to a network without an authenticating reverse proxy.

## Local development

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
docker compose up -d postgres
.venv/bin/python -m pytest -q                              # 255 tests; need PostgreSQL, no API calls or cost
.venv/bin/python -m ingestion.load && .venv/bin/python -m ingestion.index
.venv/bin/python -m rag.ask "Who patches the guest OS on EC2?"
.venv/bin/python -m streamlit run app/streamlit_app.py
.venv/bin/python -m evaluation.run                         # 15-question evaluation (a few cents)
```

Shortcuts: `make help` lists them (`make test`, `make lint`, `make up`, `make ingest`, `make eval`, `make heldout`). CI (`.github/workflows/ci.yml`) runs lint and the tests on every push. The optional admin page (corpus status, load, re-index) is off unless `ADMIN_ENABLED=true` in `.env`; the app has no login, so only enable it on a machine you control.

## Layout

| Path | Purpose |
|---|---|
| `corpus/` | Catalog, manifest (sources, hashes, licensing), download script |
| `database/` | SQL schema and indexes, ER diagram |
| `ingestion/` | Extract, clean, chunk, load into PostgreSQL, index into ChromaDB |
| `retrieval/` | Keyword and vector search, document lookup (shared by every client) |
| `rag/` | Grounded answers, citation validation, logging |
| `mcp_server/` | MCP server (`search_documents`, `get_document`, `list_documents`) |
| `app/` | Streamlit UI |
| `evaluation/` | Annotated question set, metrics, runner, results |
| `docs/` | Technical report, architecture, evaluation, demo script, slides (source and .pptx), grading guide, rehearsal checklist, proposal addendum, versions |
| `tests/` | Pytest suite with fake embedder and fake LLM |

## Documentation

[Full project report](docs/full-project-report.md) · [Beginner guide](docs/beginner-guide.md) · [Technical report](docs/technical-report.md) · [Architecture and ER diagrams (PDF)](docs/diagrams/trainwise-diagrams.pdf) · [Architecture](docs/architecture.md) · [Evaluation](docs/evaluation.md) · [Demo script](docs/demo-script.md) · [Slide outline](docs/slides-outline.md) · [Grading guide](docs/grading-guide.md) · [Rehearsal checklist](docs/rehearsal-checklist.md) · [Proposal addendum](docs/proposal-addendum.md) · [Versions](docs/versions.md) · [Corpus manifest](corpus/MANIFEST.md) · [Contributor notes for AI assistants](CLAUDE.md)

## Important notes

- Answers come from public AWS documents and can be incomplete or wrong. This is an academic prototype, not AWS guidance. Verify against the cited passages.
- `.env` holds secrets and is git-ignored. Never commit it. The AWS PDFs are not committed either.
- A third-party "practice exam" PDF is intentionally not used (copyrighted exam content).
