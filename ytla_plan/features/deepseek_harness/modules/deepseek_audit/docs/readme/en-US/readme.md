# DeepSeek Audit backend module

Records every DeepSeek trigger in this project with full audit data:

1. **Watcher runs** (reply / execute / daily idea): exact session link from DSH `--json` `session` event; falls back to time-window matching marked `time_window`, or `unmatched`.
2. **DSH GUI sessions**: scans `~/.dsh/sessions` for sessions whose cwd is this project workspace (`D:\YTLA`), incremental import with historical backfill; other workspaces are ignored.
3. **Direct DeepSeek API calls**: hooks in `llm_caller` HTTP / OpenAI calls and `ytla_ai/deepseek/caller.py`, capturing messages, model, usage, errors, and call site. Historical direct calls cannot be backfilled.

### Stored content

- Task info: source, trigger type/reason, trigger events JSON, card ID/title, action, permission mode, timestamps, status, error.
- User fields: `user_name`, `user_kind`, `account_id`. Human side defaults to `Tsukuyomi Alice` (override via `DEEPSEEK_AUDIT_USER_NAME`); Watcher runs use `deepseek_harness`.
- Process content: full prompts, final answers, reasoning aggregate, per-API-call steps (reasoning, text, tool calls, full message, usage), and full trace events; no truncation or retention limit.
- Tokens & cost: uncached input, cache-hit input, output, cacheWrite, total, API call count; regional/model unit prices with per-run snapshot, original currency preserved, RMB displayed by default.
- Redaction: only API keys (`api_key.py` literals, `sk-...`, `DEEPSEEK_API_KEY=...`, bearer tokens) are replaced with `***`.

### Global database

```text
{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db
```

Tables: `DEEPSEEK_AUDIT_RUNS`, `DEEPSEEK_AUDIT_STEPS`, `DEEPSEEK_AUDIT_TRACE`.

### Pricing override

Defaults live in `const/constDeepseekAudit.py`; override with `{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/prices.json` using the same shape. All costs are estimates.
