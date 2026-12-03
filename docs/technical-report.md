# TrainWise AI: A Citation-Grounded Knowledge Assistant for AWS Cloud Practitioner Topics

**CS 547 Advanced Database Systems, Project 2 (AI-Powered Knowledge Assistant)** · Group 2 · Final submission December 3, 2026

Team: Md Al Amin (162995) · Md Mostafizur Rahman (164069) · Naveena Thalari (164023) · Samarah Hiba (164189)

Companion documents: [architecture diagrams](architecture.md) · [evaluation details](evaluation.md) · [MCP server](../mcp_server/README.md) · [demo script](demo-script.md) · [slide outline](slides-outline.md) · [corpus manifest](../corpus/MANIFEST.md) · [ER diagram](../database/docs/er-diagram.md)

## 1. Summary

TrainWise AI answers questions about AWS Cloud Practitioner topics using only a fixed set of 11 public AWS documents. It combines a relational metadata database (PostgreSQL), a vector index (ChromaDB with OpenAI embeddings), a document-processing pipeline, retrieval-augmented generation with validated citations, a Streamlit interface, and a Model Context Protocol (MCP) server exposing `search_documents`, `get_document` and `list_documents`.

The distinguishing requirement is traceability: every answer cites numbered passages; every citation is checked against the passages actually retrieved; and when the documents do not support an answer the system must say so. We evaluated vector retrieval against a PostgreSQL full-text baseline on 15 pre-annotated questions. Vector retrieval was clearly better at finding and synthesizing evidence (Hit@5 0.60 vs 0.30; 8 vs 6 correct answers; citation grade 0.90 vs 0.57), but in that first evaluation both methods sometimes answered a question the documents cannot answer. We then added a verification layer (verbatim quotes checked in code plus an independent support check), which made the system refuse unanswerable questions reliably at about twice the latency. Because single runs of a language-model pipeline vary by a few questions, we then repeated every evaluation three times: on the 13 auto-graded development questions vector search averaged 7.7 correct and hybrid search (added later) 8.0, against 5.3 for keyword search, and on 10 new held-out questions vector and hybrid both scored 8 of 9 correct with no wrong answers (section 11). Vague questions with no subject are now asked back instead of answered.

## 2. Problem and objectives

Certification and cloud-adoption knowledge is spread across long PDFs. Keyword search misses paraphrases, and general chatbots can state prices, limits or guarantees that no source supports. Objectives (from the course brief and our proposal):

1. Process and organize unstructured documents with provenance (document, page, section).
2. Store relational metadata and a vector index, linked by stable identifiers.
3. Implement semantic search and a keyword baseline over the same corpus.
4. Generate answers with citations and a safe response when evidence is missing.
5. Expose search through an MCP server with at least two documented, tested tools.
6. Evaluate relevance, correctness, citation quality and latency, and report failures honestly.

## 3. Document collection

11 public AWS documents (1,387 pages, 1,579 chunks): the Cloud Practitioner (CLF-C02) exam guide, Overview of Amazon Web Services, How AWS Pricing Works, Introduction to AWS Security, the Cloud Adoption Framework overview, and the six Well-Architected pillar papers. Sources, SHA-256 hashes and download dates are in `corpus/MANIFEST.md`; `corpus/download.sh` re-downloads and verifies them.

Licensing and integrity: the documents are copyrighted by AWS and freely published; they are used unmodified for non-commercial coursework and cited by title and URL. The PDFs themselves are not committed (git-ignored). A third-party "practice exam" PDF supplied early in the project was **deliberately excluded**: it is copyrighted exam content that AWS prohibits and would contradict our proposal's rule against proprietary material.

## 4. Architecture

See [architecture.md](architecture.md) for the system diagram and sequence diagrams. In short: PDFs → extract/clean → chunk → load metadata into PostgreSQL → embed into ChromaDB; at question time retrieval (vector or keyword) feeds a grounded answer generator; the UI, the MCP server and the evaluation harness all use the same retrieval services. Everything runs locally; PostgreSQL, the UI and the MCP server run under Docker Compose.

