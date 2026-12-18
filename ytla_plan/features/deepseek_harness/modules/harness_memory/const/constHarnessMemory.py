# coding=utf-8
"""File locations and limits for the Harness memory handoff area."""

from pathlib import Path

MEMORY_ROOT = Path(__file__).resolve().parents[1] / "dataset"
HANDOFF_DIR = MEMORY_ROOT / "handoff"
HANDOFF_FILE = HANDOFF_DIR / "HANDOFF.md"
HISTORY_DIR = HANDOFF_DIR / "history"
PROTOCOL_FILE = MEMORY_ROOT / "MEMORY_PROTOCOL.md"

MAX_CONTENT_CHARS = 200_000
