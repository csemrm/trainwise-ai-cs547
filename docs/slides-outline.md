# Slide outline

**The deck is built.** Slide source (one HTML file per slide, with speaker notes and suggested presenters) is in `docs/slides-deck/project/`; it was published as a private Artifact (https://claude.ai/artifact/1yQYLVZEDWJSgxWTfNm6je), from which it can be presented and downloaded as .pptx or PDF. This outline remains the plan it was built from.

Maps the course's required slide contents to concrete slides, with the source file for each figure or number. Aim for 12-14 slides; keep text short and cite sources on the slide (AWS documents by title; tools by name).

| # | Required content | Slide | Content and source |
|---|---|---|---|
| 1 | Title and team | **TrainWise AI** | Title, one-line description, CS 547 Project 2, Group 2: Md Al Amin (162995), Md Mostafizur Rahman (164069), Naveena Thalari (164023), Samarah Hiba (164189), date |
| 2 | Problem and objectives | **Why this exists** | Answers are buried in long PDFs; keyword search misses paraphrases; chatbots invent facts. Objectives: grounded, cited, refuses when unsure, MCP-accessible (technical report sections 1-2) |
| 3 | Data / documents | **The corpus** | 11 public AWS documents, 1,387 pages, 1,579 chunks; sources in `corpus/MANIFEST.md`; note the exam-dump exclusion as an integrity decision |
| 4 | System architecture | **Architecture** | System diagram from `docs/diagrams/page-architecture.svg` (or the Mermaid version in `docs/architecture.md`); one sentence on shared retrieval services |
| 5 | Database / data-model design | **Data model** | ER diagram from `docs/diagrams/page-erd-physical.svg` (or `database/docs/er-diagram.md`); call out vector_id link, 3NF, UNIQUE/CHECK constraints, GIN full-text index |
| 6 | Key features and implementation | **Document pipeline** | extract, clean, chunk (page-bound), transactional load, idempotent index; show one chunk with page and section |
| 7 | Key features and implementation | **Retrieval: keyword, vector, hybrid** | Postgres full-text vs Chroma cosine on OpenAI embeddings vs the two fused by reciprocal rank; same corpus, same top-k |
| 8 | Key features and implementation | **Grounded answers and citations** | Question-path diagram (`docs/diagrams/page-request-flows.svg`); clarify gate for vague questions, strict JSON, label validation, **verbatim quotes checked in code**, **second-call support check**, refusal rule, plain-text rendering; show the "Exact text from the documents" block |
| 9 | Key features and implementation | **MCP server** | Three tools table (`mcp_server/README.md`), a sample request/response from `docs/mcp-sample-requests.md`, error handling |
| 10 | Demonstration results | **Live demo** | Five required questions and the correct/partial/incorrect verdict for each (`docs/demo-script.md`) |
| 11 | Testing and evaluation | **Evaluation design** | 15 pre-annotated questions (5 types) plus 10 held-out questions, metrics, 255 automated tests, honest corrections (run 1 vs run 2), the verification layer (run 3), then three repeated runs per method (run 4) |
| 12 | Testing and evaluation | **Evaluation results** | Tables from `docs/evaluation.md`: baseline (run 2) vs with verification (run 3), then the mean and range over three runs for keyword, vector and hybrid (`evaluation/results/run4-aggregate.md`): correct answers, false refusals, unanswerable refused, latency (verification about 2x); held-out results; one chart if time (bar of correct/partial/incorrect per method) |
| 13 | Challenges and limitations | **What went wrong** | An exam-style question first answered from a link list (caught, fixed by verification + query rewriting); vague questions that name a topic still get a broad answer (subject-less ones are now asked back); six-perspectives retrieval miss; strict vs lenient auto-grading; our own annotation error; run-to-run variation of 1-3 questions; security reviews found markdown-image and prompt-structure injection risks, fixed |
| 14 | Future improvements | **Next steps** | Reranking, better clarification for vague questions that name a topic, merging chunks across page boundaries, table extraction, a larger human-graded question set. (Already done: verification, hybrid retrieval, chunk-size experiment, held-out set, clarification rule.) |
| 15 | Conclusion | **Takeaways** | Vector and hybrid retrieval win on quality, keyword on speed; traceable citations work; refusing correctly is the hard part |
| 16 | Citations | **References** | AWS documents (titles and URLs from the manifest), PostgreSQL, ChromaDB, MCP, OpenAI, Streamlit docs |

Slides 14-16 can be one slide each or merged; the rubric lists them but not their length. Every member should present at least one section.

## Visual assets to export

- `docs/diagrams/page-*.svg` (architecture, request flows, physical and conceptual ER diagrams) or `docs/diagrams/trainwise-diagrams.pdf`; the Mermaid versions in `docs/architecture.md` and `database/docs/er-diagram.md` are the editable sources.
- `evaluation/results/run2-final/results.csv`: source for any chart (columns: qid, type, method, correctness, citation grade, hit, latency).

## Honesty checklist for the slides

- State that answers come from public AWS documents and are not official AWS guidance.
- Report the failures, not only the successes; the rubric asks for limitations and hallucination discussion.
- Say which two demo questions were used during development.
- Do not claim statistical significance (13 to 15 questions per set, three runs, automatic first-pass grading).
