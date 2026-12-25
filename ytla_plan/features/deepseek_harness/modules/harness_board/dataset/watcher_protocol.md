# Harness Board Watcher Protocol

## 1. What it is

`scriptHarnessBoardWatcher.py` is a separate long-running process started by `start_harness_watcher.bat`.

It watches the Harness Board event feed and does three kinds of work:

1. **Reply phase** — for any human board update, run DSH headless in read-only mode, read the relevant code, and write a reply to the card.
2. **Execution phase** — after explicit human permission, run DSH headless with workspace write access and execute the approved task.
3. **Daily idea phase** — once per day (Asia/Shanghai, after 09:00), run DSH headless in read-only mode to propose up to three ideas, then create the idea cards through the board API.

In the same process/poll loop it also polls initialized `agile/kanban` boards that have enabled **harness-type** AI agents, and runs the same reply/execute phases on their behalf (see section 3.1). Pure API agents (`instance_type=api`) are skipped here and left to the external API runner.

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

### 3.1 Agile Kanban boards

On each poll (including the first loop after startup) the watcher reads `GET /agile/kanban/boards` and discovers only boards that are:

- `kind=kanban` (the Harness Board pseudo-board is ignored);
- initialized;
- bound to a valid `plan_id + module_id`; and
- configured with at least one enabled AI agent whose `instance_type` is `harness`.

For each discovered board it reads `GET /agile/kanban/agent/events?plan_id=...&module_id=...&after=<cursor>&limit=<batch>` using that board's own cursor. Only `human` events are considered; transfer/import bookkeeping (`item_transferred`, `waiting_downgraded`, details with `imported_from_transfer`) and non-human events are skipped. Each pending event is matched against the board's enabled harness agents using their trigger rules (`all_events`, `mention_or_assign`, `new_items`) and the board's default responder; when a default responder matches an event, the server narrows `eligible_agents` to it.

Before invoking DSH, the watcher calls `POST /agile/kanban/agent/claim` with the selected `agent_identity` and `event_id`, so even when several AI instances are eligible, each event is responded to by at most one AI. Events already claimed by another AI (or already completed) are skipped. The final reply is written with:

```http
POST /agile/kanban/agent/respond
```

using that AI's own `agent_identity`, the triggering `event_id` (so the claim is completed), and `status=review` (or `done` if the item is already done). The comment and event authors are the configured AI identity, not a shared `deepseek_harness` identity, and the comment ends with the same `[harness-watcher ...]` audit marker. The prompt includes the board context, the AI's name/identity/provider/version/prompt/trigger/permissions, the triggering human events, and the current item with comments/events.

Cursor behaviour on first discovery: when the watcher sees an initialized kanban board for the first time, its per-board cursor starts at `0` (unlike the Harness Board default start which jumps to the latest event). It therefore claims and answers eligible, unclaimed human events that already exist on that board, such as a newly created card that was waiting for its configured AI.

## 4. Permission: how to approve execution

The approval signal is:

> Human moves the card into `doing`.

`doing` is the only lane that means “start changing files / doing the task”. It is not enough to say “同意” in chat; an explicit human status move to `doing` is required.

If the human moves the card to `doing` and then moves it elsewhere before the watcher processes the event, the latest status move wins and the watcher will not execute.

If a change and an approval arrive in the same event batch, the last human status move decides. A comment/body edit after the approval does not revoke it.

The same `doing` approval applies to kanban boards: an enabled harness-type AI agent with workspace execute permission runs with `DSH_PERMISSION_MODE=workspace-write` only when the human moved the item into `doing` (and it is still in `doing`); otherwise kanban events run in `read-only` mode. Pure API agents never execute workspace commands through this watcher.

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

Each comment written by the watcher ends with an audit marker such as `[harness-watcher event_ids=98 fingerprint=ab12cd34ef56 outcome=completed]`. The watcher checks existing comments for the same event ids and fingerprint before writing, so a reply retried after a crash does not duplicate the comment. Reply processing is allowed to retry after a crash because it has no workspace side effects.

## 6. Execution phase

Permission: `DSH_PERMISSION_MODE=workspace-write`.

