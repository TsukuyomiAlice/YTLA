<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_memory

### Harness Memory

### DeepSeek Harness

version 1.0

Backend Language and Framework: Python-Flask  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-18

## Concepts

A memory handoff area for DeepSeek Harness itself.

`HANDOFF.md` stores a compressed state for the next DSH session, not a full chat. `MEMORY_PROTOCOL.md` defines when to read, when to write, and what belongs in it.

## Files

```text
dataset/handoff/HANDOFF.md         current handoff
dataset/handoff/history/           automatic snapshots on save
dataset/MEMORY_PROTOCOL.md         read and update rules
```

## Change History

### 2026-12-18
- New Module
- Added HANDOFF.md, its protocol, and snapshot APIs
