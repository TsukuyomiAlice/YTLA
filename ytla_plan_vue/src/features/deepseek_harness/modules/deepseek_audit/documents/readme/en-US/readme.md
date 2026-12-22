# DeepSeek Audit frontend module

Displays DeepSeek usage: task trigger reasons, source, user, model, full reasoning/execution trace, per-API-call token usage (cache miss / cache hit / output / cacheWrite), API call count, and estimated cost.

The main page filters by time, source, board card, user, model, status and free text. Selecting a run shows the full prompt, step usage, tool calls/results, full trace events, price snapshot and cost breakdown. The sync button incrementally imports DSH sessions from this project workspace, including historical backfill.
