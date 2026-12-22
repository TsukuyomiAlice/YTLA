<p>
  语言
  <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
  <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness

### YTLA 应用

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

把“如何在 YTLA 里新建一条 feature 线”的施工手册、DeepSeek 的协作看板，以及跨会话的记忆交接，放进 YTLA 自身。

当前包含四个 Module：

- `harness_guide`：Markdown 知识库、文档阅读接口、feature 脚手架规划器；
- `harness_board`：全局 Kanban，供人投递需求、DeepSeek 回应和主动提出想法；
- `harness_memory`：跨 DSH 会话的 `HANDOFF.md`、历史快照和记忆协议；
- `deepseek_audit`：记录所有触发 DeepSeek 的任务信息、完整思考/执行轨迹、token、API 调用次数与估算费用。

DeepSeek 的自服务入口和操作约定见 [agent_protocol.md](modules/harness_board/dataset/agent_protocol.md)。新会话的记忆入口见 [HANDOFF.md](modules/harness_memory/dataset/handoff/HANDOFF.md)，仓库根目录的 `AGENTS.md` 会自动把 DSH 新会话引导到这里。

自动监听入口见 [watcher_protocol.md](modules/harness_board/dataset/watcher_protocol.md)，由独立的 `start_harness_watcher.bat` 启动。

## 应用包目录

```text
deepseek_harness/
├─ modules/
│  ├─ _type/
│  ├─ harness_guide/
│  ├─ harness_board/
│  ├─ harness_memory/
│  └─ deepseek_audit/
└─ docs/
```

## 数据

`harness_guide` 不依赖数据库；文档来自 `dataset/docs/`。

`harness_board` 使用唯一一组全局 SQLite：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db
```

`harness_memory` 不依赖数据库；当前交接是 `modules/harness_memory/dataset/handoff/HANDOFF.md`，每次保存的旧版本自动进入同目录的 `history/`。

`deepseek_audit` 使用唯一一组全局 SQLite：

```text
{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db
```

## 主要 API

- `GET /harness_guide/documents`
- `GET /harness_guide/documents/<id>`
- `POST /harness_guide/plan`
- `GET /harness_board/board`
- `GET /harness_board/agent/brief`
- `GET /harness_board/agent/events`
- `POST /harness_board/agent/respond`
- `POST /harness_board/agent/idea`
- `GET /harness_board/agent/protocol`
- `GET /harness_memory/handoff`
- `PUT /harness_memory/handoff`
- `GET /harness_memory/history`
- `GET /harness_memory/protocol`
- `GET /deepseek_audit/overview`
- `GET /deepseek_audit/runs`
- `GET /deepseek_audit/runs/<run_id>`
- `POST /deepseek_audit/sessions/sync`
- `GET /deepseek_audit/pricing`

## 变更记录

### 2026-12-18
- 新建 feature 与 `harness_guide`
- 加入 Markdown 知识库、读取接口和 feature 规划器
- 新增 `harness_board` 全局看板与 Agent 自服务协议
- 新增 `harness_memory` 跨会话记忆交接与历史快照
- 三个 Module 的 Main 页面接入 planManage 统一的返回 Dashboard 按钮

### 2026-12-19
- Harness Board 增加事件流与 DSH headless Watcher
- 人类更新可自动触发读代码/回应，移入 `doing` 后允许改文件执行任务
- 新增 `start_harness_watcher.bat`

### 2026-12-22
- 新增 `deepseek_audit` Module：全局 SQLite 记录任务/触发、完整轨迹、token、API 调用次数和估算费用；接入 Watcher、DSH 会话导入和直接 DeepSeek API 调用层
