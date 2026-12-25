# agile/kanban Backend

多实例看板后端，每个 `agile/kanban` 模组实例（`plan_id + module_id`）对应一块独立看板，存储在全局 SQLite：

```text
{DATA_SOURCE_PATH}/agile/kanban/kanban.db
```

## 能力

- 首次进入必须初始化，范围五选一且确认后不可修改：通用、feature（`module_type`）、module type-subtype、card_type、card type-subtype。候选来自全局目录发现（`utils/settings.ini` 的 `AVAILABILITY`），不按 Plan 过滤，也不修改原 feature/module/card 数据。
- 条目、状态列、优先级、标签、评论、事件、拖拽所需接口与 Harness Board 对齐。
- 多看板 AI：设置页管理供应商/版本和多个 AI 实例（供应商 + 版本 + harness/API 类型 + 独立身份 + prompt + 触发规则 + 权限 + 凭据引用 + 默认响应 AI）。harness 类 AI 拥有 doing 授权后的工作区执行权限；API 类仅看板协作。`agent/claim` 以事件为单位保证同一事件只由一个 AI 响应。
- 条目迁移：复制/移动、单条/批量，完整携带条目字段、评论、事件历史、原始时间和作者；源和目标均支持 kanban 与现有 Harness Board，目标以 board 为单位可跨 Plan。移动时源看板隐藏/删除条目并保留 `KANBAN_TRANSFERS` 审计；目标缺少匹配 AI 时 `waiting_on` 降级为 `none` 并写事件。
- Harness Board 作为来源/目标时，通过其 process 层的导入导出函数交换数据，并扩展了作者校验与来源字段。
- 自动 Watcher 已扩展支持本模块：按 board 轮询 `GET /agent/events`，只接管已启用的 `instance_type=harness` AI（API 类留给外部调用方），按触发规则与默认响应 AI 选择候选，先 `POST /agent/claim` 再执行（普通事件只读回应，移入 `doing` 后 `workspace-write`）并通过 `POST /agent/respond` 以对应 `agent_identity` 写回。每个看板在 `watcher_state.json` 有独立游标/恢复状态；首次发现从游标 0 开始。

## API 前缀

`/agile/kanban/*`，蓝图为 `agile_kanban`。主要入口：

- `GET /options`（范围/供应商/卡类型发现）
- `POST /board`、`POST /init`、`PATCH /settings`
- `POST /items`、`GET/PATCH /items/<id>`、`POST /items/<id>/move`、`POST /items/<id>/comments`
- `GET/POST/PATCH/DELETE /ai_providers`、`/ai_agents`
- `GET /agent/brief`、`GET /agent/events`、`POST /agent/claim|respond|idea|comment|move`
- `GET /boards`、`GET /transfer_targets`、`POST /transfer`、`GET /transfers`

测试：`ytla_plan/features_test/agile/modules/kanban/process/test_kanban.py`、`ytla_plan/features_test/deepseek_harness/modules/harness_board/script/test_watcher_kanban.py`。
