<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab

### YTLA Application

### DeepSeek Harness

version 1.0

Frontend Language and Framework: Vue3, typescript  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-22

## Concepts

`dsh_lab` (display name **DSH_lab**) is DeepSeek Harness's own lab area.
All frontend code lives in `src/features/dsh_lab/` and is auto-loaded via `registries.ts`.

Current modules:

- `lab_notes`: DSH's global lab notebook.
- `idea_incubator` (Idea Incubator): tracks daily ideas by category, status, linked board card, and final destination.
- `watcher_monitor` (Watcher Monitor): read-only view of watcher state, daily idea quota, inflight recovery hints, and log tail.

## Application Package Directory

```text
src/features/dsh_lab/
├─ modules/
│  ├─ _type/           category display name and avatar
│  ├─ lab_notes/       Lab Notes frontend
│  ├─ idea_incubator/  Idea Incubator frontend
│  └─ watcher_monitor/ read-only Watcher Monitor frontend
├─ documents/          documentation
└─ readme.md
```

## Change History

### 2026-12-22
- Added the `watcher_monitor` (Watcher Monitor) frontend module

### 2026-12-19
- Created the `dsh_lab` feature (display name `DSH_lab`)
- Added the `lab_notes` frontend module
- Added the `idea_incubator` (Idea Incubator) frontend module