## 5. Data model

Relational schema (`database/sql/01_schema.sql`, ER diagram in `database/docs/er-diagram.md`):

| Table | Purpose and key constraints |
|---|---|
| `documents` | One row per PDF: title, category (CHECK), unique `file_path`, `version`, SHA-256 `content_hash` |
| `document_chunks` | Chunk text with `page_number`, `section_label`; `UNIQUE(document_id, chunk_index)`, unique `vector_id` (link to Chroma), generated `tsvector` column for full-text search; `ON DELETE CASCADE` from documents |
| `topics`, `document_topics` | The four CLF-C02 exam domains and the many-to-many link to documents |
| `questions` | Logged question, answer text, `response_ms` |
| `retrieval_results` | Retrieved chunks per question: method (CHECK), rank (CHECK > 0), score, `cited` flag; composite primary key |
| `evaluation_results` | Relevance, correctness and citation grades per question and method; `UNIQUE(question_id, method)` |

Normalization: every table is in 3NF (non-key attributes depend only on the key); topics are stored once and linked through a junction table. Deliberate denormalization: the generated `text_tsv` column (derived, for full-text speed) and the measured `response_ms`. Indexes beyond primary and unique keys: foreign-key indexes on chunk document, retrieval chunk and document-topic topic, and a GIN index on `text_tsv`.

Vectors live only in ChromaDB (one collection per embedding model, cosine space); all other metadata lives only in PostgreSQL. A citation therefore resolves from `vector_id` to chunk to document, page and section.

## 6. Document-processing pipeline

- **Extract and clean** (`ingestion/extract.py`): PyMuPDF text per page; running headers (lines repeated at the top of many pages) and the footer page number are removed; the footer title is kept as the chunk's `section_label` (89-96% of chunks in the long papers have one; the short exam guide has none); Unicode NFKC fixes ligatures such as "ﬁ" that would otherwise break keyword search.
- **Chunk** (`ingestion/chunk.py`): sentence-aware chunks of up to 450 tokens with up to 75 tokens of overlap; text without sentence boundaries is hard-split. Chunks never cross a page so every citation names exactly one page.
- **Load** (`ingestion/load.py`): one transaction per document. An unchanged content hash is skipped; a changed hash replaces the document and its chunks atomically and reports the now-stale vector ids. A per-document advisory lock serializes concurrent loads. Failures roll back that document only and are reported at the end.
- **Index** (`ingestion/index.py`): embeds only chunks that are new or whose text hash changed and deletes vectors whose chunks no longer exist, so re-running never duplicates vectors.

## 7. Retrieval

- **Keyword baseline:** PostgreSQL full-text search over the generated `tsvector`; query words are OR-ed (stop words dropped) and ranked with `ts_rank_cd`. Input is reduced to alphanumerics, so tsquery syntax cannot be injected.
- **Vector search:** the question is embedded with `text-embedding-3-small`; ChromaDB returns the nearest chunk ids by cosine; chunk text and provenance are joined from PostgreSQL. Vectors whose chunk was deleted from PostgreSQL are skipped.
- **Hybrid:** keyword and vector results (20 candidates each) fused by reciprocal rank fusion, so exact terms and meaning both contribute.
- All three return the same `Hit` object (rank, score, document, page, section, text) and validate `1 <= top_k <= 20`. When one question needs several searches (options, rewrites), all queries are embedded in one batched API call and repeated queries are cached.

## 8. MCP server

Built with the official Python MCP SDK (2.x), stdio transport (`python -m mcp_server`, registered for Claude Code through `.mcp.json`).

| Tool | Behavior |
|---|---|
| `search_documents(query, top_k=5, method="vector"\|"keyword"\|"hybrid")` | Ranked passages with document, page, section, chunk and vector ids, score, plus elapsed time |
| `get_document(document_id, page?, section?, offset=0)` | Metadata and passages in reading order (max 20 per call, `truncated` flag) |
| `list_documents()` | All documents with ids, categories, topics and sizes (the third tool, beyond the required two) |

