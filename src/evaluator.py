"""Orchestrate an evaluation: load tests, run them, score, classify."""

from __future__ import annotations

import difflib
import time
from pathlib import Path

from .analyzer import analyse_solution
from .git_utils import get_commit_hash
from .runner import run_case
from .test_loader import load_test_spec


def _diff(expected, actual) -> str:
    """A small unified diff between expected and actual values."""
    exp_lines = str(expected).splitlines() or [""]
    act_lines = str(actual).splitlines() or [""]
    return "\n".join(difflib.unified_diff(
        exp_lines, act_lines, fromfile="expected", tofile="actual",
        lineterm=""))


def evaluate(
    solution_path: str | Path,
    test_spec_path: str | Path,
    timeout: float = 5.0,
) -> dict:
    """Evaluate ``solution_path`` against ``test_spec_path``.

    Returns a plain dict (JSON-serialisable) with overall score, pass
    rate, per-test results, static-analysis warnings and a verdict:
    ``Pass`` (>= 100%), ``Partial`` (>= 50%) or ``Fail`` (< 50%).
    """
    solution_path = Path(solution_path)
    spec = load_test_spec(test_spec_path)
    function_name = spec["function"]

    started = time.monotonic()
    analysis = analyse_solution(solution_path, function_name)

    results = []
    for case in spec["cases"]:
        case_started = time.monotonic()
        outcome = run_case(solution_path, function_name, case, timeout=timeout)
        outcome["duration_s"] = round(time.monotonic() - case_started, 3)
        results.append({
            "name": case["name"],
            "input": case["input"],
            "expected": case["expected"],
            "actual": outcome["actual"],
            "status": outcome["status"],
            "error": outcome["error"],
            "stderr": outcome["stderr"],
            "duration_s": outcome["duration_s"],
            "diff": _diff(case["expected"], outcome["actual"])
            if outcome["status"] == "wrong_output" else "",
        })

    total = len(results)
    passed = sum(1 for r in results if r["status"] == "pass")
    score = round(100.0 * passed / total, 1) if total else 0.0
    verdict = "Pass" if score == 100.0 else ("Partial" if score >= 50 else "Fail")

    return {
        "task": spec["task"],
        "function": function_name,
        "solution": str(solution_path),
        "test_spec": str(test_spec_path),
        "git_commit": get_commit_hash(solution_path.parent),
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "score_percent": score,
        "pass_rate": f"{passed}/{total}",
        "verdict": verdict,
        "duration_s": round(time.monotonic() - started, 3),
        "static_analysis": analysis,
        "results": results,
    }
