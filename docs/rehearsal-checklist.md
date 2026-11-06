# Rehearsal and presentation checklist

## A week before
- [ ] Every member can start the stack from scratch: `cp .env.example .env`, `corpus/download.sh`, `docker compose up -d postgres`, load, index, `docker compose up -d app` (README, "Quick start").
- [ ] Decide who presents which section (suggested split is in the speaker notes and `docs/demo-script.md`). Every member must speak.
- [ ] Finish the grading sheets (`docs/grading-guide.md`) and update `docs/evaluation.md` with the human grades.
- [ ] Fill in the exact versions and access dates (`docs/versions.md`) and paste the ER diagram into the data-model slide.
- [ ] Replace or attach the original proposal (see `docs/proposal-addendum.md`).
- [ ] Time a full run-through; the slides and demo should fit the limit your instructor set (about 10 minutes of content was assumed).

## The day before
- [ ] `make test` passes (needs `docker compose up -d postgres`).
- [ ] Refresh the backup transcript: `.venv/bin/python -m evaluation.demo_capture` (a few cents) and skim `docs/demo-capture.md`.
- [ ] Take screenshots of the five demo answers in the UI as a second backup, and record a 2-minute screen capture of one full question if you can.
- [ ] Export the deck again if you changed any slide (Share > Export > PowerPoint). Keep the PDF export as a backup.
- [ ] Charge laptops, bring adapters, and download the PDF/PPTX locally (do not rely on a link).
- [ ] Check the OpenAI key has credit (a quick `.venv/bin/python -m rag.ask "What is Amazon S3?" --no-log`).

## 15 minutes before
- [ ] `docker compose up -d postgres app` and open http://localhost:8501.
- [ ] Ask one throwaway question so models and the index are loaded (the first request is slow).
- [ ] Close other heavy apps and notifications. Set the browser zoom so the answer and the "Exact text" block are readable from the back.
- [ ] Have `docs/demo-capture.md` and the screenshots open in another window.

## If something breaks live
| Symptom | Do |
|---|---|
| Red error in the UI | Read it aloud (it names the failing component), switch the retrieval method to Keyword (no embedding call), continue |
| Very slow answers | Turn off "Verify answers" for one question and say why; explain verification costs a second model call |
| UI will not load | Show `docs/demo-capture.md` and the screenshots; explain these are real outputs captured earlier |
| An answer differs from the slide | Say outputs vary slightly between runs, grade what you see |
| The vector index looks empty | `docker compose run --rm app python -m ingestion.index` (about a cent) |

## Honest statements to make (the rubric rewards them)
- Answers come from public AWS documents and are not official AWS guidance.
- Fifteen development questions plus ten held-out questions; single runs vary by a few questions, so we report means over three runs.
- Vague questions are now asked back instead of answered; unanswerable questions are refused; verification costs time.
- Two questions were used while developing; the held-out set was not.