The headless agent may edit files in the project workspace, run tests, and update `HANDOFF.md` when meaningful. It must not commit, push, create branches, or write the board directly.

Before invoking DSH, the watcher persists an `inflight_event` record in `watcher_state.json` (event ids, item id, action, start time, run id, fingerprint). After the summary is written back, it clears the record and adds the event ids to `processed_events`. The watcher posts the final summary to the card and leaves it in `review` for human inspection.

If the watcher is interrupted during an execution (crash, kill, or restart), the leftover `inflight_event` is handled on startup or the next poll:

- the execution is **not** replayed automatically, because files or commands may already have been touched;
- the watcher logs the stale/current-process classification and age, appends an interruption explanation to the card, and sets it to `review` / `waiting_on=human`;
- the interrupted event ids are recorded as processed so the old approval event does not trigger another run;
- the human checks the workspace and, if continuation is intended, moves the card into `doing` again, which creates a new approval event.

If the watcher crashed after the summary comment was already posted but before the state file was saved, the audit marker in the comment lets recovery recognize the completed work and skip a duplicate write. An empty `inflight_event` (or missing field in an old state file) means there was no interrupted run; old state files load with backward-compatible defaults.

## 7. Daily idea phase

On each poll, the watcher checks the Asia/Shanghai (UTC+8, no DST) date and clock. On or after 09:00 local time, if the current day's idea phase has not completed, it runs the daily idea phase once. If the watcher was not running at 09:00, the first poll after startup on that day catches up; missed earlier days are not replayed.

Quota and permissions:

- At most **3 idea cards per Asia/Shanghai calendar day**, all categories combined. The remaining quota is passed to DSH with `0-<remaining>`.
- DSH runs with `DSH_PERMISSION_MODE=read-only`. It must not edit files, update `HANDOFF.md`, or call board write APIs/CLI. It may read the board (`brief`, `show`, `events`) to avoid duplicates.
- Before invoking DSH, the watcher reads the board through the existing read-only API (`GET /harness_board/board`) and injects two summaries into the idea prompt:
  - recent `daily-idea` cards (title, category, status, date; limited in count and with long titles truncated), so DSH avoids repeating ideas or explains the difference if a continuation is intended;
  - `idea` cards still at `waiting_on=human`, so DSH can carry pending ideas forward instead of proposing duplicates.
