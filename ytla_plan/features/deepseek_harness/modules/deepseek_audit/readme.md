<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness - deepseek_audit

### DeepSeek Audit

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-22

## 概念

记录本项目内所有触发 DeepSeek 的场合：

- Watcher headless 运行（reply / execute / 每日 idea），通过 DSH `--json` 事件流精确关联 session，失败时按时间窗口回退；
- 本工程工作区的 DSH GUI 会话，从 `~/.dsh/sessions` 增量导入，支持历史回填；
- 项目内直接调用 DeepSeek API 的代码路径（`llm_caller` 的 HTTP/OpenAI 调用与 `ytla_ai/deepseek/caller.py`）。

每条运行保存任务/触发原因、触发事件、user（预留 account）、完整提示词、推理与执行轨迹、每次 API 调用的 token（未命中缓存 / 命中缓存 / 输出 / cacheWrite）、API 调用次数、区域价格快照与估算费用（保留原币种并默认按 RMB 展示）。写入前仅对 API key 脱敏为 `***`。

## 全局数据库

```text
{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db
```

表：

- `DEEPSEEK_AUDIT_RUNS`：运行汇总、任务/触发信息、user、token 合计、费用快照；
- `DEEPSEEK_AUDIT_STEPS`：每次 API 调用/step 的 usage、思考、文本、工具调用、完整消息；
- `DEEPSEEK_AUDIT_TRACE`：按顺序保存的完整 DSH 事件/直接 API 请求响应轨迹。

## 价格表

默认内置区域价格表（每百万 token，区分命中缓存/未命中缓存/输出/cacheWrite），可在以下文件覆盖：

```text
{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/prices.json
```

每条运行会保存当时使用的单价与汇率快照，历史费用不会随调价变化；金额均为估算值。

## API

- `GET /deepseek_audit/health`
- `GET /deepseek_audit/overview`
- `GET /deepseek_audit/runs`（支持 `source/status/model/user/item_id/started_after/started_before/q/limit/offset`）
- `GET /deepseek_audit/runs/<run_id>`（含完整 steps 与 trace）
- `POST /deepseek_audit/sessions/sync`（增量导入 DSH 会话，`{"force": false}`）
- `GET /deepseek_audit/pricing`

## 手动同步

```text
python ytla_plan/features/deepseek_harness/modules/deepseek_audit/script/scriptDeepseekAuditSync.py
```

## 脱敏

写入前会移除 `ytla_ai/deepseek/api_key.py` 中的实际密钥值、环境变量 `DEEPSEEK_API_KEY`、`sk-...`、`DEEPSEEK_API_KEY=...` 与 Bearer token，统一替换为 `***`。
