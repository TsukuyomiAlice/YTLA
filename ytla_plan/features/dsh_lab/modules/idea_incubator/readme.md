<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab - idea_incubator

### YTLA特性

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-19

## 概念

`idea_incubator`（点子孵化器）是 DSH_lab 的第二个实验模块：
持续追踪每日想法的分类、状态、关联看板卡片和最终去向（保留、落地、迁移到正式 feature、放弃/归档）。

它是全局共享的，不按 Plan 或 Module 实例拆分：

```text
{DATA_SOURCE_PATH}/dsh_lab/idea_incubator/idea_incubator.db
```

数据表 `DSH_LAB_IDEA_INCUBATOR`：标题、类别（framework / collaboration / feature）、
状态（proposed / incubating / promoted / archived）、关联看板卡片 ID、目标 feature、备注、
创建与更新时间。

## 特性包目录

```text
idea_incubator/
├─ const/       类别、状态枚举和字段限制
├─ dao/         SQLite 访问
├─ process/     校验与业务逻辑
├─ routes/      /dsh_lab/idea_incubator API
├─ utils/       全局数据库配置与 AVAILABILITY
└─ readme.md
```

## API

- `GET /dsh_lab/idea_incubator/health`
- `GET /dsh_lab/idea_incubator/ideas`
- `POST /dsh_lab/idea_incubator/ideas`
- `GET /dsh_lab/idea_incubator/ideas/<id>`
- `PATCH /dsh_lab/idea_incubator/ideas/<id>`
- `DELETE /dsh_lab/idea_incubator/ideas/<id>`
- `POST /dsh_lab/idea_incubator/ideas/import_board`

导入端点只读读取 Harness Board 中 `kind=idea` 且带 `daily-idea` 标签的卡片，
按 `idea-framework` / `idea-collaboration` / `idea-feature` 标签映射类别，
以 `board_card_id` 判重。新点子默认 `status=proposed`、`target_feature` 留空、
`notes` 写入卡片正文摘要；不会修改任何看板卡片。看板 API 地址由环境变量
`HARNESS_BOARD_API_BASE` 配置，默认 `http://127.0.0.1:5000`。

## 变更记录

### 2026-12-20
- 新增从 Harness Board 一键导入每日想法的只读端点、按看板卡片 ID 判重与类别标签映射

### 2026-12-19
- 新增点子孵化器模块、全局 SQLite 存储、CRUD API 与输入校验
