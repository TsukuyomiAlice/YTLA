<p>
 语言
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_memory

### Harness Memory

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

一个面向 DeepSeek Harness 自己的记忆交接区域。

`HANDOFF.md` 不保存完整聊天，而是保留下一次会话继续工作所需的压缩状态。`MEMORY_PROTOCOL.md` 规定什么时候读、什么时候写、写什么。

## 文件

```text
dataset/handoff/HANDOFF.md         当前交接
dataset/handoff/history/           保存时自动生成的历史快照
dataset/MEMORY_PROTOCOL.md         读取和更新规则
```

## 边界

- 一个 feature 使用同一套 Markdown 文件，不按 Plan 或 Module 实例拆分；
- 不用它保存密钥、token 或大量原始日志；
- 人类决定和暂停任务必须写在 Open loops 中，不能被自动推进。

## 变更记录

### 2026-12-18
- 新建 Module
- 加入 HANDOFF.md、协议和快照 API
