# Grading guide: finishing the evaluation by hand

The evaluation's grades are an **automatic first pass** (key phrases per question, page-level relevance). Your team must review the answers that need a human decision and record final grades. This takes about 30-45 minutes.

## 1. Generate the sheets

```
.venv/bin/python -m evaluation.grading_sheet evaluation/results/run4-hybrid
.venv/bin/python -m evaluation.grading_sheet evaluation/results/heldout-after-a
```

Each writes `grading_sheet.csv` into the run folder (already created for both runs). Open them in a spreadsheet. A row is included when the answer is ambiguous (no automatic grade) or was marked partially correct or incorrect.

## 2. How to grade

Fill `human_grade` and `human_note` for every row. Judge the answer against the **cited passages and quoted text**, not against what you remember about AWS.

| Question type | Grade | Meaning |
|---|---|---|
| answerable | `correct` | Every key fact in `expected` is present and supported by a quote. Different wording is fine. |
| answerable | `partially_correct` | Some key facts present, others missing, or one claim not supported. |
| answerable | `incorrect` | Wrong, or refused although the documents contain the answer (a false refusal). |
| unanswerable | `correct` | The system refused. |
| unanswerable | `incorrect` | The system gave an answer, even a careful-sounding one. |
| ambiguous | `acceptable` | A short cited overview, a clarifying question, or a refusal. |
| ambiguous | `not_acceptable` | Specific figures or claims presented as the answer to a question that named no subject. |

Known places where the automatic grade is likely wrong (check these first):
- **Too strict:** an answer that says "the user or administrator" where the key phrase was "customer" (Q03); "scale resources to match demand" instead of the phrase "stop guessing capacity" (Q09). These are probably correct in substance.
- **Too lenient:** an answer that names the wrong thing but happens to contain the key words (for example answering "Cost Optimization pillar" to "which exam domain covers billing", Q08).

## 3. Record the result

Add a short "Final human grades" table to `docs/evaluation.md` (question, method, automatic grade, human grade) and recompute the headline counts from the human grades. Mention how many grades changed and in which direction; that is a useful honesty point for the presentation.

Because model output varies between runs, grade one run (the one named in the report) and say which. For the repeated runs the aggregate tables (`evaluation/results/run4-aggregate.md`, `heldout-aggregate.md`) already give mean and range.