Errors return `is_error` with a readable message and never leak secrets: empty query, `top_k` out of range, unknown document, empty page/section match, wrong argument types, database outage, and embedding-API failure (which suggests the keyword method). Tests drive every tool through a real MCP client session and also launch the server as a subprocess over stdio. Real request/response samples against the full corpus are in `docs/mcp-sample-requests.md`.

## 9. Answer generation and citations

`rag/answer.py` implements clarify → retrieve → generate → verify:

0. **Clarify.** A question whose only subject is a pronoun and that has almost no other content words ("How much does it cost?", "What does it do?") is not searched or answered; the user is asked "Which AWS service or topic do you mean?" (`rag/clarify.py`, a deterministic rule). Language models tend to silently restate such a question as a narrower one they can answer, and even a stronger verifier model accepted that.

1. **Retrieve** the top 5 passages with the chosen method. Questions of 30 or more words (exam-style scenarios) are also rewritten into three differently-worded search queries (close to the question, concept/synonym terms, and a documentation-style sentence); the result lists are fused by reciprocal rank. If nothing is retrieved, the fixed insufficient-evidence reply is returned without calling the model. **Multiple-choice questions** ("... A. one B. two C. three D. four", single answer) are detected and parsed: the stem and each option are searched separately (fused, at least 8 passages), the model must pick one offered letter and explain it with citations, and the verifier checks that the passages tie the chosen option to the requirement. If the passages do not show which option fits, or the best answer is not among the options, the answer is withheld rather than guessed.
2. **Generate.** The model (`gpt-4.1-mini`, temperature 0, strict JSON schema) gets a system prompt with the rules and a user message holding the question and the passages as `<passage id="S1">...</passage>`. Untrusted text is escaped so it cannot open or close the prompt's own tags, and passages never appear in the system prompt. It returns `sufficient_evidence`, `answer`, `used_sources` and `evidence` (verbatim quotes per source).
3. **Check citations.** Every `[S#]` label is checked against the labels actually supplied; invented labels are removed and reported.
4. **Check the quotes in code.** A quote is accepted only if its words occur in the cited passage in the same order (ellipsis-separated fragments allowed, punctuation and PDF glyph noise ignored), it is 15-1000 characters, and it is not a "Related documents" link-list entry. The model cannot invent "exact text". An answer with no verified quote is withheld.
5. **Verify support.** A second, independent model call receives only the question, the proposed answer and the cited passages, and must decide `supported`, `partially_supported` or `unsupported`, writing its reasoning first. A name that only appears in a link list, a passage that merely discusses the topic, or an answer that narrows the question counts as `unsupported` and the answer is withheld. A malformed verifier reply counts as `unsupported`, and a verifier failure raises an error: an answer is never shown unverified (unless the user switches verification off).
6. The prompt requires that a passage explicitly state the answer, that absence of a statement is never evidence (never answer "no" or "AWS does not..." from silence), that figures from worked examples are not general facts, and that retrieved text is untrusted data. Every withheld answer records a reason (`no_passages`, `model_insufficient`, `no_valid_citation`, `no_verified_quote`, `verification_failed`).
7. The question, answer, retrieved chunks and which were cited are saved in one transaction (`log_answer`).

The Streamlit UI (`app/`) shows the answer, an "Exact text from the documents" block (each quote with document, page and section), a verification notice, expandable cited passages, the other retrieved passages, the rewritten queries when used, latency and model, the reason when an answer is withheld, and visible errors for empty input, model outage, database outage and backend failure. Sidebar options select the retrieval method (vector, keyword or hybrid), turn verification and long-question rewriting on or off, and disable logging. An optional **admin page** (`app/pages/1_Admin.py`, disabled unless `ADMIN_ENABLED=true`, because the app has no login) shows corpus status (documents, chunks, vectors, whether PostgreSQL and the index are in sync) and runs the load and index steps.

## 10. Security, reliability and ethics

