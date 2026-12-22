# coding=utf-8
"""Local self-service CLI for DeepSeek's Harness Board.

The CLI calls the same process layer as the HTTP API and therefore uses the
same global SQLite database. It is intentionally dependency-free.

Run it with the project's Python environment from the repository root, for
example:

    python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py brief
"""

import argparse
import json
import os
import sys
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
BACKEND_ROOT = SCRIPT_PATH.parents[5]
PROJECT_ROOT = SCRIPT_PATH.parents[6]
for root in (str(BACKEND_ROOT), str(PROJECT_ROOT)):
    if root not in sys.path:
        sys.path.insert(0, root)

READ_ONLY_COMMANDS = {'brief', 'show', 'events', 'protocol', 'board'}


def configure_readonly_environment(argv=None):
    """Enable read-only mode automatically in read-only contexts.

    - DSH read-only phases set DSH_PERMISSION_MODE=read-only; force readonly
      so even write commands fail explicitly instead of touching the DB.
    - Pure query subcommands use a read-only SQLite connection by default so
      they work when the data folder/logs are not writable. An explicit
      YTLA_READONLY value is still respected for other commands.
    """
    if os.environ.get('DSH_PERMISSION_MODE', '').strip().lower() == 'read-only':
        os.environ['YTLA_READONLY'] = '1'
        return
    args = sys.argv[1:] if argv is None else list(argv)
    if args and args[0] in READ_ONLY_COMMANDS:
        os.environ.setdefault('YTLA_READONLY', '1')


configure_readonly_environment()

# The CLI is also an agent interface. Keep its JSON output UTF-8 even on a
# Windows console whose default code page is not UTF-8.
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from features.deepseek_harness.modules.harness_board.process import processHarnessBoard as board


def print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def read_optional_text(value, file_path, label: str) -> str:
    if file_path:
        return Path(file_path).read_text(encoding="utf-8")
    if value:
        return value
    raise SystemExit(f"{label} 不能为空；请提供 --{label} 或 --{label}-file")


def _resolve_item_id(args) -> int:
    """Accept either a positional item_id or the more explicit --id."""
    value = getattr(args, 'id_option', None)
    if value is None:
        value = getattr(args, 'item_id', None)
    if value is None:
        raise SystemExit("需要提供 item_id：位置参数或 --id")
    return value


def command_brief(_args) -> dict:
    return {'success': True, 'data': board.get_agent_brief()}


def command_show(args) -> dict:
    return {'success': True, 'data': {'item': board.get_item(_resolve_item_id(args))}}


def command_respond(args) -> dict:
    message = read_optional_text(args.message, args.message_file, 'message')
    result = board.agent_respond({
        'item_id': _resolve_item_id(args),
        'message': message,
        'status': args.status,
    })
    return {'success': True, 'data': result}


def command_idea(args) -> dict:
    body = args.body or ''
    if args.body_file:
        body = Path(args.body_file).read_text(encoding='utf-8')
    item = board.agent_idea({
        'title': args.title,
        'body': body,
        'priority': args.priority,
        'tags': args.tags or '',
    })
    return {'success': True, 'data': {'item': item}}


def command_move(args) -> dict:
    item = board.move_item(
        _resolve_item_id(args),
        {'status': args.status},
        actor='deepseek_harness',
    )
    return {'success': True, 'data': {'item': item}}


def command_events(args) -> dict:
    return {
        'success': True,
        'data': board.get_events(args.after, args.limit),
    }


def command_protocol(_args) -> dict:
    return {'success': True, 'data': board.get_protocol()}


def command_board(_args) -> dict:
    return {'success': True, 'data': board.get_board()}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='DeepSeek Harness Board self-service CLI',
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    brief = subparsers.add_parser('brief', help='Read the agent inbox and protocol summary')
    brief.set_defaults(func=command_brief)

    show = subparsers.add_parser('show', help='Show one item with comments')
    show.add_argument('item_id', nargs='?', type=int)
    show.add_argument('--id', dest='id_option', type=int)
    show.set_defaults(func=command_show)

    respond = subparsers.add_parser('respond', help='Reply to an item as deepseek_harness')
    respond.add_argument('item_id', nargs='?', type=int)
    respond.add_argument('--id', dest='id_option', type=int)
    respond.add_argument('--message')
    respond.add_argument('--message-file')
    respond.add_argument('--status', default='review',
                         choices=['inbox', 'planned', 'doing', 'review', 'done'])
    respond.set_defaults(func=command_respond)

    idea = subparsers.add_parser('idea', help='Propose an idea as deepseek_harness')
    idea.add_argument('--title', required=True)
    idea.add_argument('--body', default='')
    idea.add_argument('--body-file')
    idea.add_argument('--priority', default='medium',
                      choices=['low', 'medium', 'high', 'urgent'])
    idea.add_argument('--tags', default='')
    idea.set_defaults(func=command_idea)

    move = subparsers.add_parser('move', help='Move an item to another lane')
    move.add_argument('item_id', nargs='?', type=int)
    move.add_argument('--id', dest='id_option', type=int)
    move.add_argument('--status', required=True,
                      choices=['inbox', 'planned', 'doing', 'review', 'done'])
    move.set_defaults(func=command_move)

    events = subparsers.add_parser('events', help='Read the board change feed')
    events.add_argument('--after', type=int, default=0)
    events.add_argument('--limit', type=int, default=100)
    events.set_defaults(func=command_events)

    protocol = subparsers.add_parser('protocol', help='Print the agent protocol')
    protocol.set_defaults(func=command_protocol)

    board_parser = subparsers.add_parser('board', help='Print the full board snapshot')
    board_parser.set_defaults(func=command_board)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        print_json(args.func(args))
        return 0
    except Exception as exc:
        print_json({'success': False, 'message': str(exc)})
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
