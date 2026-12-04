"""Render evaluation results as Markdown, JSON and HTML reports."""

from __future__ import annotations

import html
import json
from pathlib import Path

_STATUS_EMOJI = {
    "pass": "PASS",
    "wrong_output": "WRONG OUTPUT",
    "exception": "EXCEPTION",
    "timeout": "TIMEOUT",
    "no_output": "NO OUTPUT",
}


def to_json(result: dict) -> str:
    return json.dumps(result, indent=2, default=str)


def to_markdown(result: dict) -> str:
    lines = [
        "# Code Evaluation Report",
        "",
        f"**Task:** {result['task']}",
        f"**Function:** `{result['function']}`",
        f"**Solution:** `{result['solution']}`",
        f"**Git commit:** {result['git_commit'] or 'n/a (not a git repo)'}",
        "",
        "## Summary",
        "",
        f"- **Verdict:** {result['verdict']}",
        f"- **Score:** {result['score_percent']}% ({result['pass_rate']} passed)",
        f"- **Total time:** {result['duration_s']}s",
        "",
        "## Per-Test Results",
        "",
        "| Test | Input | Expected | Actual | Status |",
        "|------|-------|----------|--------|--------|",
    ]
    for r in result["results"]:
        lines.append(
            f"| {r['name']} | `{r['input']}` | `{r['expected']}` | "
            f"`{r['actual']}` | {_STATUS_EMOJI[r['status']]} |"
        )
    lines += ["", "## Diffs (failed tests)", ""]
    failed = [r for r in result["results"] if r["status"] == "wrong_output"]
    if not failed:
        lines.append("_No wrong-output failures._")
    for r in failed:
        lines += [f"### {r['name']}", "", "```diff", r["diff"], "```", ""]
    errors = [r for r in result["results"] if r["error"]]
    lines += ["", "## Errors", ""]
    if not errors:
        lines.append("_No errors._")
    for r in errors:
        lines += [f"### {r['name']} ({r['status']})", "",
                  "```", (r["error"] or "").strip(), "```", ""]
    warnings = result["static_analysis"]["warnings"]
    lines += ["", "## Static Analysis (logical-mistake checks)", ""]
    if result["static_analysis"]["parse_error"]:
        lines.append(f"- **Parse error:** {result['static_analysis']['parse_error']}")
    elif not warnings:
        lines.append("_No warnings._")
    for w in warnings:
        lines.append(f"- {w}")
    if result.get("llm_assessment"):
        lines += ["", "## LLM Assessment", "", result["llm_assessment"]]
    return "\n".join(lines) + "\n"


def to_html(result: dict) -> str:
    rows = "".join(
        "<tr><td>{}</td><td><code>{}</code></td><td><code>{}</code></td>"
        "<td><code>{}</code></td><td>{}</td></tr>".format(
            html.escape(str(r["name"])),
            html.escape(str(r["input"])),
            html.escape(str(r["expected"])),
            html.escape(str(r["actual"])),
            _STATUS_EMOJI[r["status"]],
        )
        for r in result["results"]
    )
    warnings = "".join(
        f"<li>{html.escape(w)}</li>" for w in result["static_analysis"]["warnings"]
    ) or "<li>No warnings.</li>"
    llm = (f"<h2>LLM Assessment</h2><p>{html.escape(result['llm_assessment'])}</p>"
           if result.get("llm_assessment") else "")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Code Evaluation Report</title>
<style>body{{font-family:sans-serif;max-width:900px;margin:2em auto;padding:0 1em}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:6px;text-align:left}}
h1,h2{{color:#222}}</style></head>
<body>
<h1>Code Evaluation Report</h1>
<p><strong>Task:</strong> {html.escape(result['task'])}</p>
<p><strong>Verdict:</strong> {result['verdict']} &nbsp;|&nbsp;
<strong>Score:</strong> {result['score_percent']}% ({result['pass_rate']} passed)</p>
<h2>Per-Test Results</h2>
<table><tr><th>Test</th><th>Input</th><th>Expected</th><th>Actual</th><th>Status</th></tr>
{rows}</table>
<h2>Static Analysis</h2><ul>{warnings}</ul>
{llm}
</body></html>
"""


def write_reports(result: dict, output: str | Path, fmt: str) -> list[Path]:
    """Write report(s) for ``fmt`` in {md, json, html, all}; returns paths."""
    output = Path(output)
    written: list[Path] = []
    formats = {"md": ("md", to_markdown), "json": ("json", to_json),
               "html": ("html", to_html)}
    chosen = list(formats) if fmt == "all" else [fmt]
    for name in chosen:
        ext, renderer = formats[name]
        path = output if output.suffix == f".{ext}" else output.with_suffix(f".{ext}")
        if len(chosen) > 1 and output.suffix == f".{ext}":
            path = output  # keep the requested name for the matching format
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(renderer(result), encoding="utf-8")
        written.append(path)
    return written
