# Harness Memory Protocol

## 1. 目的

DeepSeek Harness 会在不同的 DSH 对话之间中断。`HANDOFF.md` 是下一次对话读取记忆的第一入口。

它不是聊天记录，也不是 Git 提交日志的替代品。它只保存下次继续工作所需的压缩状态：

- 现在做到哪里；
- 哪些事已经完成；
- 哪些事还在等用户决定；
- 下次应该先读什么、先做什么；
- 关键路径和命令。

## 2. 文件位置

当前交接文档：

```text
ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/HANDOFF.md
```

历史快照目录：

```text
ytla_plan/features/deepseek_harness/modules/harness_memory/dataset/handoff/history/
```

它是一份普通 Markdown 文件，不需要启动服务就能读取。Harness Memory Module 只是给它提供 API 和界面。

## 3. 新会话的读取顺序

DSH 会在项目级加载仓库根目录的 `AGENTS.md`。`AGENTS.md` 负责把新会话引导到这份交接文档，因此不需要依赖“上一段对话的记忆”。

在开始处理 DeepSeek Harness 相关任务前，按这个顺序读取：

1. `HANDOFF.md`（本协议旁边的当前交接）；
2. 本协议（了解如何更新）；
3. Harness Board 的 Agent Brief；
4. `git status` 和最近几条提交；
5. 只有需要时再打开具体源码和 Harness Guide 文档。

对应 API：

```http
GET /harness_memory/handoff
GET /harness_board/agent/brief
```

对应的 Board CLI：

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py brief
```

读取顺序的意义是：先知道上一段会话停在哪里，再去看新的需求，不把新需求当成从零开始。

## 4. 什么时候更新

以下节点必须更新：

- 完成一组有意义的代码或文档改动后；
- 帮用户做完一个看板需求后；
- 做了一半、需要下次继续时；
- 发现方向变化或用户暂停某条线时；
- 回复完需求、准备结束会话时。

不要每个小步骤都写。交接记录只保留对“下一次继续”有用的内容。

## 5. 更新格式

至少保持这些部分：

```text
Last updated
Maintainer / branch

## Current state
## Completed
## Open loops
## Next steps
## Read order
## Key paths and commands
```

规则：

- 开头写更新日期；
- 写清当前分支和最近的提交，别写“刚刚完成”但下次不知道是哪个分支；
- “Open loops”必须包含等待人类决定的事项和明确暂停的事项；
- 已解决的事项从 Open loops 移除，或者移到 Completed；
- 保持短小，细节放到 Harness Guide 文档或 Board 卡片里；
- 不要把大段日志、完整聊天记录或重复代码复制进来。

## 6. 保存和历史

保存方式：

- 界面：Harness Memory Module 的右侧编辑器；
- API：

```http
PUT /harness_memory/handoff
Content-Type: application/json

{ "content": "# DeepSeek Harness Handoff\n..." }
```

每次保存且内容发生变化时，旧版本会自动复制到 `history/`，命名是 UTC 时间戳。历史不会自动删除。

如果保存失败（例如只读文件系统），当前内容不应假装保存成功；先检查错误信息。

## 7. 不能写进交接文档的内容

- API key、token、密码、私钥；
- 完整的个人身份信息；
- 无法公开的财务或账号数据；
- 大量无用的原始日志。

交接文档在仓库内，未来可能被提交或分享。

## 8. 用户决定优先

如果用户暂停了某条线，比如“实体/鲸鱼娘先放一边”，交接文档必须明确写：

```text
Paused: ...；等待用户决定：...
```

不要把暂停的事项自动推进，也不要把用户还没回答的设计问题写成已确定。

## 9. 记忆的边界

记忆文档不替代：

- 源码和 Git 历史；
- Harness Board 的需求和评论；
- Harness Guide 的方法文档。

它只负责把人、代码库、看板和下一次对话之间的“接缝”写清楚。

## 10. 恢复

如果当前 `HANDOFF.md` 丢失或为空：

1. 查 `history/` 里最新的文件；
2. 用 `GET /harness_memory/history` 看列表；
3. 用 `GET /harness_memory/history/<文件名>` 读内容；
4. 对照 Board Brief 和 Git 状态后恢复当前交接。
