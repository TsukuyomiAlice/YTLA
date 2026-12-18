<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_memory

### Harness Memory

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

DeepSeek Harness 的跨会话记忆交接区。

- 当前交接是 `dataset/handoff/HANDOFF.md`；
- 记忆协议是 `dataset/MEMORY_PROTOCOL.md`；
- 保存时旧内容自动进入 `dataset/handoff/history/`；
- 不依赖数据库，Markdown 文件是唯一事实来源。

目的是让下一次 DSH 对话先用很短的时间读回：上次做到哪里、哪些事还没完成、下一步做什么。

## 特性包目录

```text
harness_memory/
├─ const/       文件位置与大小限制
├─ dataset/     HANDOFF.md、MEMORY_PROTOCOL.md、history/
├─ process/     读取、保存、快照和协议
├─ routes/      记忆 API
└─ ...
```

## API

- `GET /harness_memory/handoff`
- `PUT /harness_memory/handoff`
- `GET /harness_memory/history`
- `GET /harness_memory/history/<name>`
- `GET /harness_memory/protocol`

## 变更记录

### 2026-12-18
- 新建 Module
- 生成 HANDOFF.md 与记忆协议
- 加入保存和自动历史快照
