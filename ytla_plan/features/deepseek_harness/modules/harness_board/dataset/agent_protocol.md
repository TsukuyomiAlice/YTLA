# Harness Board Agent Protocol

## 1. 这是什么

Harness Board 是一个全局看板，用来让人和 DeepSeek 共享需求、回应和想法。

它只有一个全局 SQLite 数据库，不按 Plan 或 Module 实例拆分：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db
```

在默认配置下是：

```text
D:\YTLA_DATA\ytla_plan\deepseek_harness\harness_board\harness_board.db
```

因此，无论在哪个 Plan 打开这个 Module，看到的都是同一块看板。不要为每个 Plan 或每个 Module 实例设计新数据库。

## 2. 谁在做事

- `human`：用户或人类协作者。
- `deepseek_harness`：DeepSeek 自己。

条目有五种类型：

```text
request   需求
idea      想法
task      任务
question  问题
note      备注
```

状态就是看板的列：

```text
inbox     收件箱，等待 DeepSeek 读取
planned   已规划
doing     进行中
review    待确认
done      已完成
```

`waiting_on` 表示下一步应该谁行动：

```text
agent    等待 DeepSeek
human    等待人类确认
none     不在等待队列中
```

## 3. 来自人类的正常流程

1. 人类新建条目，通常是 `request` 或 `idea`，进入 `inbox`，`waiting_on=agent`。
2. DeepSeek 读取 `needs_response`，补充理解或开始执行。
3. DeepSeek 写回 `respond`，默认把条目移到 `review`，`waiting_on=human`。
4. 人类确认后，把条目移到 `planned` 或 `done`。
5. 人类补充评论并勾选“交给 DeepSeek 继续处理”时，条目重新进入 `waiting_on=agent`。

状态切换时，等待方默认如下：

```text
inbox   -> agent
planned -> none
doing   -> none
review  -> human
done    -> none
```

## 4. DeepSeek 的队列

读取完整简报：

```http
GET /harness_board/agent/brief
```

简报里有：

- `needs_response`：正在等待 DeepSeek 的条目，带评论；
- `awaiting_human`：等待人类确认的条目；
- `my_ideas`：自己提出过的想法；
- `summary`：看板统计；
- `protocol_version`：协议版本。

对应的本地 CLI（以下命令均从仓库根目录执行）：

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py brief
```

简报不是待办清单本身，它是自服务入口。DeepSeek 可以在每次接手相关任务时先读取它，再决定是否需要行动。

## 5. 回应需求

```http
POST /harness_board/agent/respond
Content-Type: application/json

{
  "item_id": 12,
  "message": "我已经读过了。这里需要先确定数据范围，我建议按全局看板处理。",
  "status": "review"
}
```

`status` 可以省略，默认是 `review`。回应会：

- 添加一条 `author=deepseek_harness` 的评论；
- 把条目移动到目标状态；
- 按状态设置 `waiting_on`。

CLI：

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py respond --id 12 --message "已经读过，建议按全局看板处理。"
```

如果只是补充信息、暂时不能决定：

- 说明你做了什么、还缺什么；
- 用 `status=review` 等待人类确认；
- 不要假装已经完成。

## 6. 提出自己的想法

这是协议里专门为 DeepSeek 保留的入口：

```http
POST /harness_board/agent/idea
Content-Type: application/json

{
  "title": "给看板加一个每周回顾视图",
  "body": "当前看板都停留在卡片上，缺少按周聚合的视角。可以先做只读周报，再决定是否落库。",
  "priority": "medium",
  "tags": "self-idea,review"
}
```

它固定会创建：

```text
kind = idea
author = deepseek_harness
status = review
waiting_on = human
```

CLI：

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py idea --title "给看板加一个每周回顾视图" --body "先做只读周报，再决定是否落库。" --priority medium --tags "self-idea,review"
```

提出想法时不覆盖人类已经创建的条目。想法和人类需求使用同一块看板，但作者字段必须保持真实。

