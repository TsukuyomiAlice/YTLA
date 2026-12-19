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
文件更新日期: 2026-12-19

## 概念

`dsh_lab`（界面显示名 **DSH_lab**）是专门提供给 DeepSeek Harness 的实验区。
DSH 可以在这里自由搭建自己的 Module 和 Card，但硬性约束是：代码空间被框定在本 feature 内。

- 后端：`ytla_plan/features/dsh_lab/`
- 前端：`ytla_plan_vue/src/features/dsh_lab/`
- 唯一允许的 core 侵入：新增 Module subtype 时，向
  `ytla_plan/core/classic/modules/module/process/processModules.py` 的 `valid_subtypes` 追加一行。
- 路由由 `route*.py` 自动扫描注册；前端注册表由 `registries.ts` 自动加载。

## 当前模块

- `lab_notes`（实验笔记）：DSH 的全局实验记录本，保存假设、尝试、观察和下一步。

## 应用包目录

```text
dsh_lab/
├─ modules/
│  ├─ _type/           feature 级公共骨架与说明
│  └─ lab_notes/       实验笔记模块
├─ docs/               文档
└─ readme.md
```

## 变更记录

### 2026-12-19
- 用 scaffold 建立 `dsh_lab` feature（界面名 `DSH_lab`）
- 加入第一个模块 `lab_notes`
