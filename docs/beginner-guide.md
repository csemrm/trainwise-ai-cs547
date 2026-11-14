# TrainWise AI: Beginner's Guide

A plain-language explanation of the project, written so you can explain it to your professor without needing deep AI background. For full detail see the [technical report](technical-report.md), [architecture](architecture.md) and [evaluation](evaluation.md).

## 1. The project in one minute

**TrainWise AI is a question-answering assistant for AWS Cloud Practitioner study material.**

You type a question like "Who patches the guest operating system on an EC2 instance?". The system:

1. Searches 11 public AWS documents for the most relevant passages.
2. Gives those passages to an AI model (OpenAI) and asks it to answer **only from them**.
3. Shows the answer with **citations**: document name, page number, and the exact quoted words.
4. Runs **checks** to make sure the answer is really supported.
5. If the documents don't contain the answer, it says so instead of guessing.

The idea behind this is called **RAG** (Retrieval-Augmented Generation). The AI does not answer from memory. It first *retrieves* evidence, then *generates* an answer from that evidence.

**Why this matters:** ordinary chatbots sometimes make things up ("hallucinate"). TrainWise is built so that every claim can be traced back to a real page.

## 2. The problem we solve

| Problem with a plain chatbot | How TrainWise handles it |
|---|---|
| It invents facts | Answers only from retrieved passages |
| You can't verify it | Every answer shows document, page and exact quote |
| It answers even when it doesn't know | Refuses with a fixed "not enough information" reply |
| Fake sources | Every citation label is checked against the passages actually retrieved |

## 3. Key words explained (glossary)

| Term | Simple meaning |
|---|---|
| **LLM** | Large Language Model, the AI that writes text (here OpenAI `gpt-4.1-mini`) |
| **RAG** | Retrieve relevant text first, then let the LLM answer using it |
| **Corpus** | The collection of documents we search (11 AWS PDFs) |
| **Chunk** | A small piece of a document (about 450 tokens, roughly a few paragraphs). We search chunks, not whole PDFs |
| **Token** | A piece of a word; AI models count text in tokens |
| **Embedding** | A list of numbers that represents the *meaning* of a text. Similar meanings give similar numbers |
| **Vector database** | A database that finds the embeddings closest to your question (we use ChromaDB) |
| **Keyword search** | Classic word matching (we use PostgreSQL full-text search) |
| **Hybrid search** | Combine keyword and vector results |
| **Top-k** | How many results to return (we use 5) |
| **Citation** | A pointer to the source, like `[S3] Security Pillar, p.7` |
| **Hallucination** | AI stating something not supported by any source |
| **MCP** | Model Context Protocol, a standard way for AI tools (like Claude) to call our search as a tool |
| **Idempotent** | Running it twice gives the same result, with no duplicates |

## 4. The data: what documents do we use?

11 public AWS documents about the Cloud Practitioner (CLF-C02) exam:

- Exam guide, AWS overview, pricing, security introduction, Cloud Adoption Framework
- Six Well-Architected pillars: Operational Excellence, Security, Reliability, Performance Efficiency, Cost Optimization, Sustainability

They are split into **1,579 chunks**. Sources, hashes and licensing are in `corpus/MANIFEST.md`. We did **not** use a third-party exam-dump PDF because it is copyrighted.

> Note: the original proposal planned synthetic (made-up) documents. We switched to real public AWS documents; this is listed in the technical report, section 13.

## 5. How it works (big picture)

```
 PDFs ──► extract & clean ──► chunk ──► PostgreSQL (text + metadata)
                                   └──► embeddings ──► ChromaDB (vectors)

 Question ──► search (keyword and/or vector) ──► top 5 passages
          ──► LLM writes answer + quotes ──► 3 safety checks ──► answer with citations
```

### Two phases

**Phase A: Ingestion (done once, before questions)**

