<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab - watcher_monitor

### YTLA Application Feature

### DeepSeek Harness

version 1.0

Backend Language and Framework: Python-Flask  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-22

## Concepts

`watcher_monitor` (Watcher Monitor) is the third experimental module in DSH_lab:
it shows Harness Board watcher status in a strictly read-only way so humans can
verify the event cursor, today's daily idea phase and quota, inflight recovery
state, and the log tail.

It stores no data and is not split per Plan or Module instance. Data comes only from:

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/watcher_state.json
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/watcher.log
```

## Field sources

| Response field | Source |
|---|---|
| `exists` | Whether `watcher_state.json` exists; when missing the endpoint returns 200 with `exists=false` and defaults |
| `parse_error` | Explanation when the state file exists but cannot be read/parsed; fields fall back to defaults |
| `last_event_id`, `updated_at`, `last_poll_at` | Same-named fields in `watcher_state.json` |
| `last_idea_date`, `idea_status`, `idea_count`, `idea_item_ids`, `idea_attempt_at` | Daily idea state fields in `watcher_state.json` |
| `daily_idea` | Display data computed for the current Asia/Shanghai (UTC+8) date: `is_today`, `today_status`, `today_count`, `remaining_quota = max(0, 3 - today_count)`; on a new day `today_count=0`, `today_status=not_started`, and remaining quota resets to 3 |
| `inflight_event` | Summary of `inflight_event` (`run_id`, `pid`, `event_id`, `event_ids`, `item_id`, `action`, `started_at`, `fingerprint`, `age_seconds`); the raw `events` array is not returned |
| `processed_events` | Number of `processed_events` entries (`count`) and the latest `processed_at` (`last_processed_at`) |
| `log_tail` | Optional `watcher.log` tail: existence, requested/returned line counts, shortened lines, limits, and log lines |

Older state files missing `inflight_event`, `processed_events`, or daily idea
fields use defaults (`null` / `[]` / 0) without raising errors.

## Read-only boundary

- Does not read Harness Board SQLite tables and does not call any board write API.
- Does not write `watcher_state.json`, `watcher.log`, lock files, or any other file; a missing state file is never created.
- Does not start, stop, or restart the watcher and never takes `watcher.lock`.
- `daily_idea.remaining_quota` is display-only; the watcher still enforces the real daily cap (3) when it writes state.
- Does not read environment variables, `.env`, or `api_key.py`, and returns no credentials; common secret formats (`DEEPSEEK_API_KEY=...`, `sk-...`) are redacted from log lines before returning them.

## API

- `GET /dsh_lab/watcher_monitor/health`
- `GET /dsh_lab/watcher_monitor/status?log_lines=50`

`log_lines` is optional: default 50, allowed range 0-200, `0` disables log lines;
negative or non-integer values return 400; values above 200 are clamped to 200.

## Log tail truncation rules

1. Reads at most the last 256 KiB of `watcher.log` in binary read-only mode instead of loading a huge file.
2. If the file is larger than the window, the possibly partial first line is dropped; UTF-8 decode errors use replacement characters.
3. Returns at most the last `log_lines` lines (capped at 200).
4. A line longer than 500 characters is shortened to its first 499 characters plus `…` and counted in `shortened_lines`.
5. Common secret formats are redacted before the lines are returned.

## Feature Package Directory

```text
watcher_monitor/
├─ const/       path, quota, and log limit constants
├─ process/     read-only state parsing, quota calculation, and log tail reading
├─ routes/      /dsh_lab/watcher_monitor API
├─ utils/       AVAILABILITY
└─ readme.md
```

## Tests

```text
ytla_plan/features_test/dsh_lab/modules/watcher_monitor/process/test_watcher_monitor_status.py
```

Covers missing state file, old files missing fields, invalid JSON, today's daily idea
running/done/failed states, cross-day quota reset, inflight and processed_events summaries,
log line count/single-line length/redaction/read-window truncation, parameter validation,
and that calling the endpoint leaves every file byte-for-byte unchanged.

## Change History

### 2026-12-22
- Added the read-only Watcher Monitor module, status/log-tail endpoints, and tests
