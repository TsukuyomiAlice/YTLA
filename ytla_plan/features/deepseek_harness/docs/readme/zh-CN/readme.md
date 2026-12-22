<p>
  语言
  <a href="../zh-CN/readme.md"> 简体中文 </a>
  <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness

### YTLA 应用

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

DeepSeek Harness 是 YTLA 里用于保存工程方法、脚手架规划和人机协作经验的 feature。当前包含：

- `harness_guide`：文档知识库与 feature 规划器；
- `harness_board`：全局 SQLite Kanban 与 Agent 自服务入口；
- `harness_memory`：跨 DSH 会话的 `HANDOFF.md`、历史快照与记忆协议；
- `deepseek_audit`：DeepSeek 使用审计（任务/触发、完整轨迹、token、调用次数、费用估算）。

## 应用包目录

```text
features/deepseek_harness/
├─ modules/
│  ├─ _type/
│  ├─ harness_guide/
│  ├─ harness_board/
│  ├─ harness_memory/
│  └─ deepseek_audit/
└─ docs/
```

## 数据边界

`harness_board` 只有一组全局 feature 数据库，所有 Plan 和 Module 实例共用：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db
```

`harness_memory` 使用 Markdown 文件，不依赖数据库；当前交接与历史快照位于 `modules/harness_memory/dataset/handoff/`。

`deepseek_audit` 使用全局 SQLite：`{DATA_SOURCE_PATH}/deepseek_harness/deepseek_audit/deepseek_audit.db`。

## 变更记录

### 2026-12-18
- 新建 feature
- 加入 harness_guide Module
- 加入 harness_board Module
- 加入 harness_memory Module
- 三个 Module 的 Main 页面接入 planManage 统一的返回 Dashboard 按钮

### 2026-12-19
- harness_board 增加事件流、自动 Watcher 和 `start_harness_watcher.bat`
- 人类更新自动读代码并回应；移入 `doing` 后允许自动执行任务
