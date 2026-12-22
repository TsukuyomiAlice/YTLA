<p>
  语言
  <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
  <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness

### YTLA 应用

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

DeepSeek Harness 是 YTLA 的工程手册、人机协作、记忆交接与使用审计 feature，当前包含四个 Module：

- `harness_guide`：Markdown 知识库、检索、阅读和 feature 规划器；
- `harness_board`：全局 Kanban、条目详情/评论、协作队列和 Agent 协议；
- `harness_memory`：`HANDOFF.md` 阅读、编辑和历史快照；
- `deepseek_audit`：DeepSeek 使用审计、完整轨迹、token 与费用估算。

## 应用包目录

```text
src/features/deepseek_harness/
├─ modules/
│  ├─ _type/
│  ├─ harness_guide/
│  ├─ harness_board/
│  ├─ harness_memory/
│  └─ deepseek_audit/
└─ documents/
```

## 变更记录

### 2026-12-18
- 新建 feature
- 加入指南阅读器与规划器
- 加入 Harness Board 看板与 Agent 入口
- 加入 Harness Memory 记忆交接
- 三个 Module 的 Main 页面接入主导航的 ReturnToPlanDashboardButton

### 2026-12-19
- Harness Board 的 `doing` 列提示补充“移入即允许 Harness 执行”
- 后端接入事件流与 DSH headless Watcher（由独立脚本启动）

### 2026-12-22
- 新增 `deepseek_audit` Module：审计概览、筛选、完整轨迹/费用详情与 DSH 会话同步按钮
