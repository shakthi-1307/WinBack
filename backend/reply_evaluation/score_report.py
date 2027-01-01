"""Writes the scores for people (markdown) and for the dashboard (JSON)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from backend.config.env_file_loader import ROOT
from backend.reply_evaluation.reply_scoring import ReaderScore

REPORT_PATH = ROOT / "docs" / "reply_reading_results.md"
RESULTS_PATH = Path(__file__).parent / "results" / "latest_results.json"

LANGUAGES = {"english": "English", "tamil_mix": "Tamil in English letters",
             "hindi_mix": "Hindi in English letters", "native_script": "Tamil or Hindi script"}


def percent(share: float) -> str:
    return f"{share * 100:.0f}%"


def _table(first: str, scores: list[ReaderScore], rows: list[str], cell) -> list[str]:
    names = [score.reader for score in scores]
    return [f"| {first} | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|",
            *(f"| {row} | " + " | ".join(cell(s, row) for s in scores) + " |" for row in rows)]


def _group_cell(field: str, labels: dict[str, str]):
    codes = {label: code for code, label in labels.items()}

    def cell(score: ReaderScore, row: str) -> str:
        right, total = getattr(score, field)[codes[row]]
        return f"{right} of {total}"
    return cell


def markdown_report(scores: list[ReaderScore], measured_on: date) -> str:
    first = scores[0]
    summary = {
        "Correct": lambda s: f"{s.correct} of {s.total} ({percent(s.correct / s.total)})",
        "Likely true accuracy": lambda s: f"{percent(s.likely_range[0])} to {percent(s.likely_range[1])}",
        "Harmful mistakes": lambda s: str(s.harmful),
    }
    intents = {code: code for code in first.by_intent}
    languages = {code: LANGUAGES.get(code, code) for code in first.by_language}
    lines = [
        "# How well WinBack understands replies", "",
        f"Measured on {measured_on.isoformat()} with {first.total} test replies.", "",
        *_table("", scores, list(summary), lambda s, row: summary[row](s)), "",
        "A reply counts as correct only if both the meaning and the date are right.",
        "A mistake is **harmful** if it could charge someone who didn't agree, charge on a day",
        "they didn't choose, or keep messaging someone who asked to be left alone.", "",
        "## By language", "",
        *_table("Language", scores, list(languages.values()), _group_cell("by_language", languages)), "",
        "## By meaning", "",
        *_table("Meaning", scores, list(intents.values()), _group_cell("by_intent", intents)), "",
        "## Every mistake", "",
    ]
    for score in scores:
        lines += [f"### {score.reader}", ""]
        if not score.mistakes:
            lines += ["None.", ""]
            continue
        lines += ["| Reply | Correct | Answered | Harmful |", "|---|---|---|---|"]
        lines += [f"| {m.text.replace('|', '/')} | {m.correct} | {m.answered} | "
                  f"{'**yes**' if m.harmful else 'no'} |"
                  for m in sorted(score.mistakes, key=lambda m: not m.harmful)]
        lines.append("")
    lines += [
        "## Limits of this test", "",
        "- The replies were written for this test. They are not from real customers.",
        "- The test is small, so differences of a few replies between readers mean little.",
        "- Readers must not be adjusted using the test replies. Use the practice ones.", "",
        "Run it again with `python -m backend.reply_evaluation.run_reply_test`.", ""]
    return "\n".join(lines)


def save_reports(scores: list[ReaderScore], measured_on: date,
                 report_path: Path = REPORT_PATH, results_path: Path = RESULTS_PATH) -> None:
    for path in (report_path, results_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(markdown_report(scores, measured_on), encoding="utf-8")
    results_path.write_text(json.dumps({
        "measured_on": measured_on.isoformat(),
        "readers": [score.as_dict() for score in scores]}, ensure_ascii=False, indent=1),
        encoding="utf-8")


def latest_results(path: Path = RESULTS_PATH) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
