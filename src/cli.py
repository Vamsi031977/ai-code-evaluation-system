"""Command-line interface for the AI-Generated Code Evaluation System.

Usage:
    python -m src.cli evaluate examples/correct_solution.py \
        --tests examples/sample_tests.json --format md --output report.md

    python -m src.cli evaluate solution.py --tests tests.json --format all
    python -m src.cli evaluate solution.py --tests tests.json --git  # record commit
    python -m src.cli evaluate solution.py --pytest tests/test_solution.py
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from .evaluator import evaluate
from .git_utils import get_commit_hash, read_file_at_commit
from .llm_judge import assess_with_llm
from .reporter import write_reports

_STATUS_LABEL = {
    "pass": "PASS",
    "wrong_output": "WRONG OUTPUT",
    "exception": "EXCEPTION",
    "timeout": "TIMEOUT",
    "no_output": "NO OUTPUT",
}


def _print_table(result: dict) -> None:
    print(f"\nTask: {result['task']}")
    print(f"Solution: {result['solution']}")
    if result["git_commit"]:
        print(f"Git commit: {result['git_commit']}")
    print(f"Verdict: {result['verdict']}  |  Score: {result['score_percent']}% "
          f"({result['pass_rate']} passed)")
    print(f"\n{'Test':<22} {'Expected':<12} {'Actual':<12} Status")
    print("-" * 64)
    for r in result["results"]:
        print(f"{r['name']:<22} {str(r['expected']):<12} {str(r['actual']):<12} "
              f"{_STATUS_LABEL[r['status']]}")
        if r["diff"]:
            print(r["diff"])
        if r["error"]:
            print("  error:", r["error"].strip().splitlines()[-1][:200])
    for w in result["static_analysis"]["warnings"]:
        print(f"  [static check] {w}")
    if result["static_analysis"]["parse_error"]:
        print(f"  [parse error] {result['static_analysis']['parse_error']}")
    if result.get("llm_assessment"):
        print(f"\nLLM assessment:\n{result['llm_assessment']}")
    else:
        print("\nLLM assessment: skipped (no OPENAI_API_KEY set; "
              "execution-based scoring used).")


def _run_pytest_mode(test_file: str) -> int:
    """Run a pytest file and report its pass/fail counts. Returns exit code."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", test_file, "-q"],
        capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)
    match = re.search(r"(\d+) passed(?:, (\d+) failed)?", proc.stdout)
    if match:
        passed = int(match.group(1))
        failed = int(match.group(2) or 0)
        total = passed + failed
        score = round(100.0 * passed / total, 1) if total else 0.0
        verdict = "Pass" if score == 100 else ("Partial" if score >= 50 else "Fail")
        print(f"\nPytest mode: {passed}/{total} passed, score {score}%, "
              f"verdict {verdict}")
    else:
        print("\nPytest mode: could not parse a pass/fail summary.")
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ai-code-evaluation-system",
        description="Evaluate AI-generated Python code against test cases.")
    sub = parser.add_subparsers(dest="command", required=True)

    ev = sub.add_parser("evaluate", help="Evaluate a solution file.")
    ev.add_argument("solution", help="Path to the Python solution file.")
    ev.add_argument("--tests", help="Path to a JSON/YAML test spec.")
    ev.add_argument("--pytest", metavar="TEST_FILE",
                    help="Run a pytest file instead of a JSON/YAML spec.")
    ev.add_argument("--timeout", type=float, default=5.0,
                    help="Per-test timeout in seconds (default 5).")
    ev.add_argument("--format", choices=["md", "json", "html", "all"],
                    default="md", help="Report format (default md).")
    ev.add_argument("--output", default="report.md",
                    help="Report output path (default report.md).")
    ev.add_argument("--git", action="store_true",
                    help="Record the git commit hash in the report.")
    ev.add_argument("--git-commit", metavar="COMMIT",
                    help="Evaluate the solution file as it was at this git commit.")
    ev.add_argument("--llm", action="store_true",
                    help="Ask the LLM judge for a qualitative assessment "
                         "(needs OPENAI_API_KEY).")

    args = parser.parse_args(argv)

    if args.command == "evaluate":
        if args.pytest:
            return _run_pytest_mode(args.pytest)
        if not args.tests:
            parser.error("evaluate needs --tests or --pytest")

        solution = Path(args.solution)
        if args.git_commit:
            # Read the file as it was at that commit into a temp file.
            import tempfile
            content = read_file_at_commit(
                solution.parent, args.git_commit, solution.name)
            tmp = tempfile.NamedTemporaryFile(
                "w", suffix=".py", delete=False, encoding="utf-8")
            tmp.write(content)
            tmp.close()
            solution = Path(tmp.name)
            print(f"Evaluating {args.solution} at commit {args.git_commit}")

        result = evaluate(solution, args.tests, timeout=args.timeout)
        if not args.git:
            result["git_commit"] = get_commit_hash(Path(args.solution).parent)
        if args.llm:
            code = Path(args.solution).read_text(encoding="utf-8")
            summary = (f"Score {result['score_percent']}% "
                       f"({result['pass_rate']}), verdict {result['verdict']}.")
            result["llm_assessment"] = assess_with_llm(code, summary)
            if not result["llm_assessment"]:
                print("LLM judge unavailable (no key or request failed).")

        _print_table(result)
        written = write_reports(result, args.output, args.format)
        for path in written:
            print(f"Report written: {path}")
        return 0 if result["verdict"] == "Pass" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
