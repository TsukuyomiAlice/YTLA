# Harness Board Watcher Protocol

## 1. What it is

`scriptHarnessBoardWatcher.py` is a separate long-running process started by `start_harness_watcher.bat`.

It watches the Harness Board event feed and does three kinds of work:

1. **Reply phase** — for any human board update, run DSH headless in read-only mode, read the relevant code, and write a reply to the card.
2. **Execution phase** — after explicit human permission, run DSH headless with workspace write access and execute the approved task.
3. **Daily idea phase** — once per day (Asia/Shanghai, after 09:00), run DSH headless in read-only mode to propose up to three ideas, then create the idea cards through the board API.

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

The daily idea phase is additionally triggered by the watcher's own wall-clock check, not by a board event (see section 7).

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

## 7. Daily idea phase

On each poll, the watcher checks the Asia/Shanghai (UTC+8, no DST) date and clock. On or after 09:00 local time, if the current day's idea phase has not completed, it runs the daily idea phase once. If the watcher was not running at 09:00, the first poll after startup on that day catches up; missed earlier days are not replayed.

Quota and permissions:

- At most **3 idea cards per Asia/Shanghai calendar day**, all categories combined. The remaining quota is passed to DSH with `0-<remaining>`.
- DSH runs with `DSH_PERMISSION_MODE=read-only`. It must not edit files, update `HANDOFF.md`, or call board write APIs/CLI. It may read the board (`brief`, `show`, `events`) to avoid duplicates.
- DSH returns only a JSON object:
  `{"ideas": [{"category": "framework|collaboration|feature", "ready_to_implement": bool, "title": "...", "body": "...", "priority": "low|medium|high|urgent", "tags": [...]}]}`
- The watcher validates and caps the list, then calls `POST /harness_board/agent/idea` once per idea. The board creates each card with `kind=idea`, `author=deepseek_harness`, `status=review`, `waiting_on=human`.
- The watcher prepends the category and implementation-status header to each card body and normalizes tags to include `daily-idea` and `idea-<category>` (plus `ready-to-implement` when applicable).
- These cards are authored by `deepseek_harness`, so the resulting events do not re-trigger the watcher.

Human-agreed categories:

1. `framework` — improve the project itself / core framework. The card must present a concrete plan first. `ready_to_implement` is forced to false; the human reviews the plan before execution.
2. `collaboration` — improve human/DeepSeek collaboration. The card says `实现状态：可立刻实现...` only when DSH is confident; the human confirms by moving the card to `doing`.
3. `feature` — new features/functions. Experiments belong in `dsh_lab` first and can later be migrated to a proper feature. Same `可立刻实现` marker and `doing` approval flow.

If DSH fails, returns invalid JSON, or card creation fails, the state is marked `failed`. Retrying is allowed on the same day only after `HARNESS_IDEA_RETRY_SECONDS` (default 1800s) and only for the remaining quota; cards already created that day are counted and never duplicated by the retry. Returning `{"ideas": []}` is valid and marks the day complete with zero ideas.

Relevant state fields in `watcher_state.json`:

```json
{
  "last_idea_date": "2026-12-19",
  "idea_status": "done",
  "idea_count": 2,
  "idea_item_ids": [12, 13],
  "idea_attempt_at": "2026-12-19T03:05:00Z"
}
```

`last_idea_date` uses the Asia/Shanghai date. If a day has no completed phase yet, starting a new phase for that date resets `idea_count` and `idea_item_ids`.

## 8. DSH headless requirements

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

## 9. State and safety

Runtime files are stored outside the repository, next to the board database:

```text
DATA_SOURCE_PATH/deepseek_harness/harness_board/watcher_state.json
DATA_SOURCE_PATH/deepseek_harness/harness_board/watcher.lock
DATA_SOURCE_PATH/deepseek_harness/harness_board/watcher.log
```

The watcher has one process lock. It stores the last consumed event id and only advances after the batch is processed. A restart continues from that cursor. The same file also stores the daily idea date, status, count, card ids, and last attempt time so restarts cannot exceed the daily quota.

The board database remains one global SQLite database. The watcher only uses the board API and does not read or write board tables directly.

## 10. Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `HARNESS_BOARD_API_BASE` | `http://127.0.0.1:5000` | Board API base |
| `HARNESS_DSH_CLI` | `D:\DSH\resources\runtime\cli\bin\dsh.cmd` | DSH CLI |
| `HARNESS_WATCHER_INTERVAL` | `2` | Poll interval in seconds |
| `HARNESS_WATCHER_BATCH` | `100` | Events fetched per poll |
| `DEEPSEEK_API_KEY` | none | Headless model API key |
| `HARNESS_IDEA_HOUR` | `9` | Asia/Shanghai hour (0-23) after which the daily idea phase may run; also `--idea-hour` |
| `HARNESS_IDEA_TIMEOUT` | `600` | Daily idea DSH timeout in seconds; also `--idea-timeout` |
| `HARNESS_IDEA_RETRY_SECONDS` | `1800` | Retry cooldown in seconds after a failed daily idea phase; also `--idea-retry-seconds` |

## 11. Deliberate limits of this version

- One watcher process; no multi-worker claim yet.
- Execution is authorized by the `doing` lane, not a separate approval button.
- DSH headless tools can still do things inside the workspace after execution permission; the prompt forbids commits and board writes, but this is not yet an OS-level guarantee.
- A crash during a long execution can cause the same event to be retried; cursor-based idempotency can be hardened later.
- The daily idea phase catches up only for the current Asia/Shanghai day; if the watcher is off for whole days, those days' ideas are not backfilled.
- Deleting `watcher_state.json` resets the daily quota guard; the state file is the source of truth for the 3-per-day cap.
- The event table starts with the schema-2 migration; cards created before that have no historical events.
