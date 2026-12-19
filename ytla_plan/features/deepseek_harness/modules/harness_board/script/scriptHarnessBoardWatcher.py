# coding=utf-8
"""Automatic Harness Board watcher.

The watcher is a deterministic event consumer. It reads the board's change
feed, decides whether a human update should produce a read-only reply or an
executed task, runs DSH headless for the thinking, and writes the result back
through the normal board API.

Permission model:

* ordinary human updates -> DSH headless in read-only mode, reply only;
* human moves the card into the approval lane (default: "doing") -> DSH
  headless in workspace-write mode, execute the task.

The actual DSH process is deliberately kept separate from the watcher. This
script can be stopped and restarted without losing the board and the session is
always reconstructed from HANDOFF.md + the board item.
"""

import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from datetime import datetime, timezone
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

import ytla_plan.config as ytla_config
from features.deepseek_harness.modules.harness_board.const import constHarnessBoard as board_const

LOGGER = logging.getLogger('harness_board_watcher')

DEFAULT_API_BASE = 'http://127.0.0.1:5000'
DEFAULT_DSH_CLI = r'D:\DSH\resources\runtime\cli\bin\dsh.cmd'
DEFAULT_INTERVAL = 2.0
MAX_BATCH = 100
MAX_BOARD_MESSAGE = 19000
DEFAULT_REPLY_TIMEOUT = 300
DEFAULT_EXECUTE_TIMEOUT = 1800


class WatcherConfigError(RuntimeError):
    """The watcher cannot start with the current environment."""


class BoardApiError(RuntimeError):
    """A board API request failed."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class DshError(RuntimeError):
    """A DSH headless invocation failed."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def setup_logging(log_path: Path) -> None:
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False
    for handler in list(LOGGER.handlers):
        LOGGER.removeHandler(handler)

    formatter = logging.Formatter(
        '%(asctime)s %(levelname)s %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    LOGGER.addHandler(stream_handler)

    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding='utf-8')
        file_handler.setFormatter(formatter)
        LOGGER.addHandler(file_handler)
    except OSError as exc:
        LOGGER.warning('无法写入日志文件 %s：%s', log_path, exc)


def _read_dotenv_value(path: Path, key: str) -> str | None:
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return None
    pattern = re.compile(rf'^\s*(?:export\s+)?{re.escape(key)}\s*=\s*(.*)$')
    for line in text.splitlines():
        match = pattern.match(line)
        if match:
            value = match.group(1).strip().strip('"').strip("'")
            return value or None
    return None


def resolve_api_key() -> tuple[str | None, str]:
    value = os.environ.get('DEEPSEEK_API_KEY')
    if value:
        return value, 'environment'
    dotenv_value = _read_dotenv_value(PROJECT_ROOT / '.env', 'DEEPSEEK_API_KEY')
    if dotenv_value:
        return dotenv_value, '.env'
    try:
        from ytla_ai.deepseek import api_key as ytla_api_key
        fallback = getattr(ytla_api_key, 'DEEPSEEK_API_KEY_1', None)
        if isinstance(fallback, str) and fallback.strip():
            return fallback.strip(), 'ytla_ai/deepseek/api_key.py'
    except Exception:
        pass
    return None, 'missing'


