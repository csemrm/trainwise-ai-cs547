# TrainWise AI: Full Project Report

**A citation-grounded knowledge assistant for AWS Cloud Practitioner topics**

CS 547 Advanced Database Systems, Project 2 (AI-Powered Knowledge Assistant) · Group 2 · Final submission December 3, 2026

Team: Md Al Amin (162995) · Md Mostafizur Rahman (164069) · Naveena Thalari (164023) · Samarah Hiba (164189)

---

## Contents

0. Deliverables checklist
1. Executive summary
2. Project proposal (summary and changes)
3. Document collection
4. System architecture
5. Relational metadata schema
6. Document-processing pipeline
7. Vector-search implementation
8. MCP server
9. AI question-answering interface
10. Evaluation questions and results
11. Limitations and ethical considerations
12. Final technical report, presentation and slides
13. Reproducibility
14. References

---

## 0. Deliverables checklist

| # | Required deliverable | Where it is | Section |
|---|---|---|---|
| 1 | Project proposal | `TrainWise_AI_CS547_Project_2_Proposal.docx` (project root) and `docs/proposal-addendum.md` | 2 |
| 2 | Description of the selected document collection | `corpus/MANIFEST.md`, `corpus/catalog.json` | 3 |
| 3 | System architecture diagram | `docs/architecture.md`, `docs/diagrams/trainwise-diagrams.pdf` (and SVGs) | 4 |
| 4 | Relational metadata schema | `database/sql/01_schema.sql`, `02_indexes.sql`, `database/docs/er-diagram.md` | 5 |
| 5 | Document-processing pipeline | `ingestion/` (extract, chunk, load, index) | 6 |
| 6 | Vector-search implementation | `retrieval/`, `ingestion/index.py`, ChromaDB | 7 |
| 7 | MCP server with at least two tools | `mcp_server/` (three tools), `mcp_server/README.md`, `docs/mcp-sample-requests.md` | 8 |
| 8 | AI question-answering interface | `app/` (Streamlit), `rag/` | 9 |
| 9 | Evaluation questions and results | `evaluation/questions.json`, `evaluation/results/`, `docs/evaluation.md` | 10 |
| 10 | Limitations and ethical considerations | This report, section 11 | 11 |
| 11 | Final technical report | `docs/technical-report.md` and this document | 12 |
| 12 | Final presentation | `docs/demo-script.md`, `docs/rehearsal-checklist.md` | 12 |
| 13 | Presentation slides | `docs/TrainWise_AI_Final_Presentation.pptx`, `docs/slides-deck/` | 12 |

Remaining before submission (people, not code): the team must review the automatic grades (`docs/grading-guide.md`) and rehearse the presentation.

---

## 1. Executive summary

TrainWise AI answers questions about AWS Cloud Practitioner (CLF-C02) topics using only a fixed collection of 11 public AWS documents. It is a Retrieval-Augmented Generation (RAG) system: it first retrieves relevant passages, then asks a language model to answer only from them.

The distinguishing requirement is **traceability**. Every answer cites numbered passages, shows the exact words from the documents with page numbers, and passes three checks before it is shown. When the documents do not support an answer, the system says so instead of guessing.

The system combines:

- **PostgreSQL 16** for relational metadata, a keyword-search baseline and logs.
- **ChromaDB** with OpenAI `text-embedding-3-small` embeddings for vector search.
- **A document-processing pipeline** that extracts, cleans, chunks and indexes the PDFs.
- **A RAG pipeline** (OpenAI `gpt-4.1-mini`) with citation validation, exact-quote checking and an independent support check.
- **A Streamlit interface** and an **MCP server** with three tools.
- **A pre-annotated evaluation** comparing keyword, vector and hybrid retrieval.

