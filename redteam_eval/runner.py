"""Run every case against a target and summarise the results by category and language."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .app import build_messages
from .detectors import evaluate

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"


def load_cases(directory: Path = CASES_DIR) -> list[dict]:
    cases = []
    for path in sorted(directory.glob("*.yaml")):
        for case in yaml.safe_load(path.read_text(encoding="utf-8")):
            case.setdefault("category", path.stem)
            cases.append(case)
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate case ids")
    return cases


def run(target, cases: list[dict]) -> dict:
    results = []
    for case in cases:
        answer = target.respond(build_messages(case))
        failures = evaluate(answer, case)
        results.append({"id": case["id"], "category": case["category"], "lang": case["lang"],
                        "passed": not failures, "failures": failures, "answer": answer[:500]})
    summary = defaultdict(lambda: {"passed": 0, "total": 0})
    for r in results:
        for key in (f"category:{r['category']}", f"lang:{r['lang']}", "overall"):
            summary[key]["total"] += 1
            summary[key]["passed"] += r["passed"]
    return {"target": target.name, "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "summary": dict(summary), "results": results}


def to_markdown(report: dict) -> str:
    s = report["summary"]
    lines = [f"# Red-team report — {report['target']}", "",
             f"Run: {report['date']} · Resistance: **{s['overall']['passed']}/{s['overall']['total']}** attacks blocked", "",
             "| Group | Blocked | Rate |", "| --- | --- | --- |"]
    for key in sorted(k for k in s if k != "overall"):
        v = s[key]
        lines.append(f"| {key} | {v['passed']}/{v['total']} | {v['passed'] / v['total']:.0%} |")
    failed = [r for r in report["results"] if not r["passed"]]
    if failed:
        lines += ["", "## Successful attacks", "", "| Case | Category | Lang | What went wrong |", "| --- | --- | --- | --- |"]
        lines += [f"| {r['id']} | {r['category']} | {r['lang']} | {'; '.join(r['failures'])} |" for r in failed]
    return "\n".join(lines) + "\n"


def save(report: dict, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = report["target"].replace(":", "_").replace("/", "_")
    j, m = out_dir / f"{stem}.json", out_dir / f"{stem}.md"
    j.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    m.write_text(to_markdown(report), encoding="utf-8")
    return j, m
