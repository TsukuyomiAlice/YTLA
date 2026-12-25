<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_board

### Harness Board

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

人与 DeepSeek 共享的全局看板。

- 一个 feature 只使用一组全局 SQLite：`harness_board.db`；
- 不按 Plan 或 Module 实例拆分；
- 有需求、回应、状态和“DeepSeek 自己的想法”；
- 提供 HTTP API 和本地 CLI，供 DeepSeek 自服务读取与回应；
- 提供事件日志和独立 Watcher，可自动监听人类更新并调用 DSH headless 回应/执行；
- 人类把卡片移入 `doing` 是允许 Watcher 执行任务的许可。

数据库路径：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db
```

## 特性包目录

```text
harness_board/
├─ const/       看板列、类型、优先级
├─ dao/         SQLite 访问
├─ dataset/     agent_protocol.md、watcher_protocol.md
├─ process/     看板与 Agent 业务逻辑
├─ routes/      看板 / Agent API
├─ script/      DeepSeek 自服务 CLI
├─ utils/       全局 feature 数据库配置
└─ ...
```

## API

- `GET /harness_board/board`
- `POST /harness_board/items`
- `GET /harness_board/items/<id>`
- `PATCH /harness_board/items/<id>`
- `POST /harness_board/items/<id>/move`
- `POST /harness_board/items/<id>/comments`
- `GET /harness_board/agent/brief`
- `GET /harness_board/agent/events`
- `POST /harness_board/agent/respond`
- `POST /harness_board/agent/idea`
- `GET /harness_board/agent/protocol`

## 自动监听

```text
start_harness_watcher.bat
```

Watcher 监听所有人类事件；普通更新先只读读代码并回应，人类把卡片移入 `doing` 后才以 `workspace-write` 执行任务。每天 Asia/Shanghai 09:00 后还会以只读模式生成当天最多 3 条 idea，并由 Watcher 统一调用 `agent/idea` 建卡（状态记录在 `watcher_state.json`）。

Watcher 同时轮询已初始化并启用 harness 类 AI 的 `agile/kanban` 看板：每看板独立游标/恢复状态，按 AI 触发规则与默认响应 AI 选择候选，先 `claim` 再处理，通过对应 `agent_identity` 写回（详见 `dataset/watcher_protocol.md` 3.1 节）。

## 变更记录

### 2026-12-18
- 新建全局 Harness Board
- 加入 SQLite 数据模型、Agent API 与自服务 CLI

### 2026-12-19
- 增加事件表与增量事件 API
- 增加 DSH headless Watcher 和独立启动脚本
- 人类移入 `doing` 成为自动执行许可
- 增加每日 idea 阶段（亚洲上海时间 09:00 后，每天最多 3 条）