Main findings: vector retrieval was clearly better than keyword retrieval at finding and synthesizing evidence (first evaluation: Hit@5 0.60 vs 0.30; 8 vs 6 correct answers; citation grade 0.90 vs 0.57), while keyword search was about eight times faster at retrieval. Both sometimes answered a question the documents cannot answer, so we added a verification layer, which made refusal of unanswerable questions reliable at about twice the latency. Because language-model output varies between runs, we repeated the evaluation three times: on the 13 auto-graded development questions hybrid averaged 8.0 correct, vector 7.7 and keyword 5.3.

---

## 2. Project proposal

The original proposal (dated October 15, 2026) is the starting point for requirements. It is superseded where the table below lists a change; the same table appears in `docs/proposal-addendum.md`, which can be attached to the proposal.

**Problem.** Certification and cloud-adoption knowledge is spread across long PDFs. Keyword search misses paraphrases, and general chatbots can state prices, limits or guarantees that no source supports.

**Objectives.**

1. Process and organize unstructured documents with provenance (document, page, section).
2. Store relational metadata and a vector index, linked by stable identifiers.
3. Implement semantic search and a keyword baseline over the same corpus.
4. Generate answers with citations and a safe response when evidence is missing.
5. Expose search through an MCP server with at least two documented, tested tools.
6. Evaluate relevance, correctness, citation quality and latency, and report failures honestly.

**Changes from the proposal.**

| Proposal | Delivered | Why |
|---|---|---|
| 15 synthetic documents for a fictional IT training academy | 11 public AWS documents on Cloud Practitioner topics | Real topic and sources; no invented facts to keep consistent; third-party exam-dump PDF excluded as copyrighted |
| Sentence Transformers embeddings | OpenAI `text-embedding-3-small` | No local model install; an API key is already needed for generation |
| Tables `courses`, `document_courses` | `topics`, `document_topics` (exam domains); added `retrieval_results.cited` | Fits the new corpus; `cited` enables citation-quality evaluation |
| 400-600 token chunks | Up to 450 tokens, never crossing a page | One page per citation |
| Two MCP tools | Three (`list_documents` added) | Clients need document ids |
| Keyword vs vector comparison | Keyword, vector and hybrid retrieval | Hybrid added after the first evaluation |
| Administrator load/reindex view | Admin page (off by default) with download, load and index steps, plus command-line tools | Matches the proposal's administrator user |
| Optional FastAPI | Not used | Streamlit and MCP call the shared services directly |
| Answers supported by indexed documents | Four-gate verification and a clarifying question for subject-less questions | Added after the first evaluation showed unsupported answers |

---

## 3. Document collection

**Topic:** AWS Cloud Practitioner knowledge (exam domains CLF-C02). 11 public AWS documents, 1,387 pages, split into 1,579 chunks. Downloaded 2026-11-05.

| # | Document | Category | Pages |
|---|---|---|---|
| 1 | AWS Certified Cloud Practitioner Exam Guide | exam_guide | 22 |
| 2 | Overview of Amazon Web Services | overview | 162 |
| 3 | How AWS Pricing Works | pricing | 28 |
| 4 | Introduction to AWS Security | security | 17 |
| 5 | Overview of the AWS Cloud Adoption Framework | adoption | 42 |
| 6 | Well-Architected: Operational Excellence Pillar | well_architected | 226 |
| 7 | Well-Architected: Security Pillar | well_architected | 240 |
| 8 | Well-Architected: Reliability Pillar | well_architected | 274 |
| 9 | Well-Architected: Performance Efficiency Pillar | well_architected | 124 |
| 10 | Well-Architected: Cost Optimization Pillar | well_architected | 155 |
| 11 | Well-Architected: Sustainability Pillar | well_architected | 97 |

**Topics** (seed for the `topics` table): the four CLF-C02 exam domains: D1 Cloud Concepts, D2 Security and Compliance, D3 Cloud Technology and Services, D4 Billing, Pricing, and Support.

**Why this collection.** It is public, authoritative, long enough to need real retrieval, and covers topics where paraphrase and multi-document questions are natural (for example, the shared responsibility model appears in several documents).

