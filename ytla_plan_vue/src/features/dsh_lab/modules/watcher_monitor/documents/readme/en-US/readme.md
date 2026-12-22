<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab - watcher_monitor

### YTLA Application Feature

### DeepSeek Harness

version 1.0

Frontend Language and Framework: Vue3, typescript  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-22

## Concepts

`watcher_monitor` (Watcher Monitor) is the frontend of the third experimental
module in DSH_lab. It shows Harness Board watcher state in read-only mode:
the state file, today's daily idea phase and remaining quota, event cursor,
inflight recovery hint, processed event stats, and the log tail.

The main area shows:

- whether the state file exists, last update time, and last poll time;
- the last event cursor (`last_event_id`);
- today's (Asia/Shanghai) daily idea phase status, today's created count, and remaining quota;
- a leftover inflight event summary and recovery hint (action, item, event IDs, start time, age, run_id, pid, fingerprint);
- processed event count and latest processing time;
- a collapsible log tail area (selectable 50 / 100 / 200 lines) and a refresh button.

All data comes only from `GET /dsh_lab/watcher_monitor/status`.
The frontend reads no local files, writes no watcher state or logs, and never
starts or stops the watcher. The side panel explains the read-only boundary and
data sources.

## Feature Package Directory

```text
watcher_monitor/
├─ avatar/        module avatar
├─ components/    Main / Sub pages
├─ definitions/   type definitions
├─ flows/         FlowManager
├─ locales/       zh / en messages
├─ registries/    module registration
├─ services/      /dsh_lab/watcher_monitor API
├─ stores/        Pinia state
└─ utils/         time and age formatting
```

## Change History

### 2026-12-22
- Added the Watcher Monitor frontend module: main view with state, quota, cursor, inflight, processed events, and collapsible log tail; added avatar, locales, registration, and docs