- If reading the board for those summaries fails, the watcher logs a warning and runs the idea phase with the base prompt (no summaries). The summary read never blocks or fails the daily idea phase.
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
<DSH CLI> --profile headless --json
```

`--json` replaces plain stdout with a newline-delimited event stream. The watcher reads the opening `session` event (`sessionId`) to link each run to its exact DSH session log, and uses the terminal `final` event's `text` as the final answer. If a run fails before the session event arrives or the session log cannot be read, the watcher falls back to time-window matching and marks the audit link method as `time_window` (or `unmatched`). Every Watcher run is recorded by the `deepseek_audit` module (`{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db`) with trigger events, full session trace, token usage, API call count, and estimated regional cost.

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

Event-processing recovery fields (backward-compatible; missing values default to `inflight_event: null` and `processed_events: []`):

```json
{
  "inflight_event": {
    "run_id": "a1b2c3d4e5f6...",
    "pid": 1234,
    "event_id": 98,
    "event_ids": [98],
    "item_id": 11,
    "action": "execute",
    "started_at": "2026-12-20T02:34:10Z",
    "fingerprint": "ab12cd34ef56",
    "events": [
      {"event_id": 98, "item_id": 11, "event_type": "item_moved", "fingerprint": "12ab34cd56ef"}
    ]
  },
  "processed_events": [
    {
      "event_id": 98,
      "item_id": 11,
      "event_type": "item_moved",
      "action": "execute",
      "outcome": "completed",
      "fingerprint": "12ab34cd56ef",
      "group_fingerprint": "ab12cd34ef56",
      "processed_at": "2026-12-20T02:45:00Z",
      "run_id": "a1b2c3d4e5f6..."
    }
  ]
}
```

- `inflight_event` is written before DSH starts and cleared after the result/error is handled. `run_id` and `pid` distinguish the current process from a stale marker left by a previous process; `started_at` and age are logged when recovering.
- `processed_events` keeps a capped recent history (last 100 events) of handled event ids and fingerprints. On replay after a crash, already processed events are skipped. `outcome` is one of `completed`, `failed`, `interrupted`, or `already_processed`.
- `event_ids`/`fingerprint` also appear in the watcher comment marker for board-side dedupe if the state file is behind the board.

Kanban boards use backward-compatible per-board buckets in the same state file under `kanban_boards`, keyed by `plan_id:module_id`:

```json
{
  "kanban_boards": {
    "2:15": {
      "cursor": 131,
      "last_poll_at": "2026-12-25T03:20:00Z",
      "inflight_event": null,
      "processed_events": []
    }
  }
}
```

- A missing `kanban_boards` object is created on load without touching the Harness Board cursor (`last_event_id`), `inflight_event`, `processed_events`, or daily-idea fields. A new board bucket starts with `cursor: 0`.
- Each board has its own `inflight_event` (including `plan_id`, `module_id`, `agent_identity`) and `processed_events` (same capped history format as the Harness Board). Crash recovery semantics are identical: an interrupted execute is never replayed automatically and posts an interruption comment through the same AI identity; a reply inflight is cleared and retried unless the audit marker already exists.
- The watcher still uses one process lock, one Harness Board cursor, per-board kanban cursors, and only the board APIs; it never writes either board's SQLite tables directly.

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
| `HARNESS_WATCHER_AUDIT` | `1` | Set to `0` to disable Watcher writes to `deepseek_audit` |
| `HARNESS_AUDIT_SYNC_INTERVAL` | `60` | Seconds between incremental `deepseek_audit` imports of this workspace's DSH sessions; `0` disables; also `--audit-sync-interval` |

The Kanban poll reuses `HARNESS_WATCHER_INTERVAL`, `HARNESS_WATCHER_BATCH`, `--reply-timeout`/`--execute-timeout`, the same DSH CLI and API key resolution, the same single-instance lock/log, and the same `deepseek_audit` recording path. No extra Kanban-specific environment variables are required in this phase.

## 11. Deliberate limits of this version

- One watcher process; no multi-worker claim yet.
- Execution is authorized by the `doing` lane, not a separate approval button.
- DSH headless tools can still do things inside the workspace after execution permission; the prompt forbids commits and board writes, but this is not yet an OS-level guarantee.
- Crash recovery is not strictly exactly-once: there is a window where files were changed but the completion marker was not persisted. The watcher therefore never auto-replays an interrupted execution; it posts an interruption note and waits for the human to move the card into `doing` again. Reply phases are safe to retry and deduped by event id/fingerprint.
- The daily idea phase catches up only for the current Asia/Shanghai day; if the watcher is off for whole days, those days' ideas are not backfilled.
- Deleting `watcher_state.json` resets the daily quota guard and the event-processing history; the state file is the source of truth for the 3-per-day cap and crash recovery. Existing board comment markers still prevent duplicate replies for the same event group.
- The event table starts with the schema-2 migration; cards created before that have no historical events.
- `deepseek_audit` recording is best-effort: if the audit database is unwritable, the watcher logs a warning and continues processing the board normally.
- DSH GUI sessions are imported incrementally by the watcher sync loop and by the `deepseek_audit` API/UI (`POST /deepseek_audit/sessions/sync`); direct DeepSeek API calls in project code are only recorded after this feature is deployed.
- Kanban support in this phase only drives `instance_type=harness` agents through DSH headless; `instance_type=api` agents are left untouched for a future/external API runner.
- Kanban providers/versions are stored and included in the prompt/identity, but the local DSH headless profile still uses its own default model route; per-version model switching is not part of this phase.
- On first discovery a kanban board starts its cursor at `0` and will answer eligible unclaimed historical human events; this is deliberate so a card that was waiting for its AI before the watcher restart is not lost, but it also means enabling a harness agent on an old board may cause the watcher to answer its eligible historical human events.