def resolve_dsh_cli(argument: str | None) -> Path:
    candidates = [
        argument,
        os.environ.get('HARNESS_DSH_CLI'),
        os.environ.get('DSH_CLI'),
        shutil.which('dsh'),
        DEFAULT_DSH_CLI,
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    raise WatcherConfigError(
        '找不到 DSH CLI。设置 HARNESS_DSH_CLI，或确认已安装 DeepSeek Harness。'
    )


class BoardApi:
    def __init__(self, base_url: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    def _request(self, path: str, method: str = 'GET', payload: dict | None = None):
        data = None
        headers = {'Accept': 'application/json'}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode('utf-8')
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode('utf-8', errors='replace')
            try:
                decoded = json.loads(raw)
                message = decoded.get('message') or decoded.get('error') or raw
            except ValueError:
                message = raw
            raise BoardApiError(f'HTTP {exc.code}: {message}', exc.code)
        except urllib.error.URLError as exc:
            raise BoardApiError(f'无法连接看板 API：{exc.reason}')

        try:
            decoded = json.loads(body)
        except ValueError:
            raise BoardApiError('看板 API 返回了非 JSON 响应')

        if not isinstance(decoded, dict):
            raise BoardApiError('看板 API 返回格式异常')
        if decoded.get('success') is False:
            raise BoardApiError(decoded.get('message') or decoded.get('error') or '看板 API 返回失败')
        return decoded

    def events(self, after: int, limit: int) -> dict:
        query = urllib.parse.urlencode({'after': after, 'limit': limit})
        return self._request(f'/harness_board/agent/events?{query}')['data']

    def item(self, item_id: int) -> dict:
        return self._request(f'/harness_board/items/{item_id}')['data']['item']

    def respond(self, item_id: int, message: str, status: str) -> dict:
        return self._request(
            '/harness_board/agent/respond',
            method='POST',
            payload={'item_id': item_id, 'message': message, 'status': status},
        )['data']


class WatcherState:
    def __init__(self, path: Path, dry_run: bool = False):
        self.path = path
        self.dry_run = dry_run
        self.data: dict = {}

    def load(self) -> dict:
        if self.path.is_file():
            try:
                raw = json.loads(self.path.read_text(encoding='utf-8'))
                if isinstance(raw, dict):
                    self.data = raw
            except (OSError, ValueError) as exc:
                LOGGER.warning('状态文件无法读取，将重新初始化：%s', exc)
        return self.data

    def save(self) -> None:
        if self.dry_run:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data['updated_at'] = now_iso()
        temporary = self.path.with_suffix(self.path.suffix + '.tmp')
        temporary.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        os.replace(temporary, self.path)


class SingleInstanceLock:
    def __init__(self, path: Path):
        self.path = path
        self.handle = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, 'a+', encoding='utf-8')
        self.handle.seek(0)
        self.handle.truncate()
        self.handle.write(str(os.getpid()))
        self.handle.flush()
        self.handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.handle.close()
            self.handle = None
            raise WatcherConfigError('已经有一个 Watcher 在运行。')
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.handle:
            try:
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            finally:
                self.handle.close()
                self.handle = None


def run_dsh(
    cli: Path,
    prompt: str,
    permission_mode: str,
    api_key: str | None,
    timeout: int,
) -> str:
    env = os.environ.copy()
    env['DSH_PERMISSION_MODE'] = permission_mode
    if api_key:
        env['DEEPSEEK_API_KEY'] = api_key

    command = [str(cli), '--profile', 'headless']
    LOGGER.info('启动 DSH headless：mode=%s item_prompt_chars=%s', permission_mode, len(prompt))
    try:
        completed = subprocess.run(
            command,
            cwd=str(PROJECT_ROOT),
            env=env,
            input=prompt,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stderr = (exc.stderr or '') if isinstance(exc.stderr, str) else ''
        raise DshError(f'DSH headless 超时（{timeout}s）{stderr[-1000:]}')
    except OSError as exc:
        raise DshError(f'无法启动 DSH headless：{exc}')

    if completed.returncode != 0:
        stderr = (completed.stderr or '').strip()
        raise DshError(
            f'DSH headless 退出码 {completed.returncode}：{stderr[-2000:]}'
        )

    final_answer = (completed.stdout or '').strip()
    if not final_answer:
        raise DshError('DSH headless 没有返回最终文本')
    return final_answer


def _json_block(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def _read_order_block() -> str:
    return '''
Read these files before answering:
- AGENTS.md
- ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/HANDOFF.md
- ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/MEMORY_PROTOCOL.md
- ytla_plan/features/deepseek_harness/modules/harness_board/dataset/agent_protocol.md
- ytla_plan/features/deepseek_harness/modules/harness_board/dataset/watcher_protocol.md
'''.strip()


def build_reply_prompt(item: dict, events: list[dict]) -> str:
    return f'''You are DeepSeek Harness, the automatic worker for the YTLA Harness Board.

This is an automatic READ-ONLY reply phase. A human changed a board card. Your job is to read the relevant code, understand the change, and produce the board reply that the watcher will post as deepseek_harness.

{_read_order_block()}

The triggering human update(s), in event order:
{_json_block(events)}

Current card (including comments):
{_json_block(item)}

Rules for this phase:
- Read the relevant source code before replying. Do not guess about code you have not inspected.
- This phase is read-only. Do not create, edit, delete, move, or commit files. Do not update HANDOFF.md.
- Do not call any board write API or board CLI. The watcher will post your final answer and move the card.
- Do not implement the request yet. Analyze it and reply first.
- Answer the latest human update, using the current card's full conversation as context.
- Use the same language as the human's latest update. Be concrete and concise, and ask specific questions if needed.
- Do not wrap the whole answer in a Markdown code fence. Return only the reply text for the board comment.
- The board author remains deepseek_harness. The watcher will preserve "done" if the card is already done; otherwise it will set review.
'''


def build_execute_prompt(item: dict, events: list[dict]) -> str:
    return f'''You are DeepSeek Harness, the automatic worker for the YTLA Harness Board.

This is an automatic EXECUTION phase. The human explicitly granted permission by moving this card into the approval lane (`{board_const.WATCHER_APPROVAL_STATUS}`). A reply/analysis phase may already have happened; now implement the approved task.

{_read_order_block()}

The approval/triggering update(s):
{_json_block(events)}

Current card (including comments):
{_json_block(item)}

Rules for this phase:
- Read the relevant code first, then implement only what this card asks for.
- You may create or modify files under the project workspace {PROJECT_ROOT}.
- Do not commit, push, create branches, rewrite history, or change git remotes.
- Do not edit files outside the workspace. Do not change the board through the board API or CLI; the watcher will post your summary.
- Do not start unrelated work. If the task is ambiguous or blocked, stop and report the blocker instead of guessing.
- Run relevant tests when feasible and include the result in your summary.
- If meaningful project state changed, update HANDOFF.md following MEMORY_PROTOCOL.md. Keep it concise.
- End with a concise summary for the board comment: what changed, what was tested, and any remaining issues or decisions.
'''


def action_for_events(events: list[dict]) -> str:
    moves = [
        event for event in events
        if event.get('event_type') == 'item_moved'
        and event.get('actor') == 'human'
    ]
    if moves:
        latest_move = moves[-1]
        detail = latest_move.get('detail') or {}
        if detail.get('to_status') == board_const.WATCHER_APPROVAL_STATUS:
            return 'execute'
    return 'reply'


def response_status(item: dict) -> str:
    return 'done' if item.get('status') == 'done' else 'review'


def error_message(prefix: str, error: Exception) -> str:
    text = str(error).replace('\r', ' ').strip()
    if len(text) > 1200:
        text = text[:1200] + '...'
    return f'{prefix}：{text}\n\n可以重新更新这张卡来再触发一次；详细情况见 watcher.log。'


def handle_item(
    api: BoardApi,
    dsh_cli: Path,
    api_key: str | None,
    item_id: int,
    events: list[dict],
    reply_timeout: int,
    execute_timeout: int,
    dry_run: bool,
) -> None:
    try:
        item = api.item(item_id)
    except BoardApiError as exc:
        if exc.status == 404:
            LOGGER.warning('事件引用的看板条目不存在，跳过：item=%s', item_id)
            return
        raise

    action = action_for_events(events)
    LOGGER.info(
        '处理看板条目 #%s，动作=%s，触发事件=%s',
        item_id,
        action,
        [event.get('event_id') for event in events],
    )

    if dry_run:
        LOGGER.info('dry-run：不会调用 DSH，也不会写回看板（item #%s, action=%s）', item_id, action)
        return

    prompt = (
        build_execute_prompt(item, events)
        if action == 'execute'
        else build_reply_prompt(item, events)
    )
    permission_mode = (
        'workspace-write'
        if action == 'execute'
        else 'read-only'
    )
    timeout = execute_timeout if action == 'execute' else reply_timeout

    try:
        final_answer = run_dsh(
            dsh_cli,
            prompt,
            permission_mode=permission_mode,
            api_key=api_key,
            timeout=timeout,
        )
    except DshError as exc:
        LOGGER.error('DSH headless 处理失败 item=%s action=%s：%s', item_id, action, exc)
        try:
            fresh = api.item(item_id)
            api.respond(
                item_id,
                error_message(
                    '自动执行失败' if action == 'execute' else '自动回应失败',
                    exc,
                ),
                response_status(fresh),
            )
        except Exception as post_exc:
            LOGGER.error('失败信息也无法写回看板：%s', post_exc)
            raise
        return

    if len(final_answer) > MAX_BOARD_MESSAGE:
        final_answer = final_answer[:MAX_BOARD_MESSAGE] + '\n\n[内容已截断]'

    fresh = api.item(item_id)
    api.respond(item_id, final_answer, response_status(fresh))
    LOGGER.info(
        '已写回看板 item=%s action=%s answer_chars=%s',
        item_id,
        action,
        len(final_answer),
    )


def process_once(
    api: BoardApi,
    state: WatcherState,
    dsh_cli: Path,
    api_key: str | None,
    max_batch: int,
    reply_timeout: int,
    execute_timeout: int,
    dry_run: bool,
) -> bool:
    after = int(state.data.get('last_event_id') or 0)
    feed = api.events(after, max_batch)
    events = feed.get('events') or []
    latest = feed.get('latest_event_id')

    if not events:
        return False

    human_groups: 'OrderedDict[int, list[dict]]' = OrderedDict()
    for event in events:
        if event.get('actor') != 'human':
            continue
        human_groups.setdefault(int(event['item_id']), []).append(event)

    for item_id, group in human_groups.items():
        handle_item(
            api,
            dsh_cli,
            api_key,
            item_id,
            group,
            reply_timeout,
            execute_timeout,
            dry_run,
        )

    next_cursor = int(feed.get('cursor') or after)
    state.data['last_event_id'] = next_cursor
    state.data['last_poll_at'] = now_iso()
    state.save()
    LOGGER.info(
        '事件批次完成：after=%s cursor=%s latest=%s human_items=%s',
        after,
        next_cursor,
        latest,
        len(human_groups),
    )
    return bool(feed.get('has_more'))


def initialize_cursor(
    api: BoardApi,
    state: WatcherState,
    process_backlog: bool,
    dry_run: bool,
) -> None:
    if 'last_event_id' in state.data:
        return
    if process_backlog:
        state.data['last_event_id'] = 0
        LOGGER.info('首次启动：处理已有 backlog（--process-backlog）')
    else:
        feed = api.events(0, 0)
        state.data['last_event_id'] = int(feed.get('latest_event_id') or 0)
        LOGGER.info('首次启动：从最新事件开始，跳过 backlog cursor=%s', state.data['last_event_id'])
    state.data.setdefault('created_at', now_iso())
    state.save()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Watch the Harness Board and run DeepSeek Harness for human updates',
    )
    parser.add_argument('--once', action='store_true', help='poll one batch and exit')
    parser.add_argument('--dry-run', action='store_true', help='log actions without calling DSH or writing the board')
    parser.add_argument('--process-backlog', action='store_true', help='on a first run, process existing events instead of starting at the latest')
    parser.add_argument(
        '--interval',
        type=float,
        default=float(os.environ.get('HARNESS_WATCHER_INTERVAL', DEFAULT_INTERVAL)),
        help='poll interval in seconds',
    )
    parser.add_argument(
        '--max-batch',
        type=int,
        default=int(os.environ.get('HARNESS_WATCHER_BATCH', MAX_BATCH)),
        help='maximum events fetched per poll',
    )
    parser.add_argument(
        '--api-base',
        default=os.environ.get('HARNESS_BOARD_API_BASE', DEFAULT_API_BASE),
        help='Harness Board API base URL',
    )
    parser.add_argument('--state-dir', help='directory for watcher state, lock, and logs')
    parser.add_argument('--dsh-cli', help='path to the DSH CLI')
    parser.add_argument('--reply-timeout', type=int, default=DEFAULT_REPLY_TIMEOUT)
    parser.add_argument('--execute-timeout', type=int, default=DEFAULT_EXECUTE_TIMEOUT)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    state_dir = (
        Path(args.state_dir)
        if args.state_dir
        else Path(ytla_config.DATA_SOURCE_PATH) / 'deepseek_harness' / 'harness_board'
    )
    state_dir = state_dir.resolve()
    state_dir.mkdir(parents=True, exist_ok=True)
    setup_logging(state_dir / 'watcher.log')

    try:
        dsh_cli = resolve_dsh_cli(args.dsh_cli)
    except WatcherConfigError as exc:
        LOGGER.error('%s', exc)
        return 1
    api_key, key_source = resolve_api_key()
    if not api_key and not (PROJECT_ROOT / '.env').is_file():
        LOGGER.error(
            '找不到 DEEPSEEK_API_KEY，也没有项目根目录 .env。'
            '请设置环境变量，或在 .env 中提供 key。'
        )
        return 1

    api = BoardApi(args.api_base)
    state = WatcherState(state_dir / 'watcher_state.json', dry_run=args.dry_run)
    state.load()

    LOGGER.info('Harness Board Watcher 启动')
    LOGGER.info('API=%s, DSH=%s, state=%s, key_source=%s', args.api_base, dsh_cli, state_dir, key_source)
    LOGGER.info('模式：普通人类事件=只读回应；移入 %s=批准执行', board_const.WATCHER_APPROVAL_STATUS)

    try:
        with SingleInstanceLock(state_dir / 'watcher.lock'):
            while True:
                try:
                    initialize_cursor(api, state, args.process_backlog, args.dry_run)
                    has_more = process_once(
                        api,
                        state,
                        dsh_cli,
                        api_key,
                        args.max_batch,
                        args.reply_timeout,
                        args.execute_timeout,
                        args.dry_run,
                    )
                except BoardApiError as exc:
                    LOGGER.warning('看板 API 不可用：%s', exc)
                    if args.once:
                        return 2
                    time.sleep(args.interval)
                    continue
                except Exception as exc:
                    LOGGER.exception('Watcher 处理失败：%s', exc)
                    if args.once:
                        return 1
                    time.sleep(args.interval)
                    continue

                if args.once:
                    return 0
                if not has_more:
                    time.sleep(args.interval)
    except KeyboardInterrupt:
        LOGGER.info('Watcher 已停止')
        return 0
    except WatcherConfigError as exc:
        LOGGER.error('%s', exc)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
