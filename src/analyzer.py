"""Static (AST) checks for common logical mistakes in candidate code.

These checks never execute the code -- they only read its syntax tree --
so they are safe to run on untrusted input. Findings are warnings, not
verdicts: a warning explains *why* a test may have failed.
"""

from __future__ import annotations

import ast
from pathlib import Path


def analyse_solution(solution_path: str | Path, function_name: str) -> dict:
    """Return ``{"parse_error": str|None, "warnings": [str, ...]}``."""
    source = Path(solution_path).read_text(encoding="utf-8")
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {"parse_error": f"SyntaxError line {exc.lineno}: {exc.msg}",
                "warnings": []}

    func = next(
        (n for n in ast.walk(tree)
         if isinstance(n, ast.FunctionDef) and n.name == function_name),
        None,
    )
    if func is None:
        return {"parse_error": f"Function '{function_name}' not found in solution",
                "warnings": []}

    warnings: list[str] = []

    # 1. Missing return -- function can fall off the end and return None.
    if not any(isinstance(n, ast.Return) and n.value is not None
               for n in ast.walk(func)):
        warnings.append(
            f"Function '{function_name}' has no 'return <value>' statement; "
            "it may return None instead of the expected result.")

    # 2. Off-by-one: range(len(x) - 1) skips the last element.
    # 3. Early return inside a loop (often exits after the first item).
    for node in ast.walk(func):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id == "range":
            src = ast.get_source_segment(source, node) or ""
            if "len(" in src and "- 1" in src:
                warnings.append(
                    "Possible off-by-one error: 'range(len(...) - 1)' "
                    "skips the last element.")
        if isinstance(node, ast.For):
            if any(isinstance(n, ast.Return) for n in ast.walk(node)):
                warnings.append(
                    "A 'return' inside a loop may exit after the first "
                    "iteration instead of processing every item.")

    # 4. Wrong operator: assignment (=) used where comparison (==) was meant
    #    is a SyntaxError in Python, so instead flag suspicious identity
    #    checks on values (``is`` with a literal) and ``==`` on floats.
    for node in ast.walk(func):
        if isinstance(node, ast.Compare):
            for op in node.ops:
                if isinstance(op, ast.Is) and any(
                        isinstance(c, ast.Constant) and isinstance(c.value, (int, str))
                        for c in node.comparators):
                    warnings.append(
                        "Suspicious use of 'is' to compare values; use '==' "
                        "for value comparison.")

    # 5. Unused / shadowed builtin that hints at a logic slip.
    for node in ast.walk(func):
        if isinstance(node, ast.Name) and node.id in {"max", "min", "sum"} \
                and isinstance(node.ctx, ast.Store):
            warnings.append(
                f"Local variable shadows the builtin '{node.id}'; "
                "calls to it later in the function will fail or misbehave.")

    return {"parse_error": None, "warnings": warnings}
