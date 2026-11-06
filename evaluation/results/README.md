# Evaluation runs

- `run1-initial/`: first run against the question set committed in `64f56b4` (annotations written before any run). Kept unchanged for transparency. Reading it exposed two defects in the *evaluation*, not the system:
  1. **Annotation error (Q15):** it was annotated as unanswerable ("the guide gives no question count"), but `exam guide p.2` states "The exam includes 50 questions that affect your score" and "15 unscored questions". The system's answer (50 + 15 unscored, duration not stated) was supported by the documents; the auto-grader marked it incorrect.
  2. **Grader bug:** key-phrase matching was inflection-sensitive, so "paying as you go" did not match "pay as you go" (Q04 vector marked partially correct wrongly).
- `run2-final/`: re-run after fixing both (grader now stems words; Q15 replaced by a verified-unanswerable question about the exam registration fee). The corrections are listed in `evaluation/questions.json` under `corrections`.

Neither fix was chosen to favor a method: the grader change applies to both methods equally, and the replacement question was picked before re-running. Results of run 1 remain the reference for what the original annotations produced.
- `run3-verified/`: the system after adding answer verification (verbatim quotes checked in code, a second support-check call, rejection of link-list quotes) and query rewriting for long questions (not triggered by these 15 short questions). Same question set as run 2. Not a blind test: prompts and the quote matcher were adjusted after seeing earlier results. Compare with `run2-final/` in `docs/evaluation.md`.
