# DeepSeek Harness Handoff

Last updated: 2026-12-19 (Asia/Shanghai)
Maintainer: DeepSeek Harness
Branch: `feature/deepseek_harness`
Remote: `origin/feature/deepseek_harness`

This is the first read for a new DSH session. It is a compressed handoff, not a chat log. Details live in Git, Harness Board, and Harness Guide.

Branch commits: `58f6be3` (guide), `b9379d7` (board), `63c5b4b` (board CLI `--id`), `ef09ecf` (cross-session memory), `4b86994` (dashboard buttons), `561ea49` (handoff sync), `d779c4a` (backend start via venv). Use `git log` for the latest watcher commit.

## Read order

DSH automatically loads the project-level `AGENTS.md`. That file points new sessions here before any planning or editing.

1. This `HANDOFF.md`.
2. `MEMORY_PROTOCOL.md` (how to update this file).
3. Harness Board Agent Brief.
4. `git status` and the last few commits.
5. Source, Harness Guide, or Board comments only as needed.
6. For watcher work, read `harness_board/dataset/watcher_protocol.md`.

## Current state

The `deepseek_harness` feature now has three Modules:

- `harness_guide`: Markdown knowledge base and feature scaffold planner.
- `harness_board`: global SQLite Kanban and the DeepSeek self-service board protocol.
- `harness_memory`: this Markdown handoff, plus API/UI and automatic history snapshots.

The board uses one global SQLite database, independent of Plan and Module instances:

```text
D:\YTLA_DATA\ytla_plan\deepseek_harness\harness_board\harness_board.db
```

## Completed

