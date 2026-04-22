"""
rag.py — Session memory functions.

Responsibilities
────────────────
• Persist session memory so past research survives across app restarts.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

# ── Session memory (persistent JSON file) ─────────────────────────────────────
_MEMORY_FILE = Path("session_memory.json")


def load_session_memory() -> list[dict]:
    """Return list of past research sessions stored on disk."""
    if _MEMORY_FILE.exists():
        try:
            return json.loads(_MEMORY_FILE.read_text())
        except json.JSONDecodeError:
            return []
    return []


def save_session_memory(topic: str, report: str, feedback: str, sources: list[str]) -> None:
    """Append the current research session to the persistent memory file."""
    sessions = load_session_memory()
    sessions.append({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "topic": topic,
        "report_preview": report[:500],   # store preview to keep file light
        "feedback": feedback,
        "sources": sources,
    })
    # keep last 50 sessions
    _MEMORY_FILE.write_text(json.dumps(sessions[-50:], indent=2))