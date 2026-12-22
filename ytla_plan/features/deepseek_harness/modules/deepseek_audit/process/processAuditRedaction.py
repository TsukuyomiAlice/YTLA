# coding=utf-8
"""Secret redaction helpers for DeepSeek Audit.

The audit module records complete prompts, reasoning, tool arguments/results,
and errors. Only API keys are redacted; ordinary content is preserved.
"""

import json
import os
import re
from pathlib import Path

_KEY_ASSIGNMENT_PATTERN = re.compile(
    r'(?i)\b(DEEPSEEK_API_KEY(?:_\d+)?|[A-Z0-9_]*API_KEY|HARNESS_[A-Z0-9_]*KEY)'
    r'\s*([=:])\s*(["\']?)([^\s"\',}\]]+)'
)
_SK_PATTERN = re.compile(r'\bsk-[A-Za-z0-9_-]{6,}\b')
_BEARER_PATTERN = re.compile(r'(?i)(Authorization\s*:\s*Bearer\s+)(\S+)')
_KEY_FILE_PATTERN = re.compile(
    r'^\s*(DEEPSEEK_API_KEY(?:_\d+)?)\s*=\s*["\']([^"\']+)["\']',
    re.MULTILINE,
)


def _project_root() -> Path:
    # processAuditRedaction.py -> process -> deepseek_audit -> modules ->
    # deepseek_harness -> features -> ytla_plan -> project root.
    try:
        return Path(__file__).resolve().parents[6]
    except IndexError:
        return Path.cwd()


def load_api_key_literals() -> list[str]:
    """Read configured API key values from ytla_ai/deepseek/api_key.py and env."""
    values: set[str] = set()
    key_file = _project_root() / 'ytla_ai' / 'deepseek' / 'api_key.py'
    try:
        if key_file.is_file():
            text = key_file.read_text(encoding='utf-8', errors='replace')
            for match in _KEY_FILE_PATTERN.finditer(text):
                value = match.group(2).strip()
                if len(value) >= 6:
                    values.add(value)
    except OSError:
        pass
    for name in (
        'DEEPSEEK_API_KEY',
        'DEEPSEEK_API_KEY_1',
        'HARNESS_DSH_API_KEY',
    ):
        value = os.environ.get(name)
        if isinstance(value, str) and len(value.strip()) >= 6:
            values.add(value.strip())
    return sorted(values, key=len, reverse=True)


def redact_text(value, key_literals: list[str] | None = None) -> str:
    if value is None:
        return ''
    text = value if isinstance(value, str) else str(value)
    literals = load_api_key_literals() if key_literals is None else key_literals
    for literal in literals:
        if literal:
            text = text.replace(literal, '***')
    text = _KEY_ASSIGNMENT_PATTERN.sub(lambda m: f'{m.group(1)}{m.group(2)}***', text)
    text = _BEARER_PATTERN.sub(lambda m: f'{m.group(1)}***', text)
    text = _SK_PATTERN.sub('***', text)
    return text


def redact_value(value, key_literals: list[str] | None = None, depth: int = 0):
    if depth > 16:
        return redact_text(str(value), key_literals)
    if isinstance(value, str):
        return redact_text(value, key_literals)
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {
            (redact_text(key, key_literals) if isinstance(key, str) else key):
                redact_value(item, key_literals, depth + 1)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact_value(item, key_literals, depth + 1) for item in value]
    return redact_text(str(value), key_literals)


def redacted_json(value, key_literals: list[str] | None = None) -> str:
    safe = redact_value(value, key_literals)
    return json.dumps(safe, ensure_ascii=False, default=str)
