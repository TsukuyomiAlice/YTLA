<p>
  语言
  <a href="../zh-CN/readme.md"> 简体中文 </a>
  <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness

### YTLA 应用

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

DeepSeek Harness 前端 feature。包含：

- `harness_guide`：文档阅读和脚手架规划；
- `harness_board`：全局 Kanban、协作台和 Agent 协议；
- `harness_memory`：`HANDOFF.md` 阅读、编辑和历史快照；
- `deepseek_audit`：DeepSeek 使用审计、完整轨迹、token 与费用估算。

## 应用包目录

```text
src/features/deepseek_harness/
├─ modules/_type/
├─ modules/harness_guide/
├─ modules/harness_board/
├─ modules/harness_memory/
├─ modules/deepseek_audit/
└─ documents/
```

## 变更记录

### 2026-12-18
- 新建 feature
- 加入指南阅读器与规划器
- 加入 Harness Board 看板与 Agent 入口
- 加入 Harness Memory 记忆交接
- 三个 Module 的 Main 页面接入主导航的 ReturnToPlanDashboardButton
