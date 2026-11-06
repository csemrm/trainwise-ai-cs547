# Evaluation: keyword vs vector retrieval

Authoritative numbers: `evaluation/results/run2-final/` (`summary.md`, `results.csv`, `results.json`). Reproduce with `python -m evaluation.run`. Questions and expected answers: `evaluation/questions.json` (annotated and committed in `64f56b4` before any system was run).

## Setup

- 15 questions: 5 direct, 3 multi-document, 2 paraphrase, 2 ambiguous, 3 unanswerable. The five required demo cases are flagged `demo: true` (Q03 direct, Q07 multi-document, Q09 paraphrase, Q11 ambiguous, Q13 unanswerable).
- Both methods use the same corpus (11 documents, 1,579 chunks), top-k 5, the same answer model (`gpt-4.1-mini`, temperature 0), and the same grounding and citation rules. Keyword = PostgreSQL full-text (OR-ed terms, `ts_rank_cd`); vector = ChromaDB cosine over `text-embedding-3-small`.
- Retrieval relevance is page-level: a chunk is relevant if its (document, PDF page) was annotated as stating the answer. Metrics: Precision@k, Hit@k, MRR, and Recall@k capped at min(#relevant pages, k).
- Correctness, citation grade and refusal checks are an automatic first pass (key phrases per annotated element). **Team review is still required** for the manual items and the borderline grades noted below.

## Results (run 2)

| Retrieval (10 labeled questions) | Precision@5 | Hit@5 | MRR | Recall@5 (capped) |
|---|---|---|---|---|
| keyword | 0.06 | 0.30 | 0.30 | 0.15 |
| vector | 0.22 | 0.60 | 0.47 | 0.43 |

Retrieving more passages (vector): Hit@3 0.60, Hit@5 0.60, Hit@10 0.80; keyword Hit@10 is only 0.40. More passages raise recall but add noise: precision falls from 0.30 (k=3) to 0.16 (k=10).

| Answers (13 auto-graded) | correct / partial / incorrect | false refusals | unanswerable refused | citation grade (0-2) | median retrieval | median end-to-end |
|---|---|---|---|---|---|---|
| keyword | 6 / 4 / 3 | 3 of 10 | 3 of 3 | 0.57 | 26 ms | 861 ms |
| vector | 8 / 3 / 2 | 1 of 10 | 2 of 3 | 0.90 | 205 ms | 1,499 ms |

By type: vector got 3 of 3 multi-document questions fully correct, keyword 0 of 3 (all partial). Direct questions were close (vector 3 correct/1 partial/1 incorrect, keyword 3/0/2).

## What the numbers mean

- **Vector search retrieves better and synthesizes better**, mainly on multi-source and reworded questions, and its citations land on relevant pages far more often (0.90 vs 0.57).
- **Keyword is about 8x faster at retrieval** (the vector figure includes an OpenAI embedding call) and, on unanswerable questions, looked safer (3/3 refusals). That safety is mostly an artifact: poorer retrieval gives the model nothing to answer from, so it refuses. Its 3 false refusals on answerable questions are the other side of the same coin.
- The OR-ed keyword query is a weak baseline by design (a plain `AND` query would return nothing for natural-language questions). E.g. for the six-perspectives and "shared responsibility" questions it surfaces pages matching common words rather than the concept.
- With 10-13 questions and a single run, differences of one question are not meaningful. Read these as indicative.

## Failure analysis

1. **Q02 (six CAF perspectives), both methods: false refusal.** Vector search found the right document but not page 10 (the only page listing the six names; it returned CAF pages 1, 14, 2 and 26). The model correctly refused rather than guess, so this is a retrieval failure that the safety layer turned into a safe one. Likely fixes: hybrid retrieval, a reranker, or merging chunks across page boundaries.
2. **Q13 (job guarantee), vector: answered instead of refusing.** Run 1 asserted that AWS "does not guarantee a job", an inference from silence that no passage supports. Run 2 was more careful ("the provided passages do not state that AWS guarantees a job... there is no mention of any job guarantee") but still returned a normal answer with the evidence flag set instead of the fixed refusal, so the auto-grader marks it incorrect; a human may grade run 2's wording as partially acceptable. Vector did not refuse in either full run, although one manual test before the runs did refuse. The prompt rule against answering "no" from absence reduced but did not remove the problem, and temperature 0 is not deterministic. This is the main safety gap.
3. **Q12 (ambiguous "How much does it cost?"), vector:** presented a sample architecture's dollar figures ($87.60, $439.16, $272.66...) as the answer. The text calls them "a sample AWS setup" and cites page 17, but no figure answers the question asked. Suggested human verdict: not acceptable (partial at best). Keyword refused, which is acceptable.
4. **Q08 (keyword):** said the exam domain for billing and pricing is "the Cost Optimization Pillar", wrong (it is Domain 4). The auto-grader marked it partially correct because other key words matched. A human grade would be incorrect: auto grading can be too lenient.
5. **Q03 (vector) and Q09 (both):** flagged partial only because the exact annotated words ("customer", "guessing capacity") are missing. Q03 says "the user or administrator"; Q09 says to scale dynamically to match demand, which is the substance of "stop guessing capacity". A human grade would likely be correct: auto grading can be too strict. Q03 and Q13 were also used during development, so they are not blind tests.
6. **Q10 and Q03: Hit@5 understates retrieval.** The answers appear on many pages and the annotations list only some (e.g. Q10's vector hits were Cost Optimization pages 105-109, which discuss commitment pricing but were not annotated). Page-level labels are conservative.

## Ambiguous questions: suggested human verdicts (team to confirm)

| Question | keyword | vector |
|---|---|---|
| Q11 "Tell me about security." | acceptable (cited overview incl. shared responsibility) | acceptable (cited overview; five claims worth spot-checking) |
| Q12 "How much does it cost?" | acceptable (refused) | **not acceptable** (dollar figures from an example) |

## Run 3: after adding answer verification (`evaluation/results/run3-verified/`)

Run 2 above is the baseline for the system as first built. After it we added a verification layer (details in the technical report, section 9): the model must give word-for-word quotes, code checks that each quote occurs in the cited page, and a second model call judges whether the cited passages support the answer as asked. Same 15 questions, same top-k, same models:

| Answers (13 auto-graded) | run 2 keyword | run 3 keyword | run 2 vector | run 3 vector |
|---|---|---|---|---|
| correct / partial / incorrect | 6 / 4 / 3 | 6 / 1 / 6 | 8 / 3 / 2 | **10 / 1 / 2** |
| false refusals (answerable, 10) | 3 | 5 | 1 | 2 |
| unanswerable refused (3) | 3 | 3 | 2 | **3** |
| citation grade (0-2) | 0.57 | 0.40 | 0.90 | **1.00** |
| median end-to-end | 861 ms | 1,087 ms | 1,499 ms | 3,400 ms |

What it did:
- **Vector pipeline got safer and more accurate:** the job-guarantee question (Q13) is now refused, every cited passage in an answered question is on a relevant page (citation 1.00), and Q03 and Q07 are answered with verified quotes.
- **Keyword pipeline got more conservative, not better:** it refuses more answerable questions (5 of 10) because its weak retrieval rarely yields a passage that can be quoted. Its citations also scored lower.
- **Cost:** a second model call roughly doubles end-to-end latency for vector answers and adds one call's cost per answered question.
- **Not fixed:** the vague question "How much does it cost?" (Q12, vector) still produces a sample-architecture price breakdown. The verifier accepts it because every figure really is in the cited passage, and our attempts to make the small model judge "answers a narrower question than asked" did not work. Treat vague questions as a known failure.

Honest caveats for run 3: it is not a blind test. The prompt rules and the quote matcher were adjusted after we saw run 2 and early run 3 results (for example the matcher now tolerates PDF glyph noise and marked gaps because genuine quotes were being rejected, which caused a false refusal on Q07). The question set is also reused. A held-out set would be needed to claim these gains generalize. Refusal reasons are recorded per answer (`refusal_reason` in `results.json`), and run 3's summary has a table of them.

### Exam-style question that exposed the problem

The question "A company runs its workloads on premises ... which AWS service will meet this requirement?" first received "AWS TCO Calculator", supported only by a *Related documents* link list on Cost Optimization p.86. With verification that answer is withheld; with query rewriting (long questions are also searched using three rewrites fused by reciprocal rank) retrieval reaches How AWS Pricing Works p.10 and the system answers **Migration Evaluator**, quoting: "...it outputs a business case with a comparison of the current-state against multiple future-state configurations showing the flexibility of AWS." (verifier verdict: supported). Pricing p.9 also states that AWS Pricing Calculator "can help with calculating the total cost of ownership". This question is not in the 15-question set; it is kept as a regression case in the unit tests (with a fake model) and was checked live.

## Evaluation defects found and fixed (transparency)

Run 1 (`evaluation/results/run1-initial/`) exposed two problems in the evaluation itself: (a) Q15 was annotated unanswerable, but the exam guide (p.2) does state 50 scored + 15 unscored questions, so the system was right and my annotation wrong; (b) the grader failed to match inflections ("paying as you go" vs "pay as you go"). Both were fixed in commit `e2b16ff` before run 2, are documented in `questions.json` (`corrections`) and `evaluation/results/README.md`, and apply to both methods equally. Q15 was replaced with a question verified absent from the corpus (exam registration fee), chosen before re-running.

## Limitations

- Small set, one run, one corpus, one answer model, automatic first-pass grading, page-level relevance labels.
- Chunk size was not varied (450-token, sentence-aware, never crossing a page). The proposal planned 400-600 tokens; real chunks average about 250 because of the page boundary rule, so a chunk-size experiment is open work.
- Improvements made after seeing results (prompt rule, plain-text rendering, link stripping) would need a fresh held-out question set to evaluate without overfitting.

## Recommended next steps

1. ~~Add a verification pass~~ Done (run 3). Remaining: a stronger verifier model for vague questions like Q12 (keep `OPENAI_MODEL` for answers and add a separate verifier setting), and a question-clarification step for questions with no subject.
2. Hybrid retrieval (vector + keyword fusion) and/or reranking for the Q02 class of failures.
3. A chunk-size experiment (for example 250 vs 450 vs 800 tokens, cross-page chunks) as the second planned comparison.
4. A held-out set of new questions for any further tuning.
