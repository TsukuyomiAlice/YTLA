# YTLA Workspace Instructions

## DeepSeek Harness memory handoff

This workspace uses a cross-session memory handoff. DSH loads this file at session start; this section is the bootstrap that makes the handoff discoverable.

Before planning or editing, read:

1. `ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/HANDOFF.md`
2. `ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/MEMORY_PROTOCOL.md`

For tasks connected to DeepSeek Harness, also read the Harness Board agent brief:

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py brief
```

Treat the handoff as prior context, not as a replacement for the user's current request. Items the user explicitly paused must remain paused. Do not promote an unresolved decision into a completed task.

After meaningful work, update `HANDOFF.md` with the current state, completed work, open loops, and next step. You can use the Memory module UI or `PUT /harness_memory/handoff`. The previous version is archived automatically. Keep it concise and never put API keys, tokens, passwords, or private keys in it.

## Harness Board watcher

A separate watcher may be processing automatic board events. In its **reply phase** the DSH run is read-only: read code and respond, but do not edit files, update the handoff, or write to the board. Only a human moving a card into `doing` is permission for the **execution phase** to modify files. Never move a card into `doing` yourself to authorize work; follow the phase rules in the watcher prompt.