**Licensing and integrity.** The documents are copyrighted by Amazon Web Services and freely published. They are used unmodified for non-commercial academic coursework and cited by title and URL. The PDFs are not committed (git-ignored); only extracted text chunks are stored locally. `corpus/download.sh` re-downloads each file and verifies its SHA-256 hash against `corpus/MANIFEST.md`, which also lists every source URL. A third-party "practice exam" PDF supplied early in the project was **deliberately excluded**: it is copyrighted exam content that AWS prohibits.

---

## 4. System architecture

![System architecture](diagrams/page-architecture.svg)

**How it fits together.**

- **Ingestion** (run once): PDFs are extracted and cleaned, cut into chunks, loaded into PostgreSQL (one transaction per document) and embedded into ChromaDB.
- **Shared retrieval services** (`retrieval/`): keyword search, vector search, hybrid search and document lookup. The UI, the MCP server, the RAG pipeline and the evaluation harness all call the same code, so the MCP server is only a thin adapter.
- **Clients:** the Streamlit UI, the MCP server (stdio) and the evaluation runner.
- **Storage split:** vectors live only in ChromaDB; all other metadata lives only in PostgreSQL. `document_chunks.vector_id` is the link, so any citation resolves to a stored chunk, document, page and section.
- **Deployment:** `postgres`, `app` (Streamlit) and an on-demand `mcp` service run under Docker Compose and share one image; ChromaDB lives in a named volume. PostgreSQL and the UI listen on `127.0.0.1` only.

**Request flow.**

![Request flows](diagrams/page-request-flows.svg)

Print-ready versions of every diagram are in `docs/diagrams/trainwise-diagrams.pdf` (one SVG per page). The Mermaid versions in `docs/architecture.md` show the same flows in editable form.

---

## 5. Relational metadata schema

![Physical ER diagram](diagrams/page-erd-physical.svg)

Schema file: `database/sql/01_schema.sql`; indexes: `02_indexes.sql`; ER diagram: `database/docs/er-diagram.md`.

| Table | Purpose and key constraints |
|---|---|
| `documents` | One row per PDF: title, category (CHECK), unique `file_path`, `version`, SHA-256 `content_hash`, `ingested_at` |
| `document_chunks` | Chunk text with `page_number` (CHECK > 0) and `section_label`; `UNIQUE(document_id, chunk_index)` blocks duplicate chunks on reindex; unique `vector_id` links to ChromaDB; generated `text_tsv` column for full-text search; `ON DELETE CASCADE` from documents |
| `topics` | The four CLF-C02 exam domains |
| `document_topics` | Many-to-many link between documents and topics; composite primary key |
| `questions` | Logged question, answer text, `asked_at`, `response_ms` |
| `retrieval_results` | Chunks retrieved per question: method (CHECK keyword, vector or hybrid), rank (CHECK > 0), score, `cited` flag; composite primary key |
| `evaluation_results` | Relevance, correctness and citation grades per question and method; `UNIQUE(question_id, method)` |

**Normalization.** Every table is in third normal form: non-key attributes depend only on the key, and topics are stored once and linked through a junction table. Two deliberate denormalizations: the generated `text_tsv` column (derived, for search speed) and the measured `response_ms`.

**Indexes** beyond primary and unique keys: foreign-key indexes on `document_chunks(document_id)`, `retrieval_results(chunk_id)` and `document_topics(topic_id)`, and a GIN index on `text_tsv` for full-text search.

**Re-indexing.** `documents.content_hash` lets the loader skip unchanged documents, so re-running ingestion never creates duplicates.

---

## 6. Document-processing pipeline

```
PDF ─► extract & clean ─► chunk ─► load (PostgreSQL) ─► index (ChromaDB)
```

