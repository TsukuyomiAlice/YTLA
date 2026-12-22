# DeepSeek 审计后端模块

记录本项目内所有触发 DeepSeek 的场合并保存完整审计轨迹：

1. **Watcher 运行**（reply / execute / 每日 idea）：通过 DSH `--json` 的 `session` 事件精确关联 session；无法获取时用时间窗口回退并标记 `time_window`，无法关联时标记 `unmatched`。
2. **DSH GUI 会话**：扫描 `~/.dsh/sessions` 中工作区为当前工程（`D:\YTLA`）的会话日志，支持历史会话增量回填；其他工作区不记录。
3. **直接 DeepSeek API 调用**：在 `llm_caller` 的 HTTP / OpenAI 调用与 `ytla_ai/deepseek/caller.py` 中采集 messages、model、usage、异常与调用位置；历史调用无法补齐，仅上线后记录。

### 记录内容

- 任务信息：来源、触发方式、触发原因、事件 JSON、卡片 ID/标题、动作、权限模式、时间、状态、错误。
- 用户字段：预留 `user_name`、`user_kind`、`account_id`。当前人类侧默认 `Tsukuyomi Alice`（可用 `DEEPSEEK_AUDIT_USER_NAME` 覆盖），Watcher 侧为 `deepseek_harness`。
- 过程内容：完整提示词、最终回答、推理汇总、每次 API 调用 step（思考文本、文本、工具调用、完整消息、usage）、完整事件轨迹；不截断、不设保留期限。
- Token 与费用：未命中缓存输入、命中缓存输入、输出、cacheWrite、合计、API 调用次数；按区域和模型单价估算，保存单价/汇率快照，保留原始币种并默认按 RMB 展示。
- 脱敏：仅 API key（`api_key.py` 实际值、`sk-...`、`DEEPSEEK_API_KEY=...`、Bearer token）替换为 `***`，其余内容完整保留。

### 全局数据库

```text
{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db
```

- `DEEPSEEK_AUDIT_RUNS`
- `DEEPSEEK_AUDIT_STEPS`
- `DEEPSEEK_AUDIT_TRACE`

### 价格覆盖

默认价格表在 `const/constDeepseekAudit.py`，可用 `{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/prices.json` 覆盖（字段结构同默认配置）。金额为估算值。

### 环境变量

| 变量 | 默认 | 含义 |
|---|---|---|
| `DEEPSEEK_AUDIT_USER_NAME` | `Tsukuyomi Alice` | 人类侧默认 user_name |
| `DEEPSEEK_AUDIT_REGION` | `cn` | 默认价格区域 |
| `DSH_HOME` | `~/.dsh` | DSH 会话日志根目录 |
| `HARNESS_WATCHER_AUDIT` | `1` | 设为 `0` 关闭 Watcher 写入审计 |
| `HARNESS_AUDIT_SYNC_INTERVAL` | `60` | Watcher 增量同步 DSH 会话的间隔秒数，`0` 关闭 |
