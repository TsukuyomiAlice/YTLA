<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab - watcher_monitor

### YTLA特性

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-22

## 概念

`watcher_monitor`（Watcher 观测器）是 DSH_lab 的第三个实验模块：
以完全只读的方式展示 Harness Board Watcher 的运行状态，帮助人类确认游标、今日每日想法阶段与配额、inflight 恢复状态和日志尾部。

它不保存任何数据，也不按 Plan 或 Module 实例拆分。数据只来自：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/watcher_state.json
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/watcher.log
```

## 字段来源

| 响应字段 | 来源 |
|---|---|
| `exists` | `watcher_state.json` 是否存在；不存在时返回 200、`exists=false` 和默认值 |
| `parse_error` | 状态文件存在但无法读取/解析时的说明；字段回退为默认值 |
| `last_event_id`、`updated_at`、`last_poll_at` | `watcher_state.json` 同名字段 |
| `last_idea_date`、`idea_status`、`idea_count`、`idea_item_ids`、`idea_attempt_at` | `watcher_state.json` 每日想法状态字段 |
| `daily_idea` | 按 Asia/Shanghai（UTC+8）的今日日期计算的展示数据：`is_today`、`today_status`、`today_count`、`remaining_quota = max(0, 3 - today_count)`；跨日后 `today_count=0`、`today_status=not_started`、剩余配额恢复为 3 |
| `inflight_event` | `watcher_state.json` 中 `inflight_event` 的摘要（`run_id`、`pid`、`event_id`、`event_ids`、`item_id`、`action`、`started_at`、`fingerprint`、`age_seconds`），不返回原始 `events` 数组 |
| `processed_events` | `processed_events` 的条目数量 `count` 和最大 `processed_at`（`last_processed_at`） |
| `log_tail` | 可选读取的 `watcher.log` 尾部：是否存在、请求/返回行数、截断行数、上限和日志行 |

旧版状态文件缺少 `inflight_event`、`processed_events` 或每日想法字段时按默认值处理
（`null` / `[]` / 0），不会报错。

## 只读边界

- 不读取 Harness Board 的 SQLite 表，也不调用任何看板写入接口。
- 不写入 `watcher_state.json`、`watcher.log`、锁文件或任何其他文件；状态文件不存在时不会创建。
- 不启动、停止或重启 Watcher，也不获取 `watcher.lock`。
- `daily_idea.remaining_quota` 只用于展示，真正的每日上限（3 条）仍由 Watcher 在写入状态时强制执行。
- 不读取环境变量、`.env` 或 `api_key.py`，响应中不包含凭据；日志行返回前会对常见密钥格式（如 `DEEPSEEK_API_KEY=...`、`sk-...`）脱敏。

## API

- `GET /dsh_lab/watcher_monitor/health`
- `GET /dsh_lab/watcher_monitor/status?log_lines=50`

`log_lines` 为可选参数：默认 50；允许 0-200，`0` 表示不返回日志行；
负数或非整数返回 400；超过 200 按 200 截断。

## 日志尾部截断规则

1. 只以二进制只读方式读取 `watcher.log` 的末尾最多 256 KiB，不加载整个大文件。
2. 如果文件大于读取窗口，丢弃可能不完整的首行；UTF-8 解码错误用替换字符处理。
3. 最多返回最后 `log_lines` 行（上限 200 行）。
4. 单行超过 500 字符时截断为前 499 字符加 `…`，并计入 `shortened_lines`。
5. 返回前行内常见密钥格式会脱敏。

## 特性包目录

```text
watcher_monitor/
├─ const/       路径、配额、日志限制等常量
├─ process/     只读状态解析、配额计算与日志尾部读取
├─ routes/      /dsh_lab/watcher_monitor API
├─ utils/       AVAILABILITY
└─ readme.md
```

## 测试

```text
ytla_plan/features_test/dsh_lab/modules/watcher_monitor/process/test_watcher_monitor_status.py
```

覆盖状态文件缺失、旧版缺字段、损坏 JSON、今日每日想法 running/done/failed、跨日配额、
inflight 摘要、processed_events 摘要、日志行数/单行长度/脱敏/读取窗口截断、参数校验，
以及调用端点前后所有文件保持不变。

## 变更记录

### 2026-12-22
- 新增只读 Watcher 状态观测器模块、状态与日志尾部端点及相关测试