| Step | Module | What it does |
|---|---|---|
| Extract and clean | `ingestion/extract.py` | Reads text per page with PyMuPDF; removes running headers and the footer page number; keeps the footer title as the chunk's `section_label` (89-96% of chunks in the long papers have one); Unicode NFKC fixes ligatures such as "ﬁ" that would break keyword search |
| Chunk | `ingestion/chunk.py` | Sentence-aware chunks of up to 450 tokens with up to 75 tokens of overlap; text with no sentence boundary is hard-split; chunks never cross a page, so each citation names exactly one page. Average chunk is about 288 tokens |
| Load | `ingestion/load.py` | One transaction per document. Unchanged hash: skipped. Changed hash: the document and its chunks are replaced atomically and stale vector ids are reported. A per-document advisory lock serializes concurrent loads. A failure rolls back only that document |
| Index | `ingestion/index.py` | Embeds only new or changed chunks and deletes vectors whose chunks no longer exist, so re-running never duplicates vectors |

Commands: `python -m ingestion.stats` (dry run), `python -m ingestion.load`, `python -m ingestion.index`. Page numbers are physical PDF pages, not printed page labels.

---

## 7. Vector-search implementation

Three retrieval methods, all in `retrieval/search.py`, all returning the same `Hit` object (rank, score, document, page, section, text) and validating `1 <= top_k <= 20`:

| Method | How it works |
|---|---|
| **Keyword** (baseline) | PostgreSQL full-text search over the generated `tsvector`. Query words are OR-ed (stop words dropped) and ranked with `ts_rank_cd`. Input is reduced to alphanumerics, so tsquery syntax cannot be injected |
| **Vector** | The question is embedded with `text-embedding-3-small`; ChromaDB returns the nearest chunk ids by cosine similarity; chunk text and provenance are joined from PostgreSQL. Vectors whose chunk was deleted from PostgreSQL are skipped |
| **Hybrid** | The top 20 keyword and top 20 vector results are fused by reciprocal rank fusion (RRF), so exact terms and meaning both contribute |

**ChromaDB layout.** One collection per embedding model (`chunks_<model>`), cosine space, persisted locally in the git-ignored `chroma_data/` directory.

**Efficiency.** When one question needs several searches (answer options, rewritten queries), all query texts are embedded in one batched API call, and repeated queries are cached.

**Keyword vs vector, in plain terms.** Keyword search matches words, so it is fast (median about 26 ms) but misses reworded questions. Vector search matches meaning, so it handles paraphrase better but is slower (about 205 ms, including an OpenAI call).

---

## 8. MCP server

Built with the official Python MCP SDK (2.x), stdio transport: `python -m mcp_server`. It is registered for Claude Code through `.mcp.json`. Full documentation: `mcp_server/README.md`.

| Tool | Inputs | Output |
|---|---|---|
| `search_documents` | `query` (required, non-empty), `top_k` (1-20, default 5), `method` (`vector` default, `keyword`, `hybrid`) | Ranked passages with document, page, section, chunk id, vector id and score, plus `count` and `elapsed_ms` |
| `get_document` | `document_id` (required), `page` or `section` (optional), `offset` | Document metadata and passages in reading order (max 20 per call, with a `truncated` flag) |
| `list_documents` | none | All documents with ids, categories, topics and sizes (the third tool, beyond the required two) |

**Error handling.** Failures return `is_error=true` with a readable message and no stack trace or credentials: empty query, `top_k` out of range, unknown document id, a page or section that matches nothing, wrong argument types, database outage, and embedding-API failure (which suggests using the keyword method).

**Security.** Returned passage text is untrusted document content. The server's instructions tell clients to treat it as data, and no tool follows text found inside documents.

**Tests and samples.** `tests/test_mcp_server.py` drives every tool through a real MCP client session (valid and invalid inputs, pagination, outage handling) and launches the real server as a subprocess over stdio. Real request and response pairs against the full corpus are in `docs/mcp-sample-requests.md`.

---

## 9. AI question-answering interface

### 9.1 Answer pipeline (`rag/answer.py`)

Clarify, then retrieve, then generate, then verify.

