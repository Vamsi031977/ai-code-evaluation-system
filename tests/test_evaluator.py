"""Tests for the AI-Generated Code Evaluation System.

Covers: correct solution passes all, wrong-output solution fails with a
diff, exception classification, timeout handling, report generation,
and the static-analysis (logical mistake) checks.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SPEC = EXAMPLES / "sample_tests.json"
CORRECT = EXAMPLES / "correct_solution.py"
BUGGY = EXAMPLES / "buggy_solution.py"

sys.path.insert(0, str(ROOT))

from src.analyzer import analyse_solution  # noqa: E402
from src.evaluator import evaluate  # noqa: E402
from src.reporter import to_html, to_json, to_markdown  # noqa: E402
from src.runner import run_case  # noqa: E402


def _write(tmp_path, name, code):
    path = tmp_path / name
    path.write_text(code, encoding="utf-8")
    return path


def test_correct_solution_passes_all():
    result = evaluate(CORRECT, SPEC)
    assert result["verdict"] == "Pass"
    assert result["score_percent"] == 100.0
    assert result["passed"] == 6 and result["total"] == 6
    assert all(r["status"] == "pass" for r in result["results"])


def test_buggy_solution_fails_with_diff():
    result = evaluate(BUGGY, SPEC)
    # 3/6 pass (50.0%) -> Partial: the bug shows whenever the max is the
    # last element, which is true for 3 of the 6 cases.
    assert result["verdict"] == "Partial"
    assert result["score_percent"] == 50.0
    failed = [r for r in result["results"] if r["status"] == "wrong_output"]
    # The off-by-one bug only shows when the max is the last element.
    assert {r["name"] for r in failed} == {
        "max_in_middle", "max_at_end", "max_at_end_big"}
    for r in failed:
        assert "expected" in r["diff"] and "actual" in r["diff"]
        assert r["expected"] != r["actual"]


def test_exception_solution_classified_correctly(tmp_path):
    bad = _write(tmp_path, "boom.py",
                 "def find_max(numbers):\n    return numbers[0] / 0\n")
    result = evaluate(bad, SPEC)
    assert result["verdict"] == "Fail"
    assert all(r["status"] == "exception"
               for r in result["results"] if r["input"] != {"numbers": []})
    assert any("ZeroDivisionError" in (r["error"] or "")
               for r in result["results"])


def test_timeout_handling(tmp_path):
    slow = _write(tmp_path, "slow.py",
                  "import time\n\ndef find_max(numbers):\n"
                  "    time.sleep(30)\n    return 1\n")
    outcome = run_case(slow, "find_max",
                       {"name": "t", "input": {"numbers": [1]}, "expected": 1},
                       timeout=1.0)
    assert outcome["status"] == "timeout"
    assert "Timed out" in outcome["error"]


def test_report_generation(tmp_path):
    result = evaluate(BUGGY, SPEC)
    md = to_markdown(result)
    assert "## Per-Test Results" in md
    assert "WRONG OUTPUT" in md
    assert "```diff" in md  # visible per-test diff
    data = json.loads(to_json(result))
    assert data["verdict"] == "Partial" and data["passed"] == 3
    html_doc = to_html(result)
    assert "<table>" in html_doc and "max_at_end" in html_doc


def test_static_analysis_flags_off_by_one():
    analysis = analyse_solution(BUGGY, "find_max")
    assert analysis["parse_error"] is None
    assert any("off-by-one" in w for w in analysis["warnings"])
    clean = analyse_solution(CORRECT, "find_max")
    assert not any("off-by-one" in w for w in clean["warnings"])


def test_missing_return_flagged(tmp_path):
    no_return = _write(tmp_path, "noreturn.py",
                       "def find_max(numbers):\n    largest = numbers[0]\n")
    analysis = analyse_solution(no_return, "find_max")
    assert any("no 'return" in w for w in analysis["warnings"])


def test_missing_function_is_a_parse_error(tmp_path):
    other = _write(tmp_path, "other.py", "def something_else(x):\n    return x\n")
    analysis = analyse_solution(other, "find_max")
    assert analysis["parse_error"] is not None


def test_cli_evaluates_both_samples():
    for solution, expected_exit in ((CORRECT, 0), (BUGGY, 1)):
        proc = subprocess.run(
            [sys.executable, "-m", "src.cli", "evaluate", str(solution),
             "--tests", str(SPEC), "--format", "json",
             "--output", "/tmp/cli_test_report.json"],
            cwd=str(ROOT), capture_output=True, text=True)
        assert proc.returncode == expected_exit, proc.stdout + proc.stderr
        assert "Score:" in proc.stdout


def test_cli_pytest_mode(tmp_path):
    test_file = tmp_path / "test_sample.py"
    test_file.write_text("def test_add():\n    assert 1 + 1 == 2\n",
                         encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "src.cli", "evaluate", "unused.py",
         "--pytest", str(test_file)],
        cwd=str(ROOT), capture_output=True, text=True)
    assert proc.returncode == 0
    assert "1/1 passed" in proc.stdout
