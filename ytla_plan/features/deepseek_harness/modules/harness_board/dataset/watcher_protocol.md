# Harness Board Watcher Protocol

## 1. What it is

`scriptHarnessBoardWatcher.py` is a separate long-running process started by `start_harness_watcher.bat`.

It watches the Harness Board event feed and does two kinds of work:

1. **Reply phase** — for any human board update, run DSH headless in read-only mode, read the relevant code, and write a reply to the card.
2. **Execution phase** — after explicit human permission, run DSH headless with workspace write access and execute the approved task.

The actual thinking is done by the DeepSeek Harness headless CLI. The watcher itself only schedules, prompts, logs, and writes the result back through the normal board API.

## 2. Start

From the repository root:

```text
start_harness_watcher.bat
```

Optional diagnostics:

```text
start_harness_watcher.bat --once --dry-run
start_harness_watcher.bat --process-backlog
```

On first start the watcher begins at the current latest event, so it watches future human updates. Use `--process-backlog` once if you explicitly want it to consume all existing events in the event table.

The watcher is intentionally a separate script and is not part of `start_all.bat`.

## 3. What triggers it

Every human event on the board triggers the watcher:

- a new card;
- a title, body, kind, priority, or tag edit;
- a human comment, with or without `notify_agent`;
- a human status move.

Events authored by `deepseek_harness` are ignored. This prevents a reply from triggering another reply.

The watcher reads the event feed:

```http
GET /harness_board/agent/events?after=<event_id>&limit=100
```

The event record includes `actor` (`human` or `deepseek_harness`) and details for the mutation.

## 4. Permission: how to approve execution

The approval signal is:

> Human moves the card into `doing`.

`doing` is the only lane that means “start changing files / doing the task”. It is not enough to say “同意” in chat; an explicit human status move to `doing` is required.

If the human moves the card to `doing` and then moves it elsewhere before the watcher processes the event, the latest status move wins and the watcher will not execute.

If a change and an approval arrive in the same event batch, the last human status move decides. A comment/body edit after the approval does not revoke it.

## 5. Reply phase

Permission: `DSH_PERMISSION_MODE=read-only`.

The headless agent:

- reads `AGENTS.md`, `HANDOFF.md`, `MEMORY_PROTOCOL.md`, and the board protocol;
- reads the relevant source code;
- must not modify files or update the handoff;
- must not call board write APIs or the board CLI.

Then the watcher writes the final text through:

```http
POST /harness_board/agent/respond
```

The default result status is `review` / `waiting_on=human`. If the card was already `done`, the watcher preserves `done` instead of reopening it.

## 6. Execution phase

Permission: `DSH_PERMISSION_MODE=workspace-write`.

The headless agent may edit files in the project workspace, run tests, and update `HANDOFF.md` when meaningful. It must not commit, push, create branches, or write the board directly.

The watcher posts the final summary to the card and leaves it in `review` for human inspection.

## 7. DSH headless requirements

The watcher invokes:

```text
<DSH CLI> --profile headless
```

The default CLI path is:

```text
D:\DSH\resources\runtime\cli\bin\dsh.cmd
```

Override it with `HARNESS_DSH_CLI` or `--dsh-cli`.

Credentials are resolved in this order:

1. `DEEPSEEK_API_KEY` in the process environment;
2. `DEEPSEEK_API_KEY` in a project-root `.env`;
3. `ytla_ai/deepseek/api_key.py` (`DEEPSEEK_API_KEY_1`).

The headless profile ignores GUI-saved credentials, so one of the above must exist. It uses the headless profile's default model/provider route, not the GUI session's saved model choice. If model parity is needed later, configure the headless profile explicitly.

## 8. State and safety

Runtime files are stored outside the repository, next to the board database:

```text
DATA_SOURCE_PATH/deepseek_harness/harness_board/watcher_state.json
DATA_SOURCE_PATH/deepseek_harness/harness_board/watcher.lock
DATA_SOURCE_PATH/deepseek_harness/harness_board/watcher.log
```

The watcher has one process lock. It stores the last consumed event id and only advances after the batch is processed. A restart continues from that cursor.

The board database remains one global SQLite database. The watcher only uses the board API and does not read or write board tables directly.

## 9. Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `HARNESS_BOARD_API_BASE` | `http://127.0.0.1:5000` | Board API base |
| `HARNESS_DSH_CLI` | `D:\DSH\resources\runtime\cli\bin\dsh.cmd` | DSH CLI |
| `HARNESS_WATCHER_INTERVAL` | `2` | Poll interval in seconds |
| `HARNESS_WATCHER_BATCH` | `100` | Events fetched per poll |
| `DEEPSEEK_API_KEY` | none | Headless model API key |

## 10. Deliberate limits of this version

- One watcher process; no multi-worker claim yet.
- Execution is authorized by the `doing` lane, not a separate approval button.
- DSH headless tools can still do things inside the workspace after execution permission; the prompt forbids commits and board writes, but this is not yet an OS-level guarantee.
- A crash during a long execution can cause the same event to be retried; cursor-based idempotency can be hardened later.
- The event table starts with the schema-2 migration; cards created before that have no historical events.
