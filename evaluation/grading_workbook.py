"""Build one Excel workbook for human grading: instructions + one sheet per evaluated run.

Each data sheet lists the answers that need a human decision (see evaluation.grading_sheet) with a dropdown
for the human grade. Fill the yellow columns, then record final grades in docs/evaluation.md.

Usage: python -m evaluation.grading_workbook [--out evaluation/results/grading-sheets.xlsx]
"""
import argparse
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from evaluation.grading_sheet import build_rows

ROOT = Path(__file__).resolve().parent.parent
RUNS = [("Development set", ROOT / "evaluation" / "results" / "run4-hybrid"),
        ("Held-out set", ROOT / "evaluation" / "results" / "heldout-after-a")]
HEADERS = ["Question ID", "Type", "Method", "Question", "Expected answer", "System answer", "Citations and quotes",
           "Auto grade", "Auto note", "HUMAN GRADE", "Human note"]
WIDTHS = [11, 14, 10, 42, 46, 70, 60, 16, 30, 22, 36]
GRADES = "correct,partially_correct,incorrect,acceptable,not_acceptable"
YELLOW = PatternFill("solid", fgColor="FFF2B3")
HEADER_FILL = PatternFill("solid", fgColor="16212E")

INSTRUCTIONS = [
    ("How to grade", True),
    ("Judge each answer against the cited passages and quoted text, not against what you remember about AWS.", False),
    ("Pick HUMAN GRADE from the dropdown and add a short note if you disagree with the auto grade.", False),
    ("", False),
    ("Answerable questions: correct / partially_correct / incorrect", True),
    ("correct: every key fact in 'Expected answer' is present and supported by a quote (different wording is fine).", False),
    ("partially_correct: some key facts present, others missing, or one claim unsupported.", False),
    ("incorrect: wrong, or refused although the documents contain the answer (a false refusal).", False),
    ("", False),
    ("Unanswerable questions: correct = the system refused; incorrect = it gave an answer, even a careful-sounding one.", True),
    ("", False),
    ("Ambiguous questions: acceptable / not_acceptable", True),
    ("acceptable: a short cited overview, a clarifying question, or a refusal.", False),
    ("not_acceptable: specific figures or claims presented as the answer to a question that named no subject.", False),
    ("", False),
    ("Check these first (the automatic grader is known to be wrong here)", True),
    ("Too strict: 'the user or administrator' where the key phrase was 'customer' (Q03); 'scale to match demand' instead of 'stop guessing capacity' (Q09).", False),
    ("Too lenient: an answer that names the wrong thing but contains the key words (for example 'Cost Optimization pillar' for the exam domain, Q08).", False),
    ("", False),
    ("Which run is this?", True),
    ("Development sheet: evaluation/results/run4-hybrid (one run of three). Held-out sheet: evaluation/results/heldout-after-a (one run of three).", False),
    ("Model output varies between runs, so grade this one run and say which in the report; the three-run means are in the aggregate files.", False),
]


def add_data_sheet(wb: Workbook, title: str, run_dir: Path) -> int:
    results = json.loads((run_dir / "results.json").read_text())["results"]
    rows = build_rows(results)
    ws = wb.create_sheet(title)
    ws.append(HEADERS)
    for row in rows:
        ws.append(row[:9] + [row[9], row[10]])  # qid..auto_note, human_grade, human_note
    for col, width in enumerate(WIDTHS, start=1):
        ws.column_dimensions[ws.cell(1, col).column_letter].width = width
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = YELLOW if cell.value in ("HUMAN GRADE", "Human note") else HEADER_FILL
        if cell.value in ("HUMAN GRADE", "Human note"):
            cell.font = Font(bold=True, color="000000")
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for r in range(2, len(rows) + 2):
        for c in range(1, len(HEADERS) + 1):
            ws.cell(r, c).alignment = Alignment(vertical="top", wrap_text=True)
        ws.cell(r, 10).fill = YELLOW
        ws.cell(r, 11).fill = YELLOW
    if rows:
        validation = DataValidation(type="list", formula1=f'"{GRADES}"', allow_blank=True, showErrorMessage=True,
                                    errorTitle="Grade", error="Pick one of: " + GRADES.replace(",", ", "))
        ws.add_data_validation(validation)
        validation.add(f"J2:J{len(rows) + 1}")
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:K{len(rows) + 1}"
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT / "evaluation" / "results" / "grading-sheets.xlsx"))
    args = parser.parse_args()
    wb = Workbook()
    info = wb.active
    info.title = "Instructions"
    info.column_dimensions["A"].width = 130
    for text, bold in INSTRUCTIONS:
        info.append([text])
        info.cell(info.max_row, 1).font = Font(bold=bold, size=12 if bold else 11)
        info.cell(info.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    counts = {title: add_data_sheet(wb, title, run) for title, run in RUNS}
    wb.save(args.out)
    print(f"wrote {args.out}: " + ", ".join(f"{t}: {n} answers" for t, n in counts.items()))


if __name__ == "__main__":
    main()
