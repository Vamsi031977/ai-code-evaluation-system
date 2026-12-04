"""Run untrusted candidate code safely in a subprocess.

The candidate solution is NEVER imported or eval'd in the main process.
Each test case is executed in a fresh ``python`` subprocess with a
timeout, a clean environment (no network credentials are passed through),
and stdout/stderr captured. A timeout kills the subprocess.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

# Harness executed inside the subprocess. It loads the candidate module,
# calls the requested function with the given arguments, and prints the
# result (or the error) as one JSON object on stdout.
_HARNESS = textwrap.dedent(
    """
    import importlib.util, json, sys, traceback

    spec_path, solution_path, function_name = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(spec_path, encoding="utf-8") as f:
        payload = json.load(f)

    try:
        spec = importlib.util.spec_from_file_location("candidate_solution", solution_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        func = getattr(module, function_name)
        args = payload["args"]
        kwargs = payload["kwargs"]
        result = func(*args, **kwargs)
        print(json.dumps({"result": result, "error": None}, default=repr))
    except Exception:
        print(json.dumps({"result": None, "error": traceback.format_exc()}, default=repr))
    """
)


def run_case(
    solution_path: str | Path,
    function_name: str,
    case: dict,
    timeout: float = 5.0,
) -> dict:
    """Run one test case in a subprocess.

    Returns a dict with keys: ``status`` (``pass``/``wrong_output``/
    ``exception``/``timeout``/``no_output``), ``actual``, ``error``,
    ``stdout``, ``stderr`` and ``duration_s``.
    """
    solution_path = Path(solution_path)
    if not solution_path.exists():
        raise FileNotFoundError(f"Solution not found: {solution_path}")

    # Normalise the case input into positional / keyword arguments.
    raw = case["input"]
    if isinstance(raw, dict):
        args, kwargs = [], raw
    elif isinstance(raw, list):
        args, kwargs = raw, {}
    else:
        args, kwargs = [raw], {}

    result: dict = {
        "status": "no_output",
        "actual": None,
        "error": None,
        "stdout": "",
        "stderr": "",
        "duration_s": 0.0,
    }

    with tempfile.TemporaryDirectory(prefix="code_eval_") as tmp:
        tmp_path = Path(tmp)
        payload_path = tmp_path / "payload.json"
        payload_path.write_text(
            json.dumps({"args": args, "kwargs": kwargs}, default=repr),
            encoding="utf-8",
        )
        harness_path = tmp_path / "_harness.py"
        harness_path.write_text(_HARNESS, encoding="utf-8")
        # Copy the solution next to the harness so relative imports work
        # the same way, and keep the original path out of sys.path.
        copied = tmp_path / "candidate_solution.py"
        shutil.copyfile(solution_path, copied)

        env = dict(os.environ)
        # Do not leak network credentials into the sandboxed process.
        for key in ("OPENAI_API_KEY", "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN"):
            env.pop(key, None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        try:
            proc = subprocess.run(
                [sys.executable, str(harness_path), str(payload_path),
                 str(copied), function_name],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(tmp_path),
                env=env,
            )
        except subprocess.TimeoutExpired:
            result["status"] = "timeout"
            result["error"] = f"Timed out after {timeout}s"
            result["duration_s"] = timeout
            return result

        result["stdout"] = proc.stdout
        result["stderr"] = proc.stderr
        # The harness prints exactly one JSON line; anything else is noise.
        try:
            outcome = json.loads(proc.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError):
            result["status"] = "no_output"
            result["error"] = "Candidate produced no parseable output"
            return result

        if outcome.get("error"):
            result["status"] = "exception"
            result["error"] = outcome["error"]
            return result

        result["actual"] = outcome.get("result")
        result["status"] = (
            "pass" if result["actual"] == case["expected"] else "wrong_output"
        )
        return result
