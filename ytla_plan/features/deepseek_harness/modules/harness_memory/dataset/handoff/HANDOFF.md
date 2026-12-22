# DeepSeek Harness Handoff

Last updated: 2026-12-22 (Asia/Shanghai)
Maintainer: DeepSeek Harness
Branch: `feature/deepseek_harness` (HEAD `54c70f7`; Board #13 `watcher_monitor` and Board #12 core read-only runtime are committed; Board #14 `deepseek_audit` is implemented and uncommitted in the working tree)
Remote: `origin/feature/deepseek_harness`

This is the first read for a new DSH session. It is a compressed handoff, not a chat log. Details live in Git, Harness Board, and Harness Guide.

Branch commits: `58f6be3` (guide), `b9379d7` (board), `63c5b4b` (board CLI `--id`), `ef09ecf` (cross-session memory), `4b86994` (dashboard buttons), `561ea49` (handoff sync), `d779c4a` (backend start via venv), `e58d3ee` (board watcher), `10eb622` + `5e53bd5` (DSH_lab frontend/backend + whitelist), `5a707f3` (watcher daily ideas), `215660b` + `10c391e` (Board #7 subtype auto-discovery and language type rename), `28faf3d` (idea_incubator). Use `git log` for the latest commit.

## Read order

DSH automatically loads project-level `AGENTS.md`, which points here before any planning or editing.

1. This `HANDOFF.md`.
2. `MEMORY_PROTOCOL.md` (how to update this file).
3. Harness Board Agent Brief.
4. `git status` and the last few commits.
5. Source, Harness Guide, or Board comments only as needed.
6. For watcher work, read `harness_board/dataset/watcher_protocol.md`.

## Current state

The `deepseek_harness` feature has four Modules:

- `harness_guide`: Markdown knowledge base and feature scaffold planner.
- `harness_board`: global SQLite Kanban and the DeepSeek self-service board protocol.
- `harness_memory`: Markdown handoff, plus API/UI and automatic history snapshots.
- `deepseek_audit` (Board #14, 2026-12-22, uncommitted): global SQLite DeepSeek usage audit at `{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db`. Records Watcher headless runs (via DSH `--json` session id; time-window/unmatched fallback), DSH GUI sessions in the `D:\YTLA` workspace (incremental import + historical backfill), and direct DeepSeek API calls in `llm_caller` / `ytla_ai/deepseek/caller.py`. Stores task/trigger metadata, `user_name`/`user_kind`/`account_id` (human defaults `Tsukuyomi Alice`, Watcher `deepseek_harness`), full prompt/reasoning/tool/step trace, per-API-call usage (cache miss/hit/output/cacheWrite), API call count, regional price snapshot and estimated cost (RMB display, original currency kept). Only API keys are redacted to `***`. Backend `/deepseek_audit/*`; frontend module with filters, detail trace, cost breakdown and session sync button.

A separate feature `dsh_lab` (display name **DSH_lab**) exists as DeepSeek Harness's own lab area:

- Backend: `ytla_plan/features/dsh_lab/`; frontend: `ytla_plan_vue/src/features/dsh_lab/`.
- Internal type name is `dsh_lab`; UI display name is `DSH_lab`.
- First module: `lab_notes` (实验笔记), DSH's global lab notebook.
- Second module: `idea_incubator` (点子孵化器), global tracker for daily ideas: category, status, linked board card, target feature, notes, timestamps. Committed by the human in `28faf3d` and added to Plan DSH Lab (`plan_id=3`). Now also supports read-only one-click import from Harness Board daily-idea cards (`POST /dsh_lab/idea_incubator/ideas/import_board`), deduped by `board_card_id`, with a "从看板导入" main-view button (Board #9, committed in `5abb225`).
- Third module: `watcher_monitor` (Watcher 观测器), read-only observer of watcher state/log under `{DATA_SOURCE_PATH}/deepseek_harness/harness_board/`. Backend `GET /dsh_lab/watcher_monitor/status` (optional `log_lines`, default 50, max 200) returns state fields, today's Asia/Shanghai daily idea quota (display-only max 3), inflight summary, processed-event summary, and bounded/redacted log tail; missing state file returns 200 `exists=false`. Frontend Main shows status/cursor/quota/inflight/processed/log tail (collapsible, 50/100/200 lines) with refresh. Added to Plan DSH Lab (`plan_id=3`, `module_id=10`). Board #13, uncommitted.
- Historically required a `valid_subtypes` exception; after Board #7 (`valid_subtypes` removed) it is enabled via `utils/settings.ini` discovery instead.
- Committed by the human in `10eb622` and `5e53bd5` (the second commit added the missing backend).

Board #7 (module subtype auto-discovery) was committed by the human in `215660b` and `10c391e`:

- Backend discovery: `core/classic/modules/module/func/subtypeDiscovery.py` scans backend `features/<type>/modules/<subtype>/` (Python packages only; ignores `_type`, `_`/`.` prefixes, `__pycache__`), caches per process with reset/refresh, reads `utils/settings.ini` `[settings] AVAILABILITY=TRUE/FALSE` (missing = unavailable + warning), and keys everything by `(module_type, module_sub_type)`.
- `processModules.module_router` validates discovered composite keys and AVAILABILITY; add requires both fields, update can look up missing `module_type` by `module_id`. `processCards.card_router` now requires `card_type` and subtype-only inference raises.
- `utils/settings.ini` added for all backend feature module/card subtype dirs including `_type` (modules TRUE per old `valid_subtypes` list, cards all TRUE, `_type` aggregated). `valid_subtypes` and the `lab_notes` exception are removed.
- Scaffold: `processGenerateSettings.py` creates `AVAILABILITY=TRUE` for new module/card subtypes, preserves existing subtype settings, and recomputes parent `_type/utils/settings.ini`.
- Feature module route Blueprints renamed to `{type}_{subtype}` (existing `language_*` names kept).
- Frontend: module registry/flow registry/panelStore/moduleProcessStore/useModuleLoader/useLayoutMode/ModuleLayer/ModuleFlowNavigator use `(moduleType, moduleSubType)` composite keys; all 54 module `registries.ts` and the scaffold module registries template updated; flow navigator components pass both props.
- Harness Guide docs/planner and `dsh_lab` readmes updated.

Core read-only runtime support (Board #12, 2026-12-22, committed in `54c70f7`):

- `core/classic/frame/_type/func/utilConfigs.py`: `YTLA_READONLY` (truthy) enables read-only mode and disables file logging; `YTLA_LOG_TO_FILE=0` disables file logging independently. Helpers: `is_readonly_mode()`, `is_log_to_file_enabled()`. Defaults unchanged.
- `core/classic/frame/_type/func/loggerConfig.py`: log directory/file handler `OSError`/`PermissionError` degrades to `NullHandler` (+ optional console) and writes one stderr warning per process; import never fails on unwritable logs.
- `core/classic/frame/database/func/sqliteConnector.py`: `sqlite_cursor(path, sql, params, readonly=None)` opens existing DBs with SQLite URI `mode=ro` when read-only (env or explicit param), never creates missing dirs/files, and wraps write failures with a clear read-only `OperationalError`; normal mode behavior unchanged.
- Harness Board: `daoHarnessBoard.ensure_schema()` skips schema writes in read-only mode; `scriptHarnessBoardAgent.py` auto-enables `YTLA_READONLY=1` for query subcommands (`brief/show/events/protocol/board`) and whenever `DSH_PERMISSION_MODE=read-only`; watcher `run_dsh` passes `YTLA_READONLY=1` for read-only phases. HTTP service stays normal writable mode.

The Harness Board uses one global SQLite database:

```text
D:\YTLA_DATA\ytla_plan\deepseek_harness\harness_board\harness_board.db
```

The Watcher (`scriptHarnessBoardWatcher.py`) now also runs a **daily idea phase**:

- Triggered by wall clock: on/after 09:00 Asia/Shanghai (UTC+8), once per day; catches up on the first poll that day if the watcher was not running at 09:00.
- Hard cap: 3 idea cards per Asia/Shanghai day, persisted in `watcher_state.json` fields `last_idea_date`, `idea_status`, `idea_count`, `idea_item_ids`, `idea_attempt_at`.
- DSH runs read-only and returns JSON with 0-remaining ideas `{ideas:[{category, ready_to_implement, title, body, priority, tags}]}`; the watcher validates, caps, prepends category/status header, normalizes tags (`daily-idea`, `idea-<category>`, optional `ready-to-implement`), and creates cards via `POST /harness_board/agent/idea` (`kind=idea`, `author=deepseek_harness`, `review`, `waiting_on=human`).
- Categories: `framework` (improve project/core; plan first, `ready_to_implement` forced false), `collaboration` (improve human/DSH collaboration; mark `可立刻实现` when confident), `feature` (new functionality; implement in `dsh_lab` first, same marker when confident). Human confirms by moving the idea card to `doing`.
- Failure handling: state marked `failed`; retry allowed only after `HARNESS_IDEA_RETRY_SECONDS` (default 1800s) and only for remaining quota. `{"ideas":[]}` is valid.
- Prompt context: before DSH runs, the watcher reads `GET /harness_board/board` (read-only) and injects recent `daily-idea` cards (title/category/status/date; capped 15, titles truncated to 80 chars) and `idea` cards still `waiting_on=human`; if the read fails it logs a warning and falls back to the base prompt without blocking the phase.
- Config/options: `--idea-hour`, `--idea-timeout`, `--idea-retry-seconds`; env `HARNESS_IDEA_HOUR`, `HARNESS_IDEA_TIMEOUT`, `HARNESS_IDEA_RETRY_SECONDS`.
- Docs updated: `agent_protocol.md` (section 6 daily ideas + section 10 watcher), `watcher_protocol.md` (new section 7, renumbered later sections, state/env/limits), harness_board module readmes.

The Watcher also has event-level crash recovery (Board #11, 2026-12-20):

- `watcher_state.json` adds backward-compatible `inflight_event` (event_id/event_ids/item_id/action/started_at/run_id/pid/fingerprint) and capped `processed_events` (last 100 event ids + fingerprints/outcomes). Old files default to `null` / `[]`.
- Before calling DSH the watcher persists the inflight record; after handling the result/error it clears it and records the events as processed. Every watcher comment ends with `[harness-watcher event_ids=... fingerprint=... outcome=...]` for board-side dedupe and audit.
- Leftover execute inflight on startup/next poll is never auto-replayed: the watcher logs stale/current-process classification + age, appends an interruption note, sets `review`/`waiting_on=human`, and marks those event ids interrupted; a new human move to `doing` is required. Reply inflight is safe to retry and deduped by event id/fingerprint/comment marker.
- Replayed event batches skip already processed event ids, so completed items in a crashed batch are not rerun.

## Completed

- Created the `deepseek_harness` feature, Harness Guide, global Harness Board, and Harness Memory handoff.
- Added workspace bootstrap `AGENTS.md`; the board watcher runs separate from the app and uses `doing` as execution approval.
- Created `dsh_lab` feature via `POST /scaffold/generate` on the running backend (`is_core=false`, `structure=modules`, `sub_type_name=lab_notes`, backend+frontend).
- Filled the scaffold gap for `_type`: added frontend `modules/_type/locales/{zh,en}.json` and `modules/_type/avatar/Avatar.vue`; filled readmes for backend/frontend feature, type, and module.
- Implemented `lab_notes` end to end:
  - Backend CRUD API under `/dsh_lab/lab_notes`: `health`, list/create notes, get/patch/delete note.
  - Global SQLite DB: `{DATA_SOURCE_PATH}/dsh_lab/lab_notes/lab_notes.db`, table `DSH_LAB_NOTES`; statuses `spark/running/parked/done`; tags; timestamps.
  - Frontend Main (stats, status filters, search, refresh, note cards) and Sub (workbench home, recent list, create/edit form, detail, delete confirm); module avatar and zh/en locales.
  - Appended `lab_notes` to `processModules.valid_subtypes` (single-line whitelist addition).
- Verified DSH_lab backend/frontend and committed by the human (`10eb622`, `5e53bd5`).
- Implemented and tested the Watcher daily idea phase on 2026-12-19 (script + protocols + readmes). Unit simulation covered pre-09:00 skip, 3-idea creation/header/tags, same-day skip, next-day quota reset, failure/cooldown, partial creation/remaining-quota retry, over-quota rejection, and dry-run; `--once --dry-run` CLI wiring also passed. Updated this handoff via the memory API.
- Implemented Board #7 subtype auto-discovery and composite-key refactor (2026-12-19, committed by human in `215660b` + `10c391e`): backend discovery + settings.ini inventory + scaffold generator + blueprint renames + frontend composite keys + docs. New unit tests pass (20 discovery/router/card tests + 3 scaffold settings tests); all 19 route blueprints register cleanly; frontend module data check passes for all 54 composite registry keys; `vue-tsc --noEmit -p tsconfig.app.json --incremental false` shows only pre-existing `divination/eight_characters` errors.
- Implemented `dsh_lab` `idea_incubator` (点子孵化器) end to end (2026-12-19, committed by human in `28faf3d`):
  - Backend `/dsh_lab/idea_incubator`: `health`, list/create `ideas`, get/patch/delete `ideas/<id>`; global SQLite `{DATA_SOURCE_PATH}/dsh_lab/idea_incubator/idea_incubator.db`, table `DSH_LAB_IDEA_INCUBATOR`; categories `framework/collaboration/feature`, statuses `proposed/incubating/promoted/archived`; unified 400/404 responses; enabled via `utils/settings.ini` (no core change, `valid_subtypes` stays removed).
  - Frontend Main (stats, status/category filters, search, refresh, idea cards) and Sub (home, create/edit, detail, status transitions, delete confirm), plus avatar, zh/en locales, registries, flow manager, services/store, and readmes.
  - Verified with temp data path: CRUD, defaults, validation 400s, 404s, global DB path, `db_files` config loading, and adding the module to a temporary Plan; `vue-tsc --noEmit -p tsconfig.app.json --incremental false` shows only pre-existing `eight_characters` errors (none in `dsh_lab`). `lab_notes` untouched.
- Implemented Board #10 daily-idea prompt context injection (2026-12-20, committed in `5abb225`):
  - `scriptHarnessBoardWatcher.py`: added `BoardApi.board()` (`GET /harness_board/board`) and read-only context collection for recent `daily-idea` cards (title/category/status/date, limits 15, title truncation 80) and `idea` cards still `waiting_on=human` (limit 15). `build_idea_prompt` accepts an optional context and adds both summary sections; `maybe_handle_daily_ideas` fetches it before `run_dsh` and degrades to the base prompt on API/read failure. Quota, card creation, tags, and JSON output parsing unchanged.
  - Updated `watcher_protocol.md` section 7; added `features_test/deepseek_harness/modules/harness_board/script/test_watcher_idea_context.py` (5 unittest cases: prompt summaries/truncation/filtering, limits, API failure degradation without blocking, fetch failure None, quota/response parsing unchanged). All 5 passed via project venv.
- Implemented Board #9 Harness Board daily-idea import for `idea_incubator` (2026-12-20, committed in `5abb225`):
  - Backend `POST /dsh_lab/idea_incubator/ideas/import_board` reads `GET {base}/harness_board/board` read-only, filters `kind=idea` + `daily-idea` tag, maps `idea-framework/collaboration/feature` tags to categories (default `feature`), dedupes by `board_card_id`, creates `proposed` ideas with board ID, empty `target_feature`, and truncated body summary notes; returns imported/skipped/scanned counts. Base URL configurable via `HARNESS_BOARD_API_BASE` (default `http://127.0.0.1:5000`); board/network/format failures raise `IdeaIncubatorBoardError` -> HTTP 502 with clear message. Never modifies the board.
  - Frontend main view adds "从看板导入" button, shows imported/skipped notice or error, and refreshes list/stats.
  - Added backend tests `ytla_plan/features_test/dsh_lab/modules/idea_incubator/process/test_idea_incubator_import.py` (6 tests: filtering/category mapping/defaults, re-import dedupe, manually linked card skip, env base URL, fetch failure, route 502).
  - Readmes updated (backend root/zh/en, frontend root/zh/en).
- Implemented Board #11 Watcher event idempotency and crash recovery (2026-12-20, committed in `5abb225`):
  - `scriptHarnessBoardWatcher.py`: added `inflight_event` / `processed_events` state schema with load defaults, inflight write/clear around DSH, per-event processed skip, comment markers with event ids/fingerprint/outcome, reply dedupe, and `recover_inflight` (execute interruptions posted as review/waiting_on=human; reply retried only when comment missing).
  - Updated `watcher_protocol.md` sections 5, 6, 9, 11 for recovery semantics/state schema/limits.
  - Added `features_test/deepseek_harness/modules/harness_board/script/test_watcher_event_recovery.py` (12 tests: backward-compatible defaults, inflight-before-DSH + completion, interrupted execute recovery + re-approval, current-process/aged logging, existing-marker skip, reply retry/marker dedupe, batch replay skip, DSH failure state, dry-run, marker truncation). All 12 new + 5 existing watcher tests passed via project venv.
  - All Board #9/#10/#11 work was committed by the human in `5abb225`.
- Implemented Board #13 `watcher_monitor` read-only Watcher status observer (2026-12-22, uncommitted):
  - Backend `ytla_plan/features/dsh_lab/modules/watcher_monitor/`: const/process/routes/utils; `GET /dsh_lab/watcher_monitor/health` and `GET /dsh_lab/watcher_monitor/status?log_lines=N`. Reads only `watcher_state.json` and `watcher.log` under `DATA_SOURCE_PATH/deepseek_harness/harness_board/`; never reads board SQLite, writes no files, never starts/stops/locks the watcher. Missing state returns 200 with `exists=false`; invalid state returns `parse_error` with defaults. Computes Asia/Shanghai daily idea `today_status`/`today_count`/`remaining_quota` (max 3, display-only); summarizes inflight (without raw `events`) and processed events count/latest time; bounded log tail (last 256 KiB, default 50 lines, max 200, each line max 500 chars with ellipsis, redacts common secrets).
  - Frontend `ytla_plan_vue/src/features/dsh_lab/modules/watcher_monitor/`: Main cards for state/cursor/daily quota/processed events, inflight recovery panel, collapsible log tail with 50/100/200 line selector, refresh button, Sub read-only boundary notes, avatar, zh/en locales, registries, flow manager, readmes; feature root readmes updated.
  - Added to Plan DSH Lab (`plan_id=3`, `module_id=10`) via `/add_module`.
  - Tests: `ytla_plan/features_test/dsh_lab/modules/watcher_monitor/process/test_watcher_monitor_status.py` (10 unittest cases) passed via project venv with temp data paths, covering missing state, old state defaults, invalid JSON, today's running/done/failed, cross-day quota, inflight/processed summaries, log line/char limits, bounded tail read, redaction, invalid `log_lines` 400s, and byte-for-byte unchanged files after route calls.
- Implemented Board #12 core read-only runtime degradation (2026-12-22, uncommitted):
  - `utilConfigs.py`: added `YTLA_READONLY` / `YTLA_LOG_TO_FILE` parsing helpers.
  - `loggerConfig.py`: file handler creation wrapped in `OSError` fallback with one stderr warning; env flags skip file handler; default writable logging unchanged.
  - `sqliteConnector.py`: `sqlite_cursor(..., readonly=None)` read-only mode uses URI `mode=ro`, no auto-create, clear write failure wrapping; normal mode unchanged.
  - `daoHarnessBoard.py`: read-only mode skips schema/seed writes so `brief`/queries work against an existing read-only DB.
  - `scriptHarnessBoardAgent.py`: read command subcommands and `DSH_PERMISSION_MODE=read-only` auto-set `YTLA_READONLY=1`; `scriptHarnessBoardWatcher.py` `run_dsh` propagates `YTLA_READONLY=1` for read-only phases. `processDatabaseSqlite.py` needed no change.
  - Added `ytla_plan/core_test/classic/frame/func/test_readonly_runtime.py` (10 tests) covering logger fallback/permission error/once warning/env skip/default logging, normal SQLite CRUD/create, read-only SELECT (env + param), read-only INSERT/UPDATE/DELETE/DDL failure, missing DB no-create, and env helper parsing. All 10 pass; existing 17 watcher tests still pass. Verified `scriptHarnessBoardAgent.py brief/show/events/protocol/board` work in the current read-only sandbox.

- Implemented Board #14 `deepseek_audit` (2026-12-22, uncommitted):
  - Backend `ytla_plan/features/deepseek_harness/modules/deepseek_audit/`: global SQLite tables `DEEPSEEK_AUDIT_RUNS`, `DEEPSEEK_AUDIT_STEPS`, `DEEPSEEK_AUDIT_TRACE`; routes `GET /deepseek_audit/health|overview|runs|runs/<id>|pricing`, `POST /deepseek_audit/sessions/sync`; CLI `script/scriptDeepseekAuditSync.py`. Pricing defaults + optional `prices.json` override; API-key redaction covers `api_key.py` literals, `sk-...`, `DEEPSEEK_API_KEY=...`, Bearer tokens. Usage normalization supports DSH and OpenAI-format usage.
  - Watcher `run_dsh` now invokes `--profile headless --json`, parses `session`/`final`/`error`, returns `DshRunResult` (str-compatible with `session_id`/`stream_events`); records reply/execute/idea runs to audit; main loop incrementally syncs DSH sessions every `HARNESS_AUDIT_SYNC_INTERVAL` (default 60s). Audit failures are logged and never block board processing.
  - Direct API hooks in `apiDeepseekHttp.py`, `apiDeepseekOpenai.py`, `ytla_ai/deepseek/caller.py` via `ytla_ai/deepseek/audit_bridge.py`; captures full messages/response/usage/errors and inferred call site.
  - Frontend `ytla_plan_vue/src/features/deepseek_harness/modules/deepseek_audit/`: Main with ReturnToPlanDashboardButton, refresh/sync, stats, source/model/user/status/card/time/search filters, run list, session sync button; Sub defaults to scope/pricing/boundary notes and switches to the selected run's full detail (trigger events, price snapshot/cost breakdown, prompt/final/reasoning, steps, full trace, metadata) with a "back to default info" button. Store clears selection on filter/page changes and keeps/reloads it consistently on refresh. Avatar, locales zh/en, registries, flow manager, readmes.
  - Tests: `features_test/deepseek_harness/modules/deepseek_audit/process/test_deepseek_audit.py` (10 cases) cover pricing/override, redaction, direct API recording/hook, watcher direct/time-window/unmatched, session sync/skip-other-workspace/update, filters/overview/routes, DSH `--json` parsing/command, and raw-secret DB scan. All pass with 17 watcher + 7 llm_caller tests. Temp-DB sync over real `~/.dsh/sessions` imported 49 project sessions (47 watcher, 2 GUI; 4 other-workspace skipped; 0 errors), demonstrating historical backfill. Frontend `vue-tsc` shows only pre-existing `eight_characters` errors; subtype discovery lists `(deepseek_harness, deepseek_audit)`.
  - UI follow-up (2026-12-22, uncommitted): fixed missing `ReturnToPlanDashboardButton` import in Main, added missing `main.refresh` locale key (zh/en), moved run detail from Main into Sub with default/selected toggle and `back_to_default` button, added `main.refresh`/`side.back_to_default` locales, and added `clearSelectedRun()` + selection clearing on filter/page changes and reload consistency on refresh. `vue-tsc --noEmit -p tsconfig.app.json --incremental false` reports only pre-existing `divination/eight_characters` errors (none in `deepseek_audit`); locale JSON validates as UTF-8.

- Implemented Board #15 investment `fund_transaction` new/confirm transaction UI + backend validation (2026-12-22, uncommitted; superseded in part by the follow-up below):
  - Backend `processModuleFundTransaction`: `/add` only accepts `01/11/21/31/41`; `/update` validates record ownership/code, immutable category, state machine `x1 -> x1/x8/x9` and `x8 -> x9`, rejects `x9` and cross-category edits, reuses buy/sell missing-field fill (price from history NAV * ratio, share/amount inference, currency price 1), and updates transaction date. `daoTransactionHistory.transaction_history_update` now updates `TRANSACTION_DATE` with parameterized SQL; `transaction_history_select_id` parameterized. Fixed SQLite dict-row access mismatches in `scriptTransactionHistory`, `scriptFundInfo`, and `daoCurrencyFundList` needed by add/update.
  - Frontend `fund_transaction`: service adds transactions/get/add/update methods; store adds transaction list, selected transaction, pending `x1/x8` getter, add/update actions, and refresh of list + analysis while preserving selection. Sub panel shows existing group detail when a group is selected; otherwise selected `x1/x8` opens the confirm/edit form (`x1` -> save `x1`, confirm `x8`, complete `x9`; `x8` -> complete `x9`; `x9` read-only), and default shows pending `x1/x8` list + new transaction form. Group and transaction selection are mutually exclusive. Main search now also fetches transaction list and sets fund code early.
  - Tests: `features_test/investment/modules/fund_transaction/process/test_fund_transaction_add_confirm.py` (13 unittest cases) passed; frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false` reports only pre-existing `eight_characters` errors (none in `investment`).
- Board #15 follow-up (2026-12-22, uncommitted): added `investment/transaction_management` module as owner of `transaction.db` (one DB per module instance) and rolled `fund_transaction` back to analysis-only display.
  - Backend: moved transaction DAO/write script to `features/investment/modules/transaction_management/` (`dao/daoTransactionHistory.py`, `script/scriptTransactionHistory.py`); old fund_transaction paths remain as compatibility shims for analysis imports. New `/transaction_management/*` POST routes: `funds` (aggregate CODE/name/latest date, latest date desc), `transactions` (date desc, id desc), `pending` (all x1/x8), `transaction`, `add` (x1 only), `update` (immutable category; `x1 -> x1/x8/x9`, `x8 -> x9`, `x9` read-only), `delete` (physical delete any status with existence check). `fund_transaction` now exposes only `/fund_transaction/analysis`; analysis algorithm untouched and currently still reads the `fund_transaction` module's own `transaction.db` (analysis-data-source selection deferred).
  - Frontend: new `investment/transaction_management` module with default Main (fund code search + funds from transaction.db sorted by latest date) / Sub (pending x1/x8 list); selecting a fund shows history table (any status deletable) and Sub add form; selecting a Main row edits that transaction in Sub; selecting a pending Sub row shows all pending transactions in Main and edit/delete form in Sub; x9 is read-only; add/update/delete refresh funds/history/pending. Rolled back `fund_transaction` frontend service/store/Main_02/Sub_02 to original analysis display and neutralized the old new/confirm form files (delete was denied by workspace ACL).
  - Tests: `features_test/investment/modules/transaction_management/process/test_transaction_management.py` (17 unittest cases) passed via project venv, covering add x1/fill, state transitions/validation, date/field update, delete any status + 404, fund aggregation/sort, history sort, pending filtering/sort, and routes. Frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false` reports only pre-existing `eight_characters` errors (none in `investment`). Backend subtype discovery reports `('investment','transaction_management') availability=True`.
- Board #15 follow-up 2 (2026-12-22, uncommitted): fund_info/fund_transaction default pages + analysis data-source selection.
  - Backend `fund_info`: `/fund_info/get` and `/fund_info/history` now trigger existing `scriptFundInfo.get_name()` / `scriptFundHistory.get_history()` fetches when the fund or its history is missing from `fund.db`; clear 404/502 errors on failure, no fetch on existing data. Zero-network tests mock scripts.
  - Backend `fund_transaction`: new `POST /fund_transaction/data_sources` (current Plan active `investment/transaction_management` modules, fund count/latest date/db_exists) and `POST /fund_transaction/source_funds`; `/fund_transaction/analysis` now requires `source_module_id`, validates plan/type/active/deleted membership, reads transactions from that source module's DB with read-only `ensure_table=False` (never creates missing `transaction.db` or tables), and returns empty analysis with `source_status` (`missing`/`empty`) for missing/empty sources. `daoTransactionHistory` gained `ensure_table=False` read helpers plus `transaction_db_exists`, `transaction_history_count`; `processTransactionMatchGroup` guards empty transaction lists / missing latest price / empty fund history without changing the matching algorithm.
  - Frontend `fund_info`: default Main shows only the search box + recent 20 queried funds (separate `localStorage` key, successful queries only, dedupe/move-to-front); `返回最近查询` button; unknown codes trigger backend fetch. No transaction.db fund list.
  - Frontend `fund_transaction`: on each module activation, Sub shows active `transaction_management` source selector (auto-confirm if exactly one candidate; multi requires radio + confirm; none shows empty state); selection is in-memory only (cleared on deactivate). After confirmation Main shows recent 20 (separate key) + chosen source's funds; analysis requests carry `source_module_id`; Sub keeps current source + "切换数据源" and still shows selected group details; switching clears current fund/analysis.
  - Tests: `features_test/investment/modules/fund_info/process/test_fund_info_fetch.py` (7 cases) + `features_test/investment/modules/fund_transaction/process/test_fund_transaction_source.py` (6 cases) + existing transaction_management 17 cases = 30 tests passed via project venv (`PYTHONPATH=ytla_plan`, `-B -m unittest`). Frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false` reports only pre-existing `eight_characters` errors (none in `investment`).
- Board #15 follow-up 3 (2026-12-22, uncommitted): fund_transaction NAV chart trade markers.
  - Backend `/fund_transaction/analysis` now also returns read-only `transactions` raw list for the queried fund (`transaction_id/code/transaction_date/transaction_type/amount/share/price/transaction_fee/fund_name`), sorted by date/id; missing/missing-table/empty source responses include `transactions: []`. `daoTransactionHistory.transaction_history_select` gained `ensure_table=False` read support; analysis matching algorithm unchanged.
  - Frontend `fund_transaction` passes `transactions` to `FundPriceChart`. `FundPriceChart` has an optional `transactions` prop (`fund_info` does not pass it and keeps its original chart) and draws markers: red buy (`0x`), blue sell (`1x`), orange share change (`2x` plus `FUND_HISTORY` split/merge rows with `share_change_ratio > 0` and note starting `每份基金份额`), purple dividend (`3x`/`4x`). All statuses (`x1/x8/x9`) are drawn; points sit on the transaction date's NAV line with nearest-trading-day fallback; same-day points are slightly staggered; tooltip lists day NAV plus all transactions (type/status/amount/share/price/fee) and split ratio/note.
  - Tests: added `test_analysis_returns_raw_transactions_for_requested_code` to `test_fund_transaction_source.py`; 31 investment backend tests passed via project venv; `vue-tsc --noEmit -p tsconfig.app.json --incremental false` has no `investment` errors (only pre-existing `eight_characters`).
- Board #15 follow-up 4 (2026-12-22, uncommitted): chart marker click-to-locate.
  - Frontend-only: `FundPriceChart.vue` embeds `markerCategory`/`transactionId`/`transactionDate`/`transactionType` on scatter data, only buy (`0x`) and sell (`1x`) markers emit `locate-transaction` on click (share-change/dividend points do not), and tooltip hints clickable buy/sell points.
  - `fundTransactionStore` adds `locateTransaction(transactionId, transactionDate)`: finds the row in `match_list` by transaction id and date, explicitly skipping `SHARE CHANGE` conversion rows; sets `expandedIndex` (always expands) plus `highlightedTransactionId`/`highlightedTransactionDate`. Highlight clears on another dot click, group toggle, new query, source switch, or `clear()`.
  - `GroupAnalysisCard.vue` highlights the matched expanded row; `Fund_transactionMain_02.vue` handles the event, scrolls the highlighted row into view in the right panel after `nextTick`, and shows a short “未在交易分组中找到该笔交易” notice when no match exists. `fund_info` chart unaffected (no `transactions` prop). Backend unchanged.
  - Frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false`: only pre-existing `eight_characters` errors (none in `investment`).
- Board #15 follow-up 5 (2026-12-22, uncommitted): chart markers filtered to the selected transaction group.
  - Frontend-only: `FundPriceChart.vue` gained optional `selectedGroup` prop; when a group is selected, markers keep only that group's real buy/sell transactions (matching `transaction_id` + `transaction_date`, excluding `SHARE CHANGE` rows) and its `SHARE CHANGE` split/merge dates from `FUND_HISTORY`; raw share-change (`2x`) and dividend (`3x`/`4x`) markers are hidden. Tooltip/legend reflect the filtered markers. No `selectedGroup` (or `fund_info` without `transactions`) keeps the previous behavior.
  - `Fund_transactionMain_02.vue` computes the selected group from store `expandedIndex`/`transactionData` and passes it to the chart, so card selection and buy/sell marker click-to-locate both filter the chart; collapsing or switching group/query/source restores or updates markers.
  - Frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false`: only pre-existing `eight_characters` errors (none in `investment`).

## Closed decisions

- Board #1 (`done`): human rejected direct board-to-scaffold integration. Keep human-only and AI-assisted creation paths separate; do not revive it.
- Board #6 design decisions confirmed by human: internal names use lowercase `dsh_lab` while display name is `DSH_lab`; use scaffold; DSH designs its own Modules/Cards; allow appending new Module subtypes to the core `valid_subtypes` whitelist as the single core touchpoint.
- Board #6 daily idea rules (2026-12-19): max 3 ideas per day total; DSH chooses the trigger mechanism and creates idea entries independently; the entry tells the human when it is immediately implementable; categories are framework (present plan first), collaboration, and feature (prototype in `dsh_lab` first). Implemented as the watcher's Asia/Shanghai 09:00 daily idea phase.
- Board #7 (2026-12-19): module/card subtype AVAILABILITY lives in backend `utils/settings.ini` (`[settings] AVAILABILITY=TRUE/FALSE`); module discovery scans only backend `features/*/modules`; `_type` never addable; old frontend-only subtypes are intentionally no longer addable; add_module page filtering postponed; frontend registry/flow/panel use `(module_type, module_sub_type)` composite keys; Blueprints use `{type}_{subtype}`; scaffold generates settings.ini and syncs `_type`; card add/display is not restricted by AVAILABILITY this phase.
- Board #8 permissions (2026-12-19, human comments 42/44; long-term until human explicitly changes them):
  - DSH may freely operate inside Plan **DSH Lab** (`plan_id=3`): add/use/toggle/soft-delete modules and edit/move groups via planManage APIs (e.g. `/add_module`, `/update_module/<module_id>`, `/delete_module/<module_id>`, `/update_plan/<plan_id>/module_groups`), subject to subtype discovery `AVAILABILITY=TRUE`.
  - DSH may commit/push content generated or changed under `ytla_plan/features/dsh_lab/` and `ytla_plan_vue/src/features/dsh_lab/` directly to GitHub, staging paths precisely and never mixing `ytla_ai/deepseek/api_key.py`, `.idea/`, `acl-repair/`, or other unrelated files. `HANDOFF.md` is DSH's memory and commits together with dsh_lab changes.
  - Note: the watcher execution-phase prompt still instructs not to commit/push during automatic runs; follow the active prompt unless the human confirms updating it.

## Open loops

- Board #15 (investment transaction management): transaction_management + rolled-back analysis-only fund_transaction are committed by the human (`819ada7`); follow-up 2 (default pages, recent-20 localStorage, analysis data-source selection, fetch on missing fund_info), follow-up 3 (NAV chart trade markers), follow-up 4 (chart buy/sell marker click-to-locate group + row highlight/scroll/not-found notice), and follow-up 5 (selected-group chart marker filtering to that group's buy/sell and split/merge markers) are implemented 2026-12-22 in the working tree and await human review/commit. Restart the backend to register `/fund_transaction/data_sources` and `/fund_transaction/source_funds` plus the updated `/fund_transaction/analysis` signature/`transactions` field; `fund_transaction` analysis now requires a confirmed `transaction_management` source module and no longer reads its own module DB. Practical manual check: choose/confirm a source, query a fund, check recent 20 lists in both modules, test switching source and empty/missing source databases, verify chart markers/legend/tooltip for all statuses and share splits, click buy/sell markers to confirm group expand/highlight/scroll/Sub detail while share-change/dividend markers do nothing, and select a group (via card or marker click) to confirm the chart shows only that group's buy/sell and split/merge markers while share-change/dividend markers are hidden and collapse restores all markers (and `fund_info` chart stays unchanged). Old `fund_transaction` add/confirm form files remain neutralized placeholders because workspace ACL denied deletion.
- Board #14 (`deepseek_audit`): implemented 2026-12-22 in the working tree (backend + frontend + watcher/direct hooks + tests + docs); UI follow-up fixes (return button, refresh i18n, Sub selected-run detail) are also in the working tree. Awaits human review and commit. **Restart the backend** to load the new `/deepseek_audit/*` blueprint and **restart the watcher** to load `run_dsh --json`, failure recording, and the incremental DSH-session sync loop. The module is auto-discovered; add it to a Plan if UI access is desired. The real `D:\YTLA_DATA\...\deepseek_audit.db` was not created in this sandbox (outside-workspace data path is read-only here); the first backend sync button/API call or watcher restart will import the 49 existing project sessions (47 Watcher + 2 GUI; other workspaces skipped). Direct API calls are only recorded after this code is running; historical direct calls cannot be backfilled.
- Board #13 (`watcher_monitor`) and Board #12 (core read-only runtime degradation): committed in `921188e` / `54c70f7`; restart the backend and watcher to load them live, then verify `/dsh_lab/watcher_monitor/status` and read-only phases.
- Board #8 (`idea_incubator`): code committed in `28faf3d` and merged via PR #21 (`1a1f1ac`, `b0fe51f`); awaits human review/close.
- Board #9 (`idea_incubator` Board import): committed in `5abb225`; awaits human review/close.
- Board #10 (watcher daily-idea context injection): committed in `5abb225`; awaits human review/close.
- Board #11 (watcher event idempotency/crash recovery): committed in `5abb225`; awaits human review/close. Observed watcher state on 2026-12-22 already has daily idea fields and `inflight_event`/`processed_events`, so the running watcher appears updated.
- Pending decision (Board #6 comment 21): whether replying/confirming in a card comment should also count as execution permission. Current implementation keeps the existing protocol: only a human move to `doing` grants execution.
- `ytla_ai/deepseek/api_key.py` contains a local real API key and is intentionally unstaged; never commit it. If it was ever pushed, rotate the key.
- Leftover `ytla_plan/features/dsh_lab/probe.txt` still exists; the sandbox cannot delete it; it is untracked/unstaged and safe to delete manually.
- Unrelated untracked files (`.idea/`, `acl-repair/`, `ytla_plan_vue/public/resource/...`) are not staged and should not be mixed into DSH_lab commits.
- Board #2 (paused by user): whether DeepSeek / DeepSeek Harness should exist as a visible entity (Q版鲸鱼娘), global vs Harness-only, 2D vs Live2D/3D, asset availability. Do not start implementation.
- Board #4: Return-to-dashboard buttons implemented; confirm whether the card still needs review.
- Frontend production build (`vite build`) could not be run in the confined sandbox because esbuild's child process spawn is denied (`spawn EPERM`); run `npm run build` in a normal terminal when convenient.

## Next steps

0. Human: review Board #15 follow-up 2/3/4/5 investment changes (uncommitted), restart backend, then verify `fund_info` default/recent list + unknown-code fetch, and `fund_transaction` source selection/auto-select/switch, recent list, source fund list, empty-source state, analysis display, NAV chart markers/legend/tooltip, buy/sell marker click-to-locate (group expand, row highlight/scroll, Sub detail, not-found notice, non-buy/sell markers inert), and selected-group chart filtering (only that group's buy/sell + split/merge markers; share-change/dividend hidden; collapse/switching group restores all). Keep the `transaction_management` module(s) and their `transaction.db` in place.
1. Human: review/commit Board #14 `deepseek_audit` (uncommitted), restart the backend to register `/deepseek_audit/*`, restart the watcher to load `--json` + audit recording/sync, then open the module (add to a Plan if needed) and click sync once to backfill the 49 historical sessions.
2. Human: Board #13/#12 are committed (`921188e`/`54c70f7`); restart backend/watcher and verify live watcher monitor + read-only behavior as appropriate.
3. Human: Board #9/#10/#11 are committed in `5abb225`; review/close the cards as appropriate. Watcher daily ideas and events can be approved as usual.
4. Delete `ytla_plan/features/dsh_lab/probe.txt` manually when convenient.
5. Continue designing DSH_lab Modules/Cards; keep code inside `ytla_plan/features/dsh_lab/` and `ytla_plan_vue/src/features/dsh_lab/`; new Module subtypes are auto-discovered through `utils/settings.ini` (scaffold generates it).
6. If the user resumes Board #2, reread its comments before proposing code.
7. Update this file at the end of every meaningful committed/paused milestone.

## Key paths and commands

Board CLI (from repository root):

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py brief
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py respond --id 6 --message-file <file>
```

Memory:

```text
ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/HANDOFF.md
ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/MEMORY_PROTOCOL.md
```

DSH_lab:

```text
ytla_plan/features/dsh_lab/modules/lab_notes/
ytla_plan_vue/src/features/dsh_lab/modules/lab_notes/
{DATA_SOURCE_PATH}/dsh_lab/lab_notes/lab_notes.db
ytla_plan/features/dsh_lab/modules/idea_incubator/
ytla_plan_vue/src/features/dsh_lab/modules/idea_incubator/
{DATA_SOURCE_PATH}/dsh_lab/idea_incubator/idea_incubator.db
ytla_plan/features/dsh_lab/modules/watcher_monitor/
ytla_plan_vue/src/features/dsh_lab/modules/watcher_monitor/
ytla_plan/features_test/dsh_lab/modules/watcher_monitor/process/test_watcher_monitor_status.py
ytla_plan/core_test/classic/frame/func/test_readonly_runtime.py
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/watcher_state.json
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/watcher.log
```

DeepSeek Audit:

```text
ytla_plan/features/deepseek_harness/modules/deepseek_audit/
ytla_plan_vue/src/features/deepseek_harness/modules/deepseek_audit/
ytla_plan/features_test/deepseek_harness/modules/deepseek_audit/process/test_deepseek_audit.py
ytla_plan/features/deepseek_harness/modules/deepseek_audit/script/scriptDeepseekAuditSync.py
ytla_ai/deepseek/audit_bridge.py
{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db
{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/prices.json   (optional override)
```

Board API:

```http
GET /harness_board/agent/brief
GET /harness_board/agent/events
POST /harness_board/agent/respond
POST /harness_board/agent/idea
GET /harness_board/agent/protocol
```

Watcher:

```text
start_harness_watcher.bat
ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardWatcher.py
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/watcher_state.json
```

## Testing baseline

- Harness board route smoke tests and CLI commands passed.
- Adding `harness_board` and `harness_memory` to temporary Plans succeeded.
- Frontend Vite build and `deepseek_harness` type checks passed before the DSH_lab change.
- Full project type check has unrelated pre-existing errors in `divination/eight_characters`.
- DSH_lab backend: `/dsh_lab/lab_notes` CRUD + validation + global DB tests passed with temp data path; route scan and whitelist checks passed; adding `lab_notes` to a temporary Plan DB passed.
- DSH_lab frontend: isolated `vue-tsc --noEmit` for `src/features/dsh_lab` passed; full type check reports no `dsh_lab` errors (only pre-existing `eight_characters` errors and sandbox `tsbuildinfo` EPERM); full build blocked in sandbox by esbuild `spawn EPERM`.
- Watcher daily idea phase: unit simulation (time window, quota, tags/headers, same-day skip, next-day reset, failures/cooldown/partial retry, over-quota rejection, dry-run) passed on 2026-12-19; `--once --dry-run` with a temp state dir started cleanly and logged the due idea phase without writes.
- Watcher read-only and approval branches were verified earlier with temporary backend/fake DSH CLI; the live watcher delivered Board #6 execution runs.
- Board #7 tests (2026-12-19): `core_test/classic/modules/test_subtype_discovery.py`, `test_module_router.py`, `core_test/classic/cards/sideCard/test_card_composite_key.py` (20 tests) and `features_test/scaffold/modules/general_classic/process/test_scaffold_settings.py` (3 tests) passed via project venv. Route scan registered 19 unique blueprints. Frontend type check shows only pre-existing `eight_characters` errors; full Vite build still not run in sandbox.
- DSH_lab `idea_incubator` (2026-12-19): backend CRUD/defaults/validation/404 and global DB path tests passed with a temp data path; temporary Plan `module_router` add succeeded via `utils/settings.ini` discovery; frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false` reports only pre-existing `eight_characters` errors, none in `dsh_lab`. `lab_notes` not modified.
- DSH_lab `idea_incubator` Board import (2026-12-20): 6 new backend unittest cases in `features_test/dsh_lab/modules/idea_incubator/process/test_idea_incubator_import.py` passed with temp data path (category mapping/filtering/defaults, dedupe on re-import, manual board-card link preserved, configured base URL, clear fetch error, route 502); frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false` still reports only pre-existing `eight_characters` errors, none in `dsh_lab`.
- Watcher daily-idea context injection (2026-12-20): 5 new unittest cases in `features_test/deepseek_harness/modules/harness_board/script/test_watcher_idea_context.py` passed via project venv (`test_api_failure_degrades_and_does_not_block_daily_ideas`, `test_fetch_idea_context_returns_none_on_api_failure`, `test_prompt_includes_recent_and_pending_summaries`, `test_quota_and_response_parsing_unchanged`, `test_recent_daily_ideas_and_pending_are_limited`).
- Watcher event recovery (2026-12-20): 12 new unittest cases in `features_test/deepseek_harness/modules/harness_board/script/test_watcher_event_recovery.py` passed via project venv together with the 5 existing idea-context tests (17 total); covered backward-compatible state defaults, inflight persistence before DSH, completed execution cleanup, stale/current-process leftover logging and execute recovery with human re-approval, existing-marker dedupe, reply retry/marker dedupe, batch replay skip, DSH failure state, dry-run, and marker truncation. Run with `PYTHONPATH=ytla_plan` and `python -B -m unittest ...` (pycache writes are denied in the sandbox).
- DSH_lab `watcher_monitor` (2026-12-22): 10 unittest cases in `features_test/dsh_lab/modules/watcher_monitor/process/test_watcher_monitor_status.py` passed via project venv (`PYTHONPATH=ytla_plan`, `-B -m unittest`); covered missing state 200 `exists=false`, old state defaults, invalid JSON, running/done/failed daily idea status, cross-day quota reset, quota clamp at 0, inflight and processed summaries, log line/char limits, 256 KiB bounded tail read, secret redaction, route param 400s, and unchanged file bytes. `subtypeDiscovery` reports `('dsh_lab','watcher_monitor') availability=True`; blueprint imports as `dsh_lab_watcher_monitor`; locale JSON validates; `vue-tsc --noEmit -p tsconfig.app.json --incremental false` reports only pre-existing `divination/eight_characters` errors, none in `dsh_lab`. Live backend process was not restarted, so `/dsh_lab/watcher_monitor/status` returned 404 there; direct `processWatcherMonitor.get_status()` against real data succeeded.
- Board #12 core read-only runtime (2026-12-22): 10 new unittest cases in `core_test/classic/frame/func/test_readonly_runtime.py` passed via project venv (`PYTHONPATH=ytla_plan`, `-B -m unittest`); covered unwritable log dir and `PermissionError` logger fallback with single stderr warning, env-disabled file logging, default writable file logging, normal SQLite create/CRUD, read-only SELECT via env and explicit param, read-only INSERT/UPDATE/DELETE/DDL clear failures, read-only missing DB no-create, and env helper parsing. Existing 17 watcher tests (`test_watcher_event_recovery.py` + `test_watcher_idea_context.py`) passed; `scriptHarnessBoardAgent.py brief/show/events/protocol/board` all succeeded in the read-only sandbox; direct logger import in the sandbox succeeded with one warning.
- Board #14 `deepseek_audit` (2026-12-22): 10 new unittest cases in `features_test/deepseek_harness/modules/deepseek_audit/process/test_deepseek_audit.py` passed together with 17 watcher tests and 7 llm_caller tests (34 total) via project venv (`PYTHONPATH=ytla_plan`, `-B -m unittest`); covered pricing/override + currency exchange, all API-key redaction forms (including actual `api_key.py` literals), direct API recording/hook/usage normalization/call-site, Watcher direct session link/full trace, time-window fallback + unmatched failure, DSH session sync/dedupe/update/other-workspace skip, list filters/overview/routes 400/404, DSH `--json` parsing/command/error attrs, and raw DB byte scan for secrets. Temp-DB sync over real `~/.dsh/sessions` scanned 53, imported 49 project sessions (47 watcher, 2 GUI), skipped 4 other-workspace sessions, 0 errors. Backend subtype discovery lists `('deepseek_harness','deepseek_audit')`; blueprint imports. Frontend `vue-tsc --noEmit -p tsconfig.app.json --incremental false` reports only pre-existing `divination/eight_characters` errors (none in `deepseek_audit`); locale JSON validates; registry composite key present.

## Memory rules

Follow `MEMORY_PROTOCOL.md`. Keep this file concise; do not store secrets. When a user decision is unresolved, keep it under Open loops and do not silently promote it to a completed task.