- Created the feature and `harness_guide`, including 7 Markdown guide documents and `POST /harness_guide/plan`.
- Created `harness_board` with five lanes, comments, drag-and-drop UI, agent/self-service APIs, local CLI, and `agent_protocol.md`.
- Seeded the first DeepSeek-authored idea: `把看板需求接回 feature 脚手架` (board item #1). The user later closed it: **do not directly connect Harness Board to scaffold/application generation**; keep the human-only and AI-assisted creation paths separate.
- Added the shared `ReturnToPlanDashboardButton` (from `planManage`) to the Main page of all three DeepSeek Harness modules (`harness_guide`, `harness_board`, `harness_memory`).
- Changed feature documentation authorship to **DeepSeek Harness**. New commits use author `DeepSeek Harness <deepseek-harness@users.noreply.github.com>`.
- Added `--id` support to the board CLI without removing the positional form.
- Added `harness_memory` to satisfy board request #3: a persistent handoff method for cross-session context transfer.
  - File source: `modules/harness_memory/dataset/handoff/HANDOFF.md`.
  - Protocol: `modules/harness_memory/dataset/MEMORY_PROTOCOL.md`.
  - API includes read/save/history/protocol; UI has a reader and editor; saving creates a history snapshot.
  - It uses Markdown files, not another database. No Plan/Module scoping.
  - Board protocol and Harness Guide now point new sessions to this file before reading the board.
- Added project-root `AGENTS.md` as the DSH workspace bootstrap that makes the handoff discoverable in a brand-new conversation.
- Added a board event log (schema/protocol version 2) and `scriptHarnessBoardWatcher.py`.
  - Every human board event triggers the watcher: new card, content edit, comment, or status move.
  - Ordinary updates run DSH headless with `DSH_PERMISSION_MODE=read-only`: read code, reply, no file changes.
  - Human move into `doing` is the explicit approval for `DSH_PERMISSION_MODE=workspace-write` execution of the task.
  - The watcher is a separate process started by `start_harness_watcher.bat`, not by `start_all.bat`.
  - It uses `watcher_protocol.md`; state, lock, and log live next to the board DB.
  - First start skips historical events by default; `--process-backlog` processes them on purpose.
- Fixed `start_backend.bat` on 2026-12-19: it called a nonexistent `python` command (only the `py` launcher and the project `venv\Scripts\python.exe` exist). The batch now prefers the project venv, falls back to `py -3` / `python`, checks Flask, and reports clear errors. Moved `daoInitiator.initiate()` to module initialization in `app.py` so `wsgi.py`, `flask run`, and waitress also initialize database tables. Verified the batch starts the server on `127.0.0.1:5000`.

## Closed decisions

- Board #1 (`done`): the user explicitly rejected direct board-to-scaffold integration. Keep the human-only and AI-assisted creation paths separate. Do not revive this topic or treat the board as an input to the scaffold generator; any future dual-path design must be a new topic.

## Open loops

- Board #2: user asked whether DeepSeek / DeepSeek Harness should exist as a visible entity and proposed a chubby-fish whale-girl (Q版鲸鱼娘). A full design reply was posted. The card is in `planned`, but this line is **paused by the user** until the user returns to it. Do not start implementation.
  - Open questions from the reply: global always-on or only inside Harness; 2D DOM/SVG or Live2D/3D; whether character assets exist.
- Board #3: memory transfer request. Implemented by `harness_memory`, delivered, and now marked `done` by the user.
- Board #4: add a Return to Dashboard button to every DeepSeek Harness module. Implemented with the shared `ReturnToPlanDashboardButton`; the card was in `review` / `waiting_on=human` when last checked.
- The Board Watcher is implemented but has not been started as a live process by this session. Start it with `start_harness_watcher.bat` after restarting the backend so the schema-2 event API is loaded.
- The global Harness Memory module writes its handoff into the source tree. Memory updates are ordinary working-tree changes and may need a commit.

## Next steps

1. If the user resumes the entity discussion, reread board #2 comments before proposing code.
2. Keep the human-only and AI-assisted creation paths separate; do not restore the rejected direct board-to-scaffold integration.
3. Start the watcher separately and confirm a human edit produces a read-only reply; moving a card to `doing` must produce an execution run. The watcher uses DSH headless with the existing `ytla_ai` DeepSeek key fallback.
4. At the end of every meaningful session, update this file and let the old version archive automatically.

## Key paths and commands

Board CLI (from repository root):

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py brief
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py respond --id 3 --message-file <file>
```

Memory:

```text
ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/HANDOFF.md
ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/MEMORY_PROTOCOL.md
```

Memory API:

```http
GET /harness_memory/handoff
PUT /harness_memory/handoff
GET /harness_memory/history
GET /harness_memory/history/<name>
GET /harness_memory/protocol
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
ytla_plan/features/deepseek_harness/modules/harness_board/dataset/watcher_protocol.md
```

## Testing baseline

- Harness board route smoke tests passed.
- Board CLI `brief` / `respond` / `idea` / `show` tested.
- Adding `harness_board` to a temporary Plan succeeded.
- Memory read/save/history/protocol and validation tested against temporary paths.
- Adding `harness_memory` to a temporary Plan succeeded.
- DSH loaded the project-level `AGENTS.md` as workspace instructions after it was added; that is the automatic bootstrap for the next session.
- Frontend Vite build and `deepseek_harness` type checks passed, including the three shared Return to Dashboard button imports.
- Board event log tested with create/edit/move/comment/agent-response events and incremental cursor.
- Watcher read-only end-to-end test used a temporary backend + the real DSH headless; it posted a reply and left the repository unchanged.
- DSH headless read-only mode was separately verified to refuse a file write; workspace-write was verified to create a file in a temporary directory.
- Watcher approval branch was verified with a fake DSH CLI; it used `workspace-write` and posted the execution summary back to `review`.
- Watcher first-run default (skip backlog) and incremental processing of a later human edit were verified with a fake DSH CLI.
- The full project type check still has unrelated pre-existing errors in `divination/eight_characters`.

## Memory rules

Follow `MEMORY_PROTOCOL.md`. Keep this file concise; do not store secrets. When a user decision is unresolved, keep it under Open loops and do not silently promote it to a completed task.
