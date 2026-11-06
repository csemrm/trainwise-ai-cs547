# TrainWise MCP server

Exposes the retrieval services over the Model Context Protocol (stdio transport, official Python `mcp` SDK 2.x). It is a thin adapter: the same `retrieval/` code serves the UI and RAG pipeline.

## Run

```
docker compose up -d                      # Postgres
.venv/bin/python -m ingestion.load        # once
.venv/bin/python -m ingestion.index       # once (needs OPENAI_API_KEY in .env)
.venv/bin/python -m mcp_server            # stdio server (an MCP client launches it)
```

Use it from Claude Code: the repo ships `.mcp.json` (approve the `trainwise` server when prompted), or run `claude mcp add trainwise -- .venv/bin/python -m mcp_server`. Inspect interactively with `npx @modelcontextprotocol/inspector .venv/bin/python -m mcp_server`.

## Tools

| Tool | Inputs | Output |
|---|---|---|
| `search_documents` | `query` (required, non-empty), `top_k` (1-20, default 5), `method` (`vector` default \| `keyword` \| `hybrid`) | `results[]` ranked passages: `rank`, `score`, `text`, `document_id`, `document_title`, `chunk_id`, `vector_id`, `page_number`, `section_label`; plus `count`, `elapsed_ms` |
| `get_document` | `document_id` (required), `page` (optional, 1-based PDF page), `section` (optional, case-insensitive substring of the section label), `offset` (default 0) | `document` metadata (title, category, version, topics, `chunk_count`, `last_page`, `content_hash`), `passages[]` in reading order (max 20 per call), `total_matching`, `truncated` |
| `list_documents` | none | every document with id, title, category, topics, `chunk_count`, `last_page` |

`vector_id` and `chunk_id` trace any citation to the stored text (`get_document` with the result's `document_id` and `page_number`).

## Errors

Failures return `is_error=true` with a readable message and no stack trace or credentials:

| Cause | Message (example) |
|---|---|
| empty query | `query must not be empty` |
| `top_k` out of range | `top_k must be between 1 and 20` |
| unknown document | `document_id 9999 not found` |
| page/section matches nothing | `no passages in document 1 match page=500 section=None (document has pages 1-22)` |
| wrong type / bad `method` / missing argument | schema validation message naming the argument |
| database down | `Database unavailable or failed (OperationalError). Try again later.` |
| embedding API/Chroma failure | `Search backend failed (...). Try again or use method='keyword'.` |

## Security

Returned passage text is untrusted document content. The server `instructions` tell clients to treat it as data, and no tool executes or follows text from documents. Connection strings and API keys are never included in responses.

## Tests and samples

`tests/test_mcp_server.py` drives every tool through a real MCP client session (valid and invalid inputs, pagination, outage handling) and spawns the real server over stdio. Real sample requests and responses against the full corpus are in `docs/mcp-sample-requests.md`, regenerated with `python -m mcp_server.demo_client > docs/mcp-sample-requests.md`.
