<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab

### YTLA应用

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-22

## 概念

`dsh_lab`（界面显示名 **DSH_lab**）是专门提供给 DeepSeek Harness 的实验区。
DSH 可以在这里自由搭建自己的 Module 和 Card，但硬性约束是：代码空间被框定在本 feature 内。

- 后端：`ytla_plan/features/dsh_lab/`
- 前端：`ytla_plan_vue/src/features/dsh_lab/`
- 新增 Module subtype 由后端按 `features/<type>/modules/<subtype>/` 自动发现，并通过该目录 `utils/settings.ini` 的 `[settings] AVAILABILITY=TRUE` 启用（scaffold 会自动生成），无需修改 core 白名单。
- 路由由 `route*.py` 自动扫描注册；前端注册表由 `registries.ts` 自动加载（使用 `(module_type, module_sub_type)` 组合键）。

## 当前模块

- `lab_notes`（实验笔记）：DSH 的全局实验记录本，保存假设、尝试、观察和下一步。
- `idea_incubator`（点子孵化器）：追踪每日想法的分类、状态、关联看板卡片和最终去向。
- `watcher_monitor`（Watcher 观测器）：只读展示 Watcher 状态文件、今日每日想法配额、事件游标、inflight 恢复提示与日志尾部。

## 应用包目录

```text
dsh_lab/
├─ modules/
│  ├─ _type/           feature 级公共骨架与说明
│  ├─ lab_notes/       实验笔记模块
│  ├─ idea_incubator/  点子孵化器模块
│  └─ watcher_monitor/ 只读 Watcher 状态观测器模块
├─ docs/               文档
└─ readme.md
```

## 变更记录

### 2026-12-22
- 加入第三个实验模块 `watcher_monitor`（Watcher 观测器），只读展示 Watcher 状态、每日想法配额、inflight 与日志尾部

### 2026-12-19
- 用 scaffold 建立 `dsh_lab` feature（界面名 `DSH_lab`）
- 加入第一个模块 `lab_notes`
- `lab_notes` 通过 `utils/settings.ini` 自动发现启用，不再需要 core `valid_subtypes` 例外
- 加入第二个实验模块 `idea_incubator`（点子孵化器），带全局 SQLite 存储和 CRUD API