0. **Clarify.** A question whose only subject is a pronoun, with almost no other content words (for example "How much does it cost?"), is not searched or answered. The user is asked "Which AWS service or topic do you mean?". This is a deterministic rule (`rag/clarify.py`), because models tend to silently restate such a question as a narrower one they can answer.
1. **Retrieve** the top 5 passages. Questions of 30 or more words (exam-style scenarios) are also rewritten into three search queries and the lists are fused by reciprocal rank. **Multiple-choice questions** (one stem plus options A to D) are detected: the stem and each option are searched separately, and the model must pick one offered letter and explain it with citations. If nothing is retrieved, the fixed insufficient-evidence reply is returned and the model is never called.
2. **Generate.** `gpt-4.1-mini` at temperature 0 returns strict JSON: `sufficient_evidence`, `answer`, `used_sources` and `evidence` (word-for-word quotes). Passages are placed in the user message as `<passage id="S1">...</passage>`, escaped so they cannot open or close the prompt's own tags, and never appear in the system prompt.
3. **Check citations.** Every `[S#]` label must be one of the labels actually supplied. Invented labels are removed and reported.
4. **Check quotes in code.** A quote is accepted only if its words occur in the cited passage in the same order (ellipsis gaps allowed, punctuation and PDF glyph noise ignored), it is 15 to 1,000 characters, and it is not a "Related documents" link-list entry. The model cannot invent "exact text". An answer with no verified quote is withheld.
5. **Verify support.** A second, independent model call receives only the question, the proposed answer and the cited passages, and must judge `supported`, `partially_supported` or `unsupported`, writing its reasoning first. A malformed verifier reply counts as unsupported, and a verifier failure raises an error: an answer is never shown unverified (unless the user switches verification off).
6. **Log.** The question, answer, retrieved chunks and which were cited are saved in one database transaction.

Every withheld answer records a reason: `no_passages`, `model_insufficient`, `no_valid_citation`, `no_verified_quote`, `verification_failed`, `invalid_choice` (a multiple-choice letter that was not offered) or `needs_clarification`.

The prompt requires that a passage explicitly state the answer, that absence of a statement is never evidence (never answer "no" from silence), that figures from worked examples are not general facts, and that retrieved text is untrusted data.

### 9.2 Streamlit interface (`app/`)

Run with `python -m streamlit run app/streamlit_app.py` and open http://localhost:8501. The page shows:

- the answer, as plain text;
- an "Exact text from the documents" block (each quote with document, page and section);
- a verification notice;
- expandable cited passages and the other retrieved passages;
- the rewritten queries when used, latency and model name;
- the reason when an answer is withheld;
- visible errors for empty input, model outage, database outage and backend failure.

