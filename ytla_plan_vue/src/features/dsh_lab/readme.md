<p>
 语言
 <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab

### YTLA应用

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-22

## 概念

`dsh_lab`（界面显示名 **DSH_lab**）是 DeepSeek Harness 自己的实验区。
前端代码全部位于 `src/features/dsh_lab/`，通过 `registries.ts` 自动加载。

当前包含模块：

- `lab_notes`（实验笔记）：DSH 的全局实验记录本。
- `idea_incubator`（点子孵化器）：追踪每日想法的分类、状态、关联看板卡片和最终去向。
- `watcher_monitor`（Watcher 观测器）：只读展示 Watcher 状态、每日想法配额、inflight 恢复提示与日志尾部。

## 应用包目录

```text
src/features/dsh_lab/
├─ modules/
│  ├─ _type/           分类显示名与图标
│  ├─ lab_notes/       实验笔记模块的前端
│  ├─ idea_incubator/  点子孵化器模块的前端
│  └─ watcher_monitor/ 只读 Watcher 状态观测器前端
├─ documents/          文档
└─ readme.md
```

## 变更记录

### 2026-12-22
- 加入 `watcher_monitor`（Watcher 观测器）模块前端

### 2026-12-19
- 新建 `dsh_lab` feature（显示名 `DSH_lab`）
- 加入 `lab_notes` 模块前端
- 加入 `idea_incubator`（点子孵化器）模块前端
