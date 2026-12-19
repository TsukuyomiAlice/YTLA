# DeepSeek Harness Handoff

Last updated: 2026-12-19 (Asia/Shanghai)
Maintainer: DeepSeek Harness
Branch: `feature/deepseek_harness`
Remote: `origin/feature/deepseek_harness`

This is the first read for a new DSH session. It is a compressed handoff, not a chat log. Details live in Git, Harness Board, and Harness Guide.

Branch commits: `58f6be3` (guide), `b9379d7` (board), `63c5b4b` (board CLI `--id`), `ef09ecf` (cross-session memory), `4b86994` (dashboard buttons), `561ea49` (handoff sync), `d779c4a` (backend start via venv), `e58d3ee` (board watcher). Use `git log` for the latest commit.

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

A separate feature `dsh_lab` (display name **DSH_lab**) now exists as DeepSeek Harness's own lab area:

- Backend: `ytla_plan/features/dsh_lab/`; frontend: `ytla_plan_vue/src/features/dsh_lab/`.
- Internal type name is `dsh_lab`; UI display name is `DSH_lab`.
- First module: `lab_notes` (实验笔记), DSH's global lab notebook.
- Only core change outside the feature: appended `lab_notes` to `valid_subtypes` in `core/classic/modules/module/process/processModules.py`.
- Human accepted the result ("成了") on Board #6 and asked for it to be committed.

The Harness Board uses one global SQLite database:

```text
D:\YTLA_DATA\ytla_plan\deepseek_harness\harness_board\harness_board.db
```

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
- Verified backend: DB config discovery, route scan, whitelist, full notes CRUD/validation/404 tests, and adding `lab_notes` to a temporary Plan DB.
- Verified frontend: isolated `vue-tsc --noEmit` for `src/features/dsh_lab` passed; full type-check still only reports pre-existing `divination/eight_characters` errors.
- Watcher delivered the Board #6 execution-phase run and posted the result to the card in `review`; a follow-up approval trigger re-verified the implementation with no further code changes.
- On the 2026-12-19 commit-approval trigger (event 20), confirmed the DSH_lab change set and updated this handoff. No commit/push was performed because the watcher execution phase forbids git commit/push; staging was also blocked by the sandbox (`git add` could not create `.git/index.lock`). The human must stage and commit manually.

## Closed decisions

- Board #1 (`done`): human rejected direct board-to-scaffold integration. Keep human-only and AI-assisted creation paths separate; do not revive it.
- Board #6 design decisions confirmed by human: internal names use lowercase `dsh_lab` while display name is `DSH_lab`; use scaffold; DSH designs its own Modules/Cards; allow appending new Module subtypes to the core `valid_subtypes` whitelist as the single core touchpoint.

## Open loops

- Board #6: DSH_lab + `lab_notes` is accepted by the human but **not committed and not staged**: the automatic execution phase forbids commit/push, and `git add` was blocked by the sandbox (cannot create `.git/index.lock`). A human needs to stage and commit manually (suggested message: `feat(dsh_lab): add DSH_lab feature with lab_notes module`) and decide separately whether to push.
- `ytla_ai/deepseek/api_key.py` contains a local real API key and is intentionally left unstaged; never commit it. If it was ever pushed, rotate the key.
- Leftover `ytla_plan/features/dsh_lab/probe.txt`: the sandbox denied deleting it again (Windows file permissions); it is untracked/unstaged and safe to delete manually.
- Unrelated untracked files (`.idea/`, `acl-repair/`, `ytla_plan_vue/public/resource/...`) are not staged and should not be mixed into the DSH_lab commit.
- Board #2 (paused by user): whether DeepSeek / DeepSeek Harness should exist as a visible entity (Q版鲸鱼娘), global vs Harness-only, 2D vs Live2D/3D, asset availability. Do not start implementation.
- Board #4: Return-to-dashboard buttons implemented; confirm whether the card still needs review.
- Frontend production build (`vite build`) could not be run in the confined sandbox because esbuild's child process spawn is denied (`spawn EPERM`); run `npm run build` in a normal terminal when convenient.

## Next steps

1. Human: stage the DSH_lab paths manually (backend/frontend `dsh_lab`, `processModules.py` whitelist line, updated `HANDOFF.md` and history; exclude `api_key.py`, `probe.txt`, and unrelated untracked files), run `git commit`, and push if desired.
2. Delete `ytla_plan/features/dsh_lab/probe.txt` manually (or leave it untracked).
3. Agree with the human on what the next DSH_lab Module or Card should be; keep code inside `ytla_plan/features/dsh_lab/` and `ytla_plan_vue/src/features/dsh_lab/`.
4. If the user resumes Board #2, reread its comments before proposing code.
5. Update this file at the end of every meaningful session.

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
```

## Testing baseline

- Harness board route smoke tests and CLI commands passed.
- Adding `harness_board` and `harness_memory` to temporary Plans succeeded.
- Frontend Vite build and `deepseek_harness` type checks passed before the DSH_lab change.
- Full project type check has unrelated pre-existing errors in `divination/eight_characters`.
- DSH_lab backend: `/dsh_lab/lab_notes` CRUD + validation + global DB tests passed with temp data path; route scan and whitelist checks passed; adding `lab_notes` to a temporary Plan DB passed.
- DSH_lab frontend: isolated `vue-tsc --noEmit` for `src/features/dsh_lab` passed; full type check reports no `dsh_lab` errors (only pre-existing `eight_characters` errors and sandbox `tsbuildinfo` EPERM); full build blocked in sandbox by esbuild `spawn EPERM`.
- Re-verified on 2026-12-19 during the follow-up Board #6 execution trigger: backend routes + full `lab_notes` CRUD/validation/404 smoke test passed with a temporary data/log path; isolated `dsh_lab` type check passed.
- On the 2026-12-19 commit-approval trigger: confirmed backend running at `127.0.0.1:5000`; verified the intended change set (DSH_lab dirs, whitelist line, HANDOFF/history); staging failed with `.git/index.lock` Permission denied, so nothing was staged. No code changes, so no new code tests were needed.
- Watcher read-only and approval branches were verified earlier with temporary backend/fake DSH CLI; the live watcher delivered this Board #6 execution run.

## Memory rules

Follow `MEMORY_PROTOCOL.md`. Keep this file concise; do not store secrets. When a user decision is unresolved, keep it under Open loops and do not silently promote it to a completed task.