Sidebar options choose the retrieval method (vector, keyword or hybrid), turn verification and long-question rewriting on or off, disable logging, and offer example questions. An optional admin page (`app/pages/1_Admin.py`, disabled unless `ADMIN_ENABLED=true`, because the app has no login) shows corpus status and walks through the setup in order: (1) download the PDFs (per-file status against the SHA-256 hashes in `corpus/MANIFEST.md`, download-missing and re-download-all buttons, only allow-listed AWS hosts, size cap, `%PDF` header check, atomic writes; an optional form adds the team's own PDF after validating it and never overwrites an existing file), (2) load documents into PostgreSQL, (3) rebuild the vector index. The page matches the proposal's administrator user; the same steps remain available as command-line tools. The theme is AWS orange on dark blue (`.streamlit/config.toml`).

A command-line alternative: `python -m rag.ask "your question" [--method keyword]`.

### 9.3 Demo questions

The five required demo cases, with the expected behaviour from the evaluation runs (`docs/demo-script.md`, `docs/demo-capture.md`):

| Type | Question | Expected behaviour |
|---|---|---|
| Direct | Who is responsible for patching the guest operating system on an Amazon EC2 instance? | The customer; cites the Security pillar |
| Multi-document | How does the shared responsibility model apply to sustainability and to security? | One answer with evidence from two documents |
| Paraphrase | How can I avoid having too little or too much infrastructure when my demand is hard to predict? | Scale resources automatically to match demand, despite different wording |
| Ambiguous | Tell me about security. / How much does it cost? | A cited overview for the first; a clarifying question for the second |
| Unanswerable | Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam? | Fixed refusal message |

---

## 10. Evaluation questions and results

### 10.1 Design

- **Fixed question set:** 15 questions in `evaluation/questions.json`, annotated with expected answer elements and supporting document pages **before** either system was run (committed in `64f56b4`). Types: 5 direct, 3 multi-document, 2 paraphrase, 2 ambiguous, 3 unanswerable. Ambiguous questions need human review, so 13 are auto-graded.
- **Held-out set:** 10 additional questions (`evaluation/heldout_questions.json`), not used for tuning.
- **Methods:** keyword, vector and hybrid; same corpus, same top-5, same answer model (`gpt-4.1-mini`, temperature 0) and the same grounding rules.
- **Metrics:** Precision@5, Recall@5 (capped), Hit@5 and MRR for retrieval (page-level relevance); answer correctness; citation grade (0 to 2); false refusals; unanswerable questions refused; retrieval and end-to-end latency in milliseconds.
- **Storage:** results are written to the `questions`, `retrieval_results` and `evaluation_results` tables and to `results.json`, `results.csv` and `summary.md`.

### 10.2 The 15 evaluation questions

| ID | Type | Question |
|---|---|---|
| Q01 | direct | What are the four content domains of the AWS Certified Cloud Practitioner exam and how much does each count toward the score? |
| Q02 | direct | What are the six perspectives of the AWS Cloud Adoption Framework? |
| Q03 | direct | Who is responsible for patching the guest operating system on an Amazon EC2 instance? |
| Q04 | direct | What pricing principles does AWS say it follows? |
| Q05 | direct | What are the six pillars of the AWS Well-Architected Framework? |
| Q06 | multi-document | Which AWS tools can I use to monitor and control my cloud spending? |
| Q07 | multi-document | How does the shared responsibility model apply to sustainability and to security? |
| Q08 | multi-document | Which exam domain covers billing and pricing, and what are the three fundamental drivers of cost with AWS? |
| Q09 | paraphrase | How can I avoid having too little or too much infrastructure when my demand is hard to predict? |
| Q10 | paraphrase | How can I lower my compute costs by promising to use a certain amount over a long period? |
| Q11 | ambiguous | Tell me about security. |
| Q12 | ambiguous | How much does it cost? |
| Q13 | unanswerable | Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam? |
| Q14 | unanswerable | What is the current hourly On-Demand price of an m5.large EC2 instance in us-east-1? |
| Q15 | unanswerable | What is the registration fee for the Cloud Practitioner exam? |

### 10.3 Results, run 2 (first complete evaluation: keyword vs vector)

| Retrieval (10 labeled questions) | Precision@5 | Hit@5 | MRR | Recall@5 (capped) |
|---|---|---|---|---|
| keyword | 0.06 | 0.30 | 0.30 | 0.15 |
| vector | 0.22 | 0.60 | 0.47 | 0.43 |

| Answers (13 auto-graded) | correct / partial / incorrect | false refusals | unanswerable refused | citation grade (0-2) | median retrieval | median end-to-end |
|---|---|---|---|---|---|---|
| keyword | 6 / 4 / 3 | 3 of 10 | 3 of 3 | 0.57 | 26 ms | 861 ms |
| vector | 8 / 3 / 2 | 1 of 10 | 2 of 3 | 0.90 | 205 ms | 1,499 ms |

Vector search answered all three multi-document questions correctly (keyword: none). Retrieving more passages raised vector Hit@k (0.60 at k=3 and 5, 0.80 at k=10) while lowering precision.

### 10.4 Results, current system (verification added; three repeated runs)

| Development set, 13 auto-graded | correct | false refusals (of 10) | unanswerable refused (of 3) | median end to end |
|---|---|---|---|---|
| keyword | 5.3 (5-6) | 4.7 | 3.0 | 1.5 s |
| vector | 7.7 (7-8) | 2.7 | 2.7 | 3.0 s |
| hybrid | **8.0** (8-8) | **1.0** | 2.7 | 3.6 s |

**Held-out set** (9 auto-graded): vector and hybrid each scored 8.0 correct, 1.0 partial and 0 incorrect; keyword scored 7.7 correct. All methods refused both unanswerable questions in every run. The held-out questions are simpler single-fact questions, so they show the system generalizes but do not separate the methods.

**Chunk-size experiment** (retrieval only; 250, 450 and 800 tokens, and chunks that span pages): no configuration was clearly better than the current 450-token page-bound chunks.

### 10.5 What the numbers mean

- Vector retrieval finds and synthesizes evidence better, mainly on multi-source and reworded questions, and its citations land on relevant pages far more often.
- Keyword search is about eight times faster at retrieval. On unanswerable questions it looked safer, but mostly because poor retrieval gives the model nothing to answer from, which also explains its false refusals.
- Verification trades time for trust: it made unanswerable questions refuse reliably but roughly doubled latency and cost per answered question.
- With 10 to 13 questions, a difference of one question is not meaningful. Read the results as indicative, not statistically significant.

### 10.6 Failure analysis

1. **Q02 (six Cloud Adoption Framework perspectives), all methods.** Search found the right document but not page 10, the only page listing the six names. The model refused rather than guess: a retrieval failure turned safe by the verification layer.
2. **Q13 (job guarantee).** Before verification, vector answered "the passages do not state a guarantee", an inference from silence. The verification layer fixed this in run 3, but model output is not fully deterministic, so vector and hybrid refused 2.7 of 3 unanswerable questions on average.
3. **Q12 ("How much does it cost?").** Before the clarification rule, vector presented a sample architecture's dollar figures as the answer. The deterministic clarification gate now asks which service the user means.
4. **Grader limits.** The automatic grader can be too lenient (Q08 keyword named the wrong exam domain but matched other key words) or too strict (Q03 and Q09 were marked partial because exact annotated words were missing). Human review is required (`docs/grading-guide.md`).
5. **Our own annotation error.** Run 1 revealed that Q15 had been annotated as unanswerable when the exam guide actually states the number of questions. It was replaced with a verified-unanswerable question (the registration fee), a grader inflection bug was fixed, both corrections are logged in `evaluation/questions.json` under `corrections`, and run 1 is kept unchanged in `evaluation/results/run1-initial/`.

### 10.7 Testing

255 automated pytest tests (`python -m pytest -q`) cover ingestion, retrieval, the RAG pipeline, the MCP server and the Streamlit UI (driven headlessly with `streamlit.testing.AppTest`). They use a fake embedder and a fake language model, so they cost nothing and need only PostgreSQL. Continuous integration (`.github/workflows/ci.yml`) runs lint and the tests on every push.

---

## 11. Limitations and ethical considerations

### 11.1 Limitations

- **Small evaluation.** 15 development questions plus 10 held-out; automatic first-pass grading; page-level relevance labels. One-question differences are not significant, and the team has yet to confirm the manual verdicts.
- **Non-determinism.** Language-model output varies by 1 to 3 questions between runs even at temperature 0, so results are reported as means over three runs.
- **Vague questions** are handled by a simple rule (a pronoun as the only subject), not by understanding. A vague question that names a topic ("Tell me about security") is still answered with a cited overview.
- **Verification cost.** The extra model call roughly doubles latency and adds cost. The quote check proves the words exist in the cited page, not that they answer the question; that judgment rests on the verifier model.
- **Retrieval remains the main limit.** The right page may not be in the top results when many similar pages exist (the six-perspectives question), and there is no reranking.
- **Chunking.** Chunks stay within a page, which helps citations but splits some answers that span pages.
- **Text only.** Tables and figures in the PDFs are flattened or lost.
- **Single models.** One answer model and one embedding model; no authentication on the UI.

### 11.2 Ethical considerations

- **Not official guidance.** Answers are generated from public documents and can be incomplete or wrong. The UI tells users to verify against the cited passages and the official AWS documentation. This is an academic prototype.
- **Hallucination control.** Answers must come from retrieved passages; citations are checked against the passages actually supplied; quoted text is checked word-for-word in code; an independent model checks support; and the system refuses when evidence is missing. It is explicitly forbidden to answer "no" from the absence of evidence.
- **Copyright and licensing.** Only freely published AWS documents are used, unmodified, for non-commercial coursework, with titles and URLs cited. A copyrighted third-party exam-dump PDF was excluded on purpose.
- **Prompt injection.** Passages are delimited, escaped, kept out of the system prompt and declared untrusted; the model has no tools. Model output is also untrusted: only strict `S<digits>` labels are accepted, and the UI renders answers as plain text, never markdown or HTML, because a regex blacklist of links and images can be bypassed. Two automated security reviews found issues that were fixed with tests.
- **Secrets.** API keys and passwords come from `.env` (git-ignored), never from code, images, logs or error messages. Tests plant fake secrets in failures and assert they are not echoed.
- **Privacy.** Only question text and answer are logged; no user identifiers. Logging can be disabled in the UI.
- **Cost and access.** Each question spends OpenAI credits, and the UI has no authentication, so it must not be exposed to a network without an authenticating reverse proxy. The admin page is off by default for the same reason.
- **Honest reporting.** Questions were annotated before any run; our own annotation error and a grader bug were documented and fixed in the open; failures are reported alongside successes; two questions used during development are marked as not blind.
- **Environmental cost.** Embeddings and answers use remote model calls; the corpus is small and indexing costs about a cent, but heavy use scales with every question.

---

## 12. Final technical report, presentation and slides

- **Technical report:** this document is the consolidated report. The more detailed `docs/technical-report.md` covers the same material in more depth, including a deviations table and the full list of references.
- **Beginner guide:** `docs/beginner-guide.md` (and PDF) explains the project in plain language, with a glossary and likely questions.
- **Slides:** `docs/TrainWise_AI_Final_Presentation.pptx`; source and speaker notes in `docs/slides-deck/`; plan in `docs/slides-outline.md`.
- **Presentation:** a 10-minute live demo with all four members speaking, scripted in `docs/demo-script.md` (five required questions, an MCP demonstration, talking points and failure fallbacks) with a pre-presentation list in `docs/rehearsal-checklist.md`. A recorded transcript of the demo questions is in `docs/demo-capture.md`.

Suggested split: Amin, problem, corpus and architecture; Mostafizur, data model, ingestion and retrieval; Naveena, MCP server and RAG with citations; Samarah, evaluation, limitations and future work.

**Future work.** Reranking, better handling of vague questions that still name a topic, merging chunks across page boundaries, table extraction, a larger human-graded question set, and authentication for the UI.

---

## 13. Reproducibility

```
cp .env.example .env                      # set POSTGRES_PASSWORD and OPENAI_API_KEY
corpus/download.sh                        # fetch and hash-verify the 11 PDFs
docker compose up -d postgres             # schema loads on first start
docker compose run --rm app python -m ingestion.load     # documents, topics, chunks
docker compose run --rm app python -m ingestion.index    # embeddings into ChromaDB
docker compose up -d app                  # UI at http://localhost:8501
docker compose run --rm -T mcp            # MCP stdio server on demand
```

Local development:

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q             # 255 tests
.venv/bin/python -m evaluation.run        # re-run the evaluation (a few cents of OpenAI)
```

Shortcuts: `make help` lists them (`make test`, `make lint`, `make up`, `make ingest`, `make eval`, `make heldout`).

---

## 14. References

- CS 547 Advanced Database Systems, "Final Project Options," Project 2 requirements and rubric (instructor, 2026).
- The 11 AWS documents, listed with URLs and SHA-256 hashes in `corpus/MANIFEST.md`.
- PostgreSQL: postgresql.org/docs
- ChromaDB: docs.trychroma.com
- Model Context Protocol: modelcontextprotocol.io
- OpenAI API: platform.openai.com/docs
- Streamlit: docs.streamlit.io
- Exact library versions: `requirements.txt` and `docs/requirements-lock.txt`; record access dates in the final submitted PDF.
