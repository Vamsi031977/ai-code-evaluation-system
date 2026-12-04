"""Load test specifications from JSON or YAML files.

Test spec format (JSON example)::

    {
      "task": "Return the largest number in a list.",
      "function": "find_max",
      "cases": [
        {"name": "simple", "input": {"numbers": [3, 1, 4]}, "expected": 4},
        {"name": "single arg", "input": [[1, 2, 3]], "expected": 3}
      ]
    }

``input`` may be:
- a dict  -> passed as keyword arguments, e.g. ``find_max(numbers=[...])``
- a list  -> passed as positional arguments, e.g. ``find_max([1, 2])``
- anything else -> passed as a single positional argument.
"""

from __future__ import annotations

import json
from pathlib import Path


def load_test_spec(path: str | Path) -> dict:
    """Load a test spec from a JSON or YAML file and return it as a dict."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Test spec not found: {path}")
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError as exc:  # pragma: no cover - yaml is in requirements
            raise ImportError("PyYAML is required to load .yaml test specs") from exc
        spec = yaml.safe_load(text)
    else:
        spec = json.loads(text)
    return _normalise(spec, path)


def _normalise(spec: dict, path: Path) -> dict:
    if not isinstance(spec, dict):
        raise ValueError(f"Test spec {path} must be a JSON/YAML object")
    cases = spec.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"Test spec {path} must contain a non-empty 'cases' list")
    for i, case in enumerate(cases):
        if not isinstance(case, dict) or "expected" not in case or "input" not in case:
            raise ValueError(f"Case {i} in {path} needs 'input' and 'expected'")
        case.setdefault("name", f"case_{i + 1}")
    spec.setdefault("function", "solve")
    spec.setdefault("task", "No task description given.")
    return spec