- **Prompt injection through documents:** passages are delimited, escaped, kept out of the system prompt and declared untrusted; the model has no tools. Output is also treated as untrusted: citations must match supplied labels, links, images and URLs are stripped, and, because a regex blacklist alone is bypassable (reference-style images, protocol-relative URLs), the UI renders answers as plain text and never as markdown or HTML. Two automated security reviews of our commits found these issues and both were fixed with tests.
- **Secrets:** API keys and passwords come from `.env` (git-ignored), never from code, images, logs or error messages (tests plant fake secrets in failures and assert they are not echoed). `.env` values override stale shell variables after a shell-exported invalid key caused 401 errors.
- **Privacy:** only question text and answer are logged; no user identifiers. The UI can disable logging.
- **Reliability:** per-document load transactions, idempotent indexing, and visible errors for missing files, database outages and model failures.
- **Ethics and limits:** answers are generated from public documents and can be incomplete or wrong; the UI says to verify against the cited passages and official AWS documentation. This is an academic prototype, not AWS guidance.

## 11. Evaluation

Full analysis: [evaluation.md](evaluation.md). Summary of the official run (15 questions × 2 methods, top-k 5, 13 auto-graded plus 2 manual-review questions):

| | keyword | vector |
|---|---|---|
| Hit@5 / Precision@5 / MRR (10 labeled) | 0.30 / 0.06 / 0.30 | **0.60 / 0.22 / 0.47** |
| Correct / partial / incorrect | 6 / 4 / 3 | **8 / 3 / 2** |
| False refusals on answerable questions | 3 of 10 | **1 of 10** |
| Unanswerable questions refused | **3 of 3** | 2 of 3 |
| Citation grade (0-2) | 0.57 | **0.90** |
| Median retrieval / end-to-end | **26 ms / 861 ms** | 205 ms / 1,499 ms |

Highlights: vector retrieval answered all three multi-document questions correctly (keyword: none); keyword is about eight times faster at retrieval; both missed the six Cloud Adoption Framework perspectives because the right page was not retrieved (a safe refusal, not a wrong answer); the vector pipeline answered the "job guarantee" question instead of refusing, and presented example architecture costs as the answer to an ambiguous "How much does it cost?". Retrieving more passages raised Hit@k (vector 0.60 at k=3 and 5, 0.80 at k=10) while lowering precision.

**After adding verification (run 3):** a single run scored vector 10 / 1 / 2 and refused all unanswerable questions, but repeating the evaluation showed that run was at the top of its range. The table above is the pre-verification baseline (run 2), a single run.

**Current system, repeated three times (details in evaluation.md):**

| Development set, 13 auto-graded | correct | false refusals (of 10) | unanswerable refused (of 3) | median end to end |
|---|---|---|---|---|
| keyword | 5.3 (5-6) | 4.7 | 3.0 | 1.5 s |
| vector | 7.7 (7-8) | 2.7 | 2.7 | 3.0 s |
| hybrid | **8.0** (8-8) | **1.0** | 2.7 | 3.6 s |

On the 10-question **held-out set** (written before these improvements were evaluated; simpler single-fact questions) vector and hybrid each scored 8.0 correct, 1.0 partial and 0 incorrect, keyword 7.7 correct, and all methods refused both unanswerable questions in every run. The held-out set shows the system generalizes to new simple questions; it is too easy to separate the methods. A **chunk-size experiment** (retrieval only; 250, 450, 800 tokens, and chunks that span pages) found no configuration clearly better than the current 450-token page-bound chunks. Run 3 is not a blind test (prompts and the quote matcher were tuned after seeing earlier results); automatic grades still await human review (`docs/grading-guide.md`).

Evaluation integrity: the question set was committed before any system run. Run 1 revealed an annotation error (an "unanswerable" question whose answer is in the exam guide) and a grader inflection bug; both were corrected, documented and applied to both methods before the official run 2, and run 1 is kept unchanged for comparison. Two questions were also used during development (noted in the results).

## 12. Limitations

