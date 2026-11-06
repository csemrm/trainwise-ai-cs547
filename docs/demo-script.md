# Live demo script

Target: about 10 minutes, all four members speaking. Suggested split (change as you like): **Amin** problem, corpus and architecture; **Mostafizur** data model, ingestion and retrieval; **Naveena** MCP server and RAG/citations; **Samrah** evaluation, limitations and future work.

## Before you present (15 minutes ahead)

1. `docker compose up -d postgres app` and open http://localhost:8501. Ask one throwaway question so the model and index are loaded (the first query is slow).
2. Open `docs/architecture.md` rendered, `database/docs/er-diagram.md` rendered, and `evaluation/results/run2-final/summary.md`.
3. Have a second terminal ready for the MCP demo (`docker compose run --rm -T mcp`, or Claude Code in this repo with `.mcp.json` approved).
4. Answers vary slightly between runs (temperature 0 is not deterministic). The "expected" lines below are what the official evaluation run produced; if the live answer differs, say so and grade what you see.

## The five required questions

Use the sidebar to switch between **Vector** and **Keyword** for each, because the rubric asks you to compare approaches. Grade each answer aloud as correct, partially correct or incorrect, citing the evidence in the expanded passage.

| # | Type | Type this | Expected (run 2) | What to point out |
|---|---|---|---|---|
| 1 | Direct, one document | `Who is responsible for patching the guest operating system on an Amazon EC2 instance?` | Both answer: the customer/user patches the guest OS (Security pillar pp.9-10). Vector says "user or administrator", keyword says customer. Vector = partially correct by our strict key-word check, correct in substance | Open the cited passage; show page and section. Note this question was used while developing, so it is not a blind test |
| 2 | Multi-document | `How does the shared responsibility model apply to sustainability and to security?` | Vector: correct, cites Sustainability and Security pillars. Keyword: partial (misses the "of the cloud / in the cloud" framing) | Evidence from two different documents in one answer; compare citations |
| 3 | Different wording | `How can I avoid having too little or too much infrastructure when my demand is hard to predict?` | Both: substantively right (scale resources automatically to match demand); the source phrase "stop guessing capacity" is not used. Both partially correct by the strict check | Semantic retrieval finds relevant passages despite different wording; explain why the strict grader marks partial |
| 4 | Ambiguous | `Tell me about security.` | Both give a cited high-level overview (shared responsibility, identity, encryption). Acceptable. Optionally also show `How much does it cost?`: keyword refuses (acceptable), vector quotes example architecture prices (not acceptable) | A broad question gets a broad answer; the cost example shows where vector retrieval overreaches |
| 5 | Unanswerable | `Does AWS guarantee that I will get a job after passing the Cloud Practitioner exam?` | Keyword: refuses with the fixed message (correct). Vector: answered instead of refusing (incorrect by our rule; wording was careful: "passages do not state a guarantee") | Be upfront: this is our main known weakness. Show the refusal path with keyword, then explain the planned fix (a verification pass) |

If time allows, also try `What is the registration fee for the Cloud Practitioner exam?` (both methods refused in the official run) to show the safe path working.

## MCP demonstration (about 2 minutes)

In Claude Code (this repo, `.mcp.json` approved) or the MCP inspector, call:

1. `list_documents` (shows the 11 documents and ids).
2. `search_documents` with `{"query": "Who is responsible for patching the guest operating system on EC2?", "top_k": 3}` then the same with `"method": "keyword"`.
3. `get_document` with `{"document_id": 7, "section": "shared responsibility"}` to trace a citation back to stored text.
4. An error case, for example `{"query": "   "}` or `{"document_id": 9999}`, to show the clear error message.

Fallback if the live tools misbehave: show `docs/mcp-sample-requests.md`, which contains real request/response pairs.

## Talking points for results and limits (Samrah)

- Table from `docs/evaluation.md`: vector Hit@5 0.60 vs keyword 0.30; correct answers 8 vs 6; citation grade 0.90 vs 0.57; keyword about 8x faster at retrieval.
- Honest failures: six CAF perspectives (right document, wrong page, safe refusal); job guarantee and cost example (vector overreach).
- Evaluation integrity: questions annotated before running; our own annotation error and grader bug were found by the first run, documented and fixed before the official run.
- Future work: answer verification pass, hybrid retrieval with reranking, chunk-size experiment, held-out question set.

## If something fails during the demo

- UI shows a red error: read it aloud (it names the failing component without secrets), then switch the method to keyword, which does not need the embedding service.
- Docker not running: `docker compose up -d postgres app` and wait for healthy.
- Out of time: skip the MCP live calls and show `docs/mcp-sample-requests.md`.