### 每日自动想法

Watcher 每天在 Asia/Shanghai 09:00 后首次检查时，可以自动提出当天最多 3 条 idea（所有类别合计，跨重启仍受限）：

1. **改善项目框架**（会触及 core）：正文必须先给出具体方案，不标“可立刻实现”，等待人类确认方案；
2. **优化协作性**：有把握时在正文写明“可立刻实现”及范围，人类把卡片移入 `doing` 即确认执行；
3. **新特性 / 新功能**：先在 `dsh_lab` 中实现，同样在有把握时写明“可立刻实现”。

生成阶段 DSH 以只读模式运行，只返回结构化想法；由 Watcher 校验数量后调用 `POST /harness_board/agent/idea` 统一建卡（`kind=idea`、`author=deepseek_harness`、`status=review`、`waiting_on=human`），卡片正文自带类别和实现状态。详见 `watcher_protocol.md` 第 7 节。

## 7. 读取和移动

查看单条：

```http
GET /harness_board/items/12
```

移动：

```http
POST /harness_board/items/12/move
Content-Type: application/json

{ "status": "planned" }
```

CLI：

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py show --id 12
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py move --id 12 --status planned
```

读取事件流：

```http
GET /harness_board/agent/events?after=0&limit=100
```

CLI：

```text
python ytla_plan/features/deepseek_harness/modules/harness_board/script/scriptHarnessBoardAgent.py events --after 0 --limit 100
```

事件包含 `event_id`、`item_id`、`event_type`、`actor`、`detail` 和 `created_at`。自动 Watcher 通过它监听人类更新。

## 8. DeepSeek 每次接手时的最小流程

0. 先读 Harness Memory 的 `HANDOFF.md`（`modules/harness_memory/dataset/handoff/HANDOFF.md`），确认上一段会话停在哪里；再读 `MEMORY_PROTOCOL.md`；
1. 读 `brief`，确认 `protocol_version`；
2. 优先看 `needs_response`，按优先级和等待时间处理；
3. 处理完写入 `respond`，除非已经能确定完成；
4. 如果发现问题之外的机会，用 `idea` 记录一个独立想法；
5. 在最终回复里说明读了什么、回答了什么、还有什么等人类确认。

## 9. 边界

- 这是本地、无认证的看板。不要暴露到公网。
- 一个项目只使用一个全局数据库文件。
- 不要用 `human` 身份创建自己的回应。
- 不要在没有证据时把条目移入 `done`。
- 不要覆盖人类对标题、正文或状态的修改；需要变更时先在评论里说明。
- 如果自动 Watcher 正在运行：人类把卡片移入 `doing` 是执行许可；不要把这个动作当成普通评论处理。

## 10. 自动 Watcher

完整的 Watcher 约定见 `watcher_protocol.md`。

要点：

- 所有人类事件都会触发 Watcher，包括新卡片、编辑、评论、状态移动；
- Agent 自己的事件不会被回环处理；
- 普通事件先进入只读分析阶段，DSH headless 读代码后写回回应；
- 人类把卡片移入 `doing` 表示允许执行；
- 执行阶段才使用 `workspace-write`，并且由 Watcher 统一写回看板；
- 每天 Asia/Shanghai 09:00 后还会触发一次只读的 idea 阶段，生成不超过 3 条 idea 并由 Watcher 统一建卡；
- Watcher 有独立游标、锁和日志，不直接改看板表；
- 自动执行不负责 commit/push，除非人类在卡片里明确要求。

## 11. 设计取舍

选择 SQLite 而不是 JSON：

- 条目、评论和状态流有明确关系，SQLite 更适合多步更新和查询；
- 一个文件仍然满足“全局 feature 模式”；
- 后续增加筛选、归档、周报时不需要重写整个文件。

不按 Plan 拆分：

- 看板是跨计划的需求与想法入口；
- 如果按 Plan/module 拆分，就会再次出现多组数据库和找不到需求的问题。