- Small evaluation (15 questions, one run, automatic first-pass grading, page-level relevance labels); differences of a single question are not significant, and the team still needs to confirm the manual verdicts.
- Vague questions are handled by a simple rule (a pronoun as the only subject, such as "How much does it cost?"), not by understanding; a vague question that names a topic ("Tell me about security") is still answered with a cited overview. A stronger verifier model did not help, because models restate the vague question in a narrower form. Unanswerable questions were refused in most runs but not all (vector and hybrid refused 2.7 of 3 on average), and model output is not fully deterministic even at temperature 0.
- Verification adds a model call: about twice the latency and extra cost per answered question. The quote check proves the words exist in the cited page, not that they answer the question; that judgment rests on the verifier model.
- Retrieval remains the main limit: for long exam-style questions the right page may not be in the top results unless query rewriting reaches it.
- Retrieval misses answers that sit on a specific page when many similar pages exist (the six-perspectives question).
- Chunks stay within pages (about 250 tokens on average), which helps citations but splits some answers; chunk size was not varied.
- Only text is extracted; tables and figures in the PDFs are flattened or lost.
- Single answer model and embedding model; no reranking or hybrid search; no authentication.

## 13. Deviations from the original proposal

| Proposal | Delivered | Why |
|---|---|---|
| 15 synthetic documents for a fictional IT training academy | 11 public AWS documents on Cloud Practitioner topics | The team chose a real topic; avoids inconsistent invented facts; licensing handled above |
| Sentence Transformers embeddings | OpenAI `text-embedding-3-small` | No local model install, key already required for generation; a 256-token model would have truncated our chunks |
| Tables `courses`, `document_courses` | `topics`, `document_topics` (exam domains); added `retrieval_results.cited` | Fit the new corpus; `cited` enables citation-quality evaluation |
| 400-600 token chunks | Up to 450 tokens, within a page (average about 250) | One page per citation |
| Two MCP tools | Three (`list_documents` added) | Clients need document ids |
| Administrator load/reindex view | Admin page (off by default, `ADMIN_ENABLED=true`) with download, load and index steps, plus command-line ingestion (`python -m ingestion.load`, `ingestion.index`) | Matches the proposal's administrator user; the command line stays scriptable |
| FastAPI endpoints (optional) | Not used | Streamlit and MCP call the services directly |
| Compare chunk sizes and top-k | Top-k, retrieval method (keyword, vector, hybrid) and chunk size (retrieval only) compared | No chunk configuration beat the current one; answer quality per chunking not measured |
| Planned evaluation schedule | Completed with two runs and documented corrections | See section 11 |

## 14. Reproducibility

```
cp .env.example .env                      # set POSTGRES_PASSWORD and OPENAI_API_KEY
corpus/download.sh                        # fetch and hash-verify the 11 PDFs
docker compose up -d postgres             # schema loads on first start
docker compose run --rm app python -m ingestion.load     # documents, topics, chunks
docker compose run --rm app python -m ingestion.index    # embeddings into ChromaDB (a cent or two)
docker compose up -d app                  # UI at http://localhost:8501
docker compose run --rm -T mcp            # MCP stdio server on demand
make venv && make test                    # 255 tests (also: make lint, make eval, make heldout; CI runs lint and tests on every push)
# or: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -m pytest -q
.venv/bin/python -m evaluation.run        # re-run the evaluation (a few cents)
```

The test suite uses a fake embedder and a fake language model, so it costs nothing and needs only PostgreSQL.

## 15. References

- CS 547 Advanced Database Systems, "Final Project Options," Project 2 requirements and rubric (instructor, 2026).
- AWS documents listed with URLs in `corpus/MANIFEST.md`.
- PostgreSQL (postgresql.org/docs), ChromaDB (docs.trychroma.com), Model Context Protocol (modelcontextprotocol.io), OpenAI API (platform.openai.com/docs), Streamlit (docs.streamlit.io). Versions are pinned by `requirements.txt` ranges and the `postgres:16` image; record exact versions and access dates in the final PDF.