1. **Extract**: read each PDF page with PyMuPDF; remove repeated headers and page numbers; fix odd characters.
2. **Chunk**: cut pages into ~450-token pieces with 75 tokens of overlap. A chunk never crosses a page, so each citation points to exactly one page.
3. **Load**: store documents, chunks and topics in **PostgreSQL**. If a document's SHA-256 hash is unchanged it is skipped, so re-running never creates duplicates.
4. **Index**: turn each chunk into an embedding (OpenAI `text-embedding-3-small`) and store it in **ChromaDB**.

**Phase B: Answering a question (every time)**

1. The user asks a question in the Streamlit web page (or command line, or MCP).
2. **Retrieve**: find the top 5 passages by keyword, vector, or hybrid search.
3. **Generate**: send the passages and question to the LLM. It must return strict JSON: `sufficient_evidence`, `answer`, `used_sources`, and word-for-word `evidence` quotes.
4. **Verify** (three gates, any failure becomes the "not enough evidence" reply):
   - **Citation check**: every `[S#]` label must be one of the passages we actually supplied.
   - **Quote check**: every quoted sentence must really appear, in order, on the cited page.
   - **Support check**: a second LLM call judges whether the passages truly support the answer (`supported`, `partially_supported` or `unsupported`).
5. **Log**: the question, answer and retrieved chunks are saved to PostgreSQL.

## 6. Why two databases?

| Database | Stores | Why |
|---|---|---|
| **PostgreSQL** | Documents, chunks (text, page, section), topics, questions, results, logs | Reliable structured data; supports SQL and full-text search; this is a database course |
| **ChromaDB** | Embedding vectors | Built for "find the most similar meaning" |

They are linked by one column: `document_chunks.vector_id`. Vectors live **only** in Chroma, metadata **only** in PostgreSQL. A citation always resolves back to a stored row.

Tables: `documents`, `document_chunks`, `topics`, `document_topics`, `questions`, `retrieval_results`, `evaluation_results`.

## 7. Keyword vs vector search (the core comparison)

| | Keyword | Vector |
|---|---|---|
| How | Matches words (PostgreSQL full-text) | Matches meaning (embeddings) |
| Good at | Exact terms, speed (about 26 ms) | Reworded questions, multi-document questions |
| Weak at | Different wording than the document | Slower (about 205 ms, includes an OpenAI call) |

**Example:** the question "How can I avoid having too little or too much infrastructure?" shares few words with the source sentence "stop guessing capacity". Keyword search struggles; vector search understands the meaning.

## 8. The MCP server

MCP lets AI clients (like Claude Code) use our search as a tool. Three tools:

- `search_documents(query, top_k?)`: find passages
- `get_document(document_id, section/page?)`: read a document or page
- `list_documents()`: list the 11 documents

It is a thin layer over the same retrieval code the web app uses, so there is one source of truth. Bad input (empty query, unknown document id, `top_k` out of range) returns a clear error.

## 9. The user interface

A **Streamlit** web page (http://localhost:8501) showing the answer, citations, expandable source passages, and latency. Model output is shown as plain text (never rendered as HTML or markdown) so a malicious document cannot inject links or scripts.

## 10. Safety and quality rules we followed

- **Answer only from passages.** The prompt forbids answering "no" just because evidence is missing.
- **Retrieved text is untrusted.** Passages are fenced in tags and the model is told never to follow instructions inside them (defends against prompt injection).
- **Vague questions** like "How much does it cost?" get a clarifying question without calling the model.
- **Secrets** (API keys, passwords) live in `.env`, which is git-ignored.
- **Errors are visible**: DB down, API failure and missing files show real error messages, never a silent wrong answer.

## 11. How we evaluated it

- **15 fixed questions** written and annotated *before* running any system: 5 direct, 3 multi-document, 2 paraphrase, 2 ambiguous, 3 unanswerable.
- Compared **keyword vs vector** (and later hybrid), same corpus, same top-5, same model.
- Measured: **Precision@5, Recall@5, Hit@5, MRR** (retrieval quality), answer correctness, citation quality, and **latency** (ms).

Headline results (run 2, from `docs/evaluation.md`):

| | Keyword | Vector |
|---|---|---|
| Hit@5 (right page found) | 0.30 | 0.60 |
| Correct answers (of 13) | 6 | 8 |
| Citation grade (0 to 2) | 0.57 | 0.90 |
| Median end-to-end time | 861 ms | 1,499 ms |

After adding the verification layer (run 3), vector reached 10 correct of 13, citation grade 1.00, and all 3 unanswerable questions were refused. Verification roughly doubles latency, which is the trade-off for trustworthiness.

**Honest limitations** (professors appreciate these):

- Small test set: with 13 questions, a difference of one question is not meaningful.
- AI output varies slightly between runs even at temperature 0.
- Automatic grading is only a first pass; humans must review borderline answers.
- Some retrieval failures remain, e.g. the "six CAF perspectives" question. The system refuses safely rather than guessing.

## 12. Technology stack

| Layer | Tool |
|---|---|
| Language | Python 3.12 |
| Relational DB | PostgreSQL 16 |
| Vector DB | ChromaDB |
| Embeddings | OpenAI `text-embedding-3-small` |
| Answer model | OpenAI `gpt-4.1-mini` |
| UI | Streamlit |
| Tool protocol | MCP (Python SDK 2.x) |
| Packaging | Docker Compose |
| Tests | pytest (255 tests) |

## 13. How to run it

```
cp .env.example .env                  # set POSTGRES_PASSWORD and OPENAI_API_KEY
docker compose up -d postgres         # start database
.venv/bin/python -m ingestion.load    # documents -> PostgreSQL
.venv/bin/python -m ingestion.index   # embeddings -> ChromaDB
.venv/bin/python -m streamlit run app/streamlit_app.py    # open http://localhost:8501
```

Terminal alternative: `.venv/bin/python -m rag.ask "your question"`

Run tests: `.venv/bin/python -m pytest -q`

## 14. Suggested 5-minute explanation for your professor

1. **Problem** (30s): chatbots make things up; students need answers they can verify.
2. **Solution** (30s): RAG over 11 AWS documents with citations and refusals.
3. **Pipeline** (1 min): ingest (extract, chunk, store, embed), then retrieve, generate, verify.
4. **Database design** (1 min): PostgreSQL for metadata and keyword search, ChromaDB for vectors, linked by `vector_id`.
5. **Demo** (1 min): one answerable question, one unanswerable question showing the refusal.
6. **Results and limits** (1 min): vector beats keyword on quality, keyword wins on speed; verification improves trust but costs time.

The five demo questions (direct, multi-document, paraphrase, ambiguous, unanswerable) are in [demo-script.md](demo-script.md).

## 15. Questions your professor may ask

**Why not just ask ChatGPT?**
It can hallucinate and can't prove its claims. We force every answer to come from retrieved text with verifiable quotes.

**Why chunk the documents?**
Whole PDFs are too long to send to a model and too coarse to cite. Small chunks give precise, page-level citations.

**Why use both keyword and vector search?**
They fail differently. Keyword needs matching words; vector understands meaning but is slower. Comparing them is a project requirement and gives us an evaluation baseline.

**What stops fake citations?**
Code checks every `[S#]` label against the passages we actually retrieved, and checks that each quote appears on the cited page.

**What does the system do when it doesn't know?**
It returns a fixed "not enough information" reply. It never calls the model when search returns nothing.

**How do you avoid duplicate data when re-running ingestion?**
Each document has a SHA-256 content hash. Unchanged documents are skipped; changed ones are replaced inside one transaction, and stale vectors are deleted from Chroma.

**What would you improve next?**
Reranking, better handling of vague questions, merging chunks across page boundaries, and a larger test set.

**Is the AI always right?**
No. It is an academic prototype. The point is that it shows its evidence so a human can check.
