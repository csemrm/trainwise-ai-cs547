# TrainWise AI: proposal addendum (status as of November 2026)

Group 2: Md Al Amin (162995), Md Mostafizur Rahman (164069), Naveena Thalari (164023), Samarah Hiba (164189). CS 547 Advanced Database Systems, Project 2. This addendum updates the proposal dated October 15, 2026; attach it to the original proposal or merge it into a revised copy. It replaces the proposal's "implementation not yet available" status.

## 1. Status

The prototype is implemented, tested and evaluated. Final submission and presentation: December 3, 2026.

## 2. What changed from the proposal, and why

| Proposal | Delivered | Why |
|---|---|---|
| 15 synthetic documents for a fictional IT training academy | 11 public AWS documents on Cloud Practitioner topics (1,387 pages, 1,579 chunks) | The team chose a real topic with real sources; no invented facts to keep consistent. A third-party exam-dump PDF was excluded as copyrighted exam content. |
| Sentence Transformers embeddings | OpenAI `text-embedding-3-small` | No local model install; one API key already needed for generation. |
| Tables `courses`, `document_courses` | `topics`, `document_topics` (the four exam domains); `retrieval_results.cited` added | Fits the new corpus; `cited` enables citation-quality evaluation. |
| 400-600 token chunks | Up to 450 tokens, never crossing a page (about 288 on average) | One page per citation. The chunk-size experiment (below) found no better configuration. |
| Two MCP tools | Three (`list_documents` added) | Clients need document IDs. |
| Keyword vs vector comparison | Keyword, vector and hybrid (fused) retrieval | Hybrid added after the first evaluation. |
| Administrator load/reindex view | Admin page in the UI (off by default) plus command-line tools | Matches the proposal's administrator user. |
| Optional FastAPI | Not used | Streamlit and MCP call the shared services directly. |
| "Answers must be supported by indexed documents" | Four-gate verification: valid citations, exact quotes checked in code, independent support check, withhold if unsure; plus a clarifying question for subject-less questions | Added after the first evaluation showed unsupported answers. |

## 3. Evaluation summary

- Question sets: 15 development questions and 10 held-out questions, annotated before running; the held-out set was written before the post-run-3 improvements were evaluated.
- Single runs vary by a few questions (language models are not fully deterministic), so results are reported as mean and range over three runs (`evaluation/results/run4-aggregate.md`, `heldout-aggregate.md`).
- Development set (13 auto-graded): hybrid 8.0 correct (all runs), vector 7.7 (7 to 8), keyword 5.3 (5 to 6). Held-out (9 auto-graded): vector and hybrid 8.0 correct, 1 partial, 0 incorrect; keyword 7.7.
- Chunk size and chunk spanning: no configuration clearly beat the current one (17 labeled questions, differences of one or two questions).
- Full tables, failures and caveats: `docs/evaluation.md`. Grades are an automatic first pass; human review is described in `docs/grading-guide.md`.

## 4. Mapping to the course rubric (Project 2)

| Category | Evidence |
|---|---|
| Document processing and data modeling | `corpus/`, `ingestion/`, `database/` (schema, ER diagram), `docs/technical-report.md` sections 3, 5, 6 |
| Vector-search implementation | `retrieval/`, `ingestion/index.py`, hybrid and keyword baseline, `docs/evaluation.md` |
| MCP server and tools | `mcp_server/` (3 tools, README, tests, `docs/mcp-sample-requests.md`) |
| AI answers and citations | `rag/`, exact quotes, verification, `app/` UI, `docs/demo-capture.md` |
| Evaluation and testing | `evaluation/` (two question sets, repeated runs, chunk-size experiment), 250+ automated tests |
| Technical report and documentation | `docs/technical-report.md`, `README.md`, `docs/architecture.md` |
| Presentation and slides | `docs/slides-deck/`, `docs/TrainWise_AI_Final_Presentation.pptx`, `docs/demo-script.md`, `docs/rehearsal-checklist.md` |

## 5. Known limitations

See `docs/technical-report.md` section 12. In short: small evaluation, automatic first-pass grading, text-only extraction (tables and figures are flattened), and answer verification roughly doubles response time.
