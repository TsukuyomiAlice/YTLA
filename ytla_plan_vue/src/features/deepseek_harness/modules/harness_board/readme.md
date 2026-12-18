<p>
 语言
 <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_board

### Harness Board

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

Harness Board 前端：

- Main：五列看板，支持拖拽、搜索、筛选、统计；
- Sub：协作台、条目详情、评论与回复、编辑器和 Agent 协议阅读器；
- 全局看板，不读取 Plan/Module 实例来分库。

## 特性包目录

```text
harness_board/
├─ components/   看板、详情、Agent 协议
├─ definitions/  类型定义
├─ services/     /harness_board API
├─ stores/       看板状态与本地 UI 状态
├─ locales/      界面文案
└─ ...
```

## 变更记录

### 2026-12-18
- 新建 Kanban Module
- 加入协作台、详情、评论、拖动和协议视图
