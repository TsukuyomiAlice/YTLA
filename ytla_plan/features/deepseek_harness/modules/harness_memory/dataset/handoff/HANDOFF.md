# DeepSeek Harness Handoff

Last updated: 2026-12-20 (Asia/Shanghai)
Maintainer: DeepSeek Harness
Branch: `feature/deepseek_harness` (HEAD `b0fe51f`, PR #21 merged; Board #9/#10/#11 changes and this HANDOFF update are uncommitted in the working tree)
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

The `deepseek_harness` feature has three Modules:

- `harness_guide`: Markdown knowledge base and feature scaffold planner.
- `harness_board`: global SQLite Kanban and the DeepSeek self-service board protocol.
- `harness_memory`: Markdown handoff, plus API/UI and automatic history snapshots.

A separate feature `dsh_lab` (display name **DSH_lab**) exists as DeepSeek Harness's own lab area:

- Backend: `ytla_plan/features/dsh_lab/`; frontend: `ytla_plan_vue/src/features/dsh_lab/`.
- Internal type name is `dsh_lab`; UI display name is `DSH_lab`.
- First module: `lab_notes` (实验笔记), DSH's global lab notebook.
- Second module: `idea_incubator` (点子孵化器), global tracker for daily ideas: category, status, linked board card, target feature, notes, timestamps. Committed by the human in `28faf3d` and added to Plan DSH Lab (`plan_id=3`). Now also supports read-only one-click import from Harness Board daily-idea cards (`POST /dsh_lab/idea_incubator/ideas/import_board`), deduped by `board_card_id`, with a "从看板导入" main-view button (Board #9, uncommitted).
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
- Implemented Board #10 daily-idea prompt context injection (2026-12-20, uncommitted):
  - `scriptHarnessBoardWatcher.py`: added `BoardApi.board()` (`GET /harness_board/board`) and read-only context collection for recent `daily-idea` cards (title/category/status/date, limits 15, title truncation 80) and `idea` cards still `waiting_on=human` (limit 15). `build_idea_prompt` accepts an optional context and adds both summary sections; `maybe_handle_daily_ideas` fetches it before `run_dsh` and degrades to the base prompt on API/read failure. Quota, card creation, tags, and JSON output parsing unchanged.
  - Updated `watcher_protocol.md` section 7; added `features_test/deepseek_harness/modules/harness_board/script/test_watcher_idea_context.py` (5 unittest cases: prompt summaries/truncation/filtering, limits, API failure degradation without blocking, fetch failure None, quota/response parsing unchanged). All 5 passed via project venv.
- Implemented Board #9 Harness Board daily-idea import for `idea_incubator` (2026-12-20, uncommitted):
  - Backend `POST /dsh_lab/idea_incubator/ideas/import_board` reads `GET {base}/harness_board/board` read-only, filters `kind=idea` + `daily-idea` tag, maps `idea-framework/collaboration/feature` tags to categories (default `feature`), dedupes by `board_card_id`, creates `proposed` ideas with board ID, empty `target_feature`, and truncated body summary notes; returns imported/skipped/scanned counts. Base URL configurable via `HARNESS_BOARD_API_BASE` (default `http://127.0.0.1:5000`); board/network/format failures raise `IdeaIncubatorBoardError` -> HTTP 502 with clear message. Never modifies the board.
  - Frontend main view adds "从看板导入" button, shows imported/skipped notice or error, and refreshes list/stats.
  - Added backend tests `ytla_plan/features_test/dsh_lab/modules/idea_incubator/process/test_idea_incubator_import.py` (6 tests: filtering/category mapping/defaults, re-import dedupe, manually linked card skip, env base URL, fetch failure, route 502).
  - Readmes updated (backend root/zh/en, frontend root/zh/en).
- Implemented Board #11 Watcher event idempotency and crash recovery (2026-12-20, uncommitted):
  - `scriptHarnessBoardWatcher.py`: added `inflight_event` / `processed_events` state schema with load defaults, inflight write/clear around DSH, per-event processed skip, comment markers with event ids/fingerprint/outcome, reply dedupe, and `recover_inflight` (execute interruptions posted as review/waiting_on=human; reply retried only when comment missing).
  - Updated `watcher_protocol.md` sections 5, 6, 9, 11 for recovery semantics/state schema/limits.
  - Added `features_test/deepseek_harness/modules/harness_board/script/test_watcher_event_recovery.py` (12 tests: backward-compatible defaults, inflight-before-DSH + completion, interrupted execute recovery + re-approval, current-process/aged logging, existing-marker skip, reply retry/marker dedupe, batch replay skip, DSH failure state, dry-run, marker truncation). All 12 new + 5 existing watcher tests passed via project venv.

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

- **Restart the watcher** (`start_harness_watcher.bat`) so the updated code takes effect. The currently running process still has the old code. On its first poll after restart on 2026-12-19 (after 09:00), `last_idea_date` is unset, so it will run today's idea phase and create up to 3 idea cards.
- Board #8 (`idea_incubator`): code committed in `28faf3d` and merged via PR #21 (`1a1f1ac`, `b0fe51f`); awaits human review/close.
- Board #9 (`idea_incubator` Board import): implemented 2026-12-20 in the working tree (backend + frontend + tests + readmes); awaits human review and commit.
- Board #10 (watcher daily-idea context injection): implemented 2026-12-20 in the working tree; awaits human review and commit. Restart the watcher to load the updated prompt behavior.
- Board #11 (watcher event idempotency/crash recovery): implemented 2026-12-20 in the working tree; awaits human review and commit. Restart the watcher to load the new state/recovery behavior.
- Pending decision (Board #6 comment 21): whether replying/confirming in a card comment should also count as execution permission. Current implementation keeps the existing protocol: only a human move to `doing` grants execution.
- `ytla_ai/deepseek/api_key.py` contains a local real API key and is intentionally unstaged; never commit it. If it was ever pushed, rotate the key.
- Leftover `ytla_plan/features/dsh_lab/probe.txt` still exists; the sandbox cannot delete it; it is untracked/unstaged and safe to delete manually.
- Unrelated untracked files (`.idea/`, `acl-repair/`, `ytla_plan_vue/public/resource/...`) are not staged and should not be mixed into DSH_lab commits.
- Board #2 (paused by user): whether DeepSeek / DeepSeek Harness should exist as a visible entity (Q版鲸鱼娘), global vs Harness-only, 2D vs Live2D/3D, asset availability. Do not start implementation.
- Board #4: Return-to-dashboard buttons implemented; confirm whether the card still needs review.
- Frontend production build (`vite build`) could not be run in the confined sandbox because esbuild's child process spawn is denied (`spawn EPERM`); run `npm run build` in a normal terminal when convenient.

## Next steps

1. Human: review/commit Board #9 `idea_incubator` Board-import, Board #10 daily-idea context, and Board #11 watcher recovery changes (uncommitted), then restart the watcher to load the updated code.
2. Human: restart `start_harness_watcher.bat` if not already using updated code; verify daily idea cards and approve any that say `可立刻实现` by moving them to `doing`.
3. Delete `ytla_plan/features/dsh_lab/probe.txt` manually when convenient.
4. Continue designing DSH_lab Modules/Cards; keep code inside `ytla_plan/features/dsh_lab/` and `ytla_plan_vue/src/features/dsh_lab/`; new Module subtypes are auto-discovered through `utils/settings.ini` (scaffold generates it).
5. If the user resumes Board #2, reread its comments before proposing code.
6. Update this file at the end of every meaningful session.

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

## Memory rules

Follow `MEMORY_PROTOCOL.md`. Keep this file concise; do not store secrets. When a user decision is unresolved, keep it under Open loops and do not silently promote it to a completed task.