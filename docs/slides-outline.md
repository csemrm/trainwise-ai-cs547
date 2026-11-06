# Slide outline

**The deck is built.** Slide source (one HTML file per slide, with speaker notes and suggested presenters) is in `docs/slides-deck/project/`; it was published as a private Artifact (https://claude.ai/artifact/1yQYLVZEDWJSgxWTfNm6je), from which it can be presented and downloaded as .pptx or PDF. This outline remains the plan it was built from.

Maps the course's required slide contents to concrete slides, with the source file for each figure or number. Aim for 12-14 slides; keep text short and cite sources on the slide (AWS documents by title; tools by name).

| # | Required content | Slide | Content and source |
|---|---|---|---|
| 1 | Title and team | **TrainWise AI** | Title, one-line description, CS 547 Project 2, Group 2: Md Al Amin (162995), Md Mostafizur Rahman (164069), Naveena Thalari (164023), Samrah Hiba (164189), date |
| 2 | Problem and objectives | **Why this exists** | Answers are buried in long PDFs; keyword search misses paraphrases; chatbots invent facts. Objectives: grounded, cited, refuses when unsure, MCP-accessible (technical report sections 1-2) |
| 3 | Data / documents | **The corpus** | 11 public AWS documents, 1,387 pages, 1,579 chunks; sources in `corpus/MANIFEST.md`; note the exam-dump exclusion as an integrity decision |
| 4 | System architecture | **Architecture** | Mermaid system diagram from `docs/architecture.md` (export PNG); one sentence on shared retrieval services |
| 5 | Database / data-model design | **Data model** | ER diagram from `database/docs/er-diagram.md`; call out vector_id link, 3NF, UNIQUE/CHECK constraints, GIN full-text index |
| 6 | Key features and implementation | **Document pipeline** | extract, clean, chunk (page-bound), transactional load, idempotent index; show one chunk with page and section |
| 7 | Key features and implementation | **Retrieval: keyword vs vector** | Postgres full-text vs Chroma cosine on OpenAI embeddings; same corpus, same top-k |
| 8 | Key features and implementation | **Grounded answers and citations** | Sequence diagram (question path); strict JSON, label validation, **verbatim quotes checked in code**, **second-call support check**, refusal rule, plain-text rendering; show the "Exact text from the documents" block |
| 9 | Key features and implementation | **MCP server** | Three tools table (`mcp_server/README.md`), a sample request/response from `docs/mcp-sample-requests.md`, error handling |
| 10 | Demonstration results | **Live demo** | Five required questions and the correct/partial/incorrect verdict for each (`docs/demo-script.md`) |
| 11 | Testing and evaluation | **Evaluation design** | 15 pre-annotated questions, 5 types, metrics, 183 automated tests, honest corrections (run 1 vs run 2), then the verification layer (run 3) |
| 12 | Testing and evaluation | **Evaluation results** | Results tables from `docs/evaluation.md`: baseline (run 2) vs with verification (run 3): correct answers, unanswerable refused, citation grade, latency (about 2x); one chart if time (bar of correct/partial/incorrect per method and run) |
| 13 | Challenges and limitations | **What went wrong** | An exam-style question first answered from a link list (caught, fixed by verification + query rewriting); vague questions still get example prices; six-perspectives retrieval miss; strict vs lenient auto-grading; our own annotation error; security reviews found markdown-image and prompt-structure injection risks, fixed |
| 14 | Future improvements | **Next steps** | Stronger verifier model and a clarification step for vague questions, hybrid retrieval and reranking, chunk-size experiment, held-out question set |
| 15 | Conclusion | **Takeaways** | Vector retrieval wins on quality, keyword on speed; traceable citations work; refusing correctly is the hard part |
| 16 | Citations | **References** | AWS documents (titles and URLs from the manifest), PostgreSQL, ChromaDB, MCP, OpenAI, Streamlit docs |

Slides 14-16 can be one slide each or merged; the rubric lists them but not their length. Every member should present at least one section.

## Visual assets to export

- `docs/architecture.md`: system flowchart and question-path sequence diagram (mermaid.live to PNG).
- `database/docs/er-diagram.md`: ER diagram.
- `evaluation/results/run2-final/results.csv`: source for any chart (columns: qid, type, method, correctness, citation grade, hit, latency).

## Honesty checklist for the slides

- State that answers come from public AWS documents and are not official AWS guidance.
- Report the failures, not only the successes; the rubric asks for limitations and hallucination discussion.
- Say which two demo questions were used during development.
- Do not claim statistical significance (15 questions, one run).
