"""Optional LLM judge (OpenAI API).

Used ONLY when the ``OPENAI_API_KEY`` environment variable is set.
No key is ever hardcoded. If no key is set -- or the request fails --
this returns ``None`` and execution-based scoring still works fully.
"""

from __future__ import annotations

import os

import requests


def assess_with_llm(code: str, summary: str) -> str | None:
    """Ask an LLM for a short qualitative assessment. Returns None if unavailable."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system",
                     "content": "You are a code reviewer. Give a short (max 5 lines) "
                                "qualitative assessment of the code: correctness, "
                                "readability, and one concrete improvement."},
                    {"role": "user",
                     "content": f"Evaluation summary:\n{summary}\n\nCode:\n{code}"},
                ],
                "max_tokens": 250,
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None
