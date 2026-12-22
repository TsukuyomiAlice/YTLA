# coding=utf-8
"""Incrementally import project-workspace DSH sessions into DeepSeek Audit."""

import argparse
import json
import sys
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
BACKEND_ROOT = SCRIPT_PATH.parents[5]
PROJECT_ROOT = SCRIPT_PATH.parents[6]
for root in (str(BACKEND_ROOT), str(PROJECT_ROOT)):
    if root not in sys.path:
        sys.path.insert(0, root)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from features.deepseek_harness.modules.deepseek_audit.process import (
    processDeepseekAudit as audit,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Import DSH session logs under this project workspace into DeepSeek Audit',
    )
    parser.add_argument('--force', action='store_true', help='re-import all sessions')
    parser.add_argument('--session-file', help='import one specific session file')
    args = parser.parse_args()
    summary = audit.sync_sessions(
        force=args.force,
        session_file=args.session_file,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary.get('errors', 0) == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
