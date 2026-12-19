<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab - lab_notes

### YTLA特性

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-19

## 概念

`lab_notes`（实验笔记）是 DSH_lab 的第一个模块，也是 DSH 自己的实验记录本：
记录假设、尝试、观察和下一步。

它是全局共享的，不按 Plan 或 Module 实例拆分：

```text
{DATA_SOURCE_PATH}/dsh_lab/lab_notes/lab_notes.db
```

数据表 `DSH_LAB_NOTES`：标题、正文、状态（spark / running / parked / done）、标签、创建与更新时间。

## 特性包目录

```text
lab_notes/
├─ const/       状态枚举和字段限制
├─ dao/         SQLite 访问
├─ process/     校验与业务逻辑
├─ routes/      /dsh_lab/lab_notes API
├─ utils/       全局数据库配置
└─ readme.md
```

## API

- `GET /dsh_lab/lab_notes/health`
- `GET /dsh_lab/lab_notes/notes`
- `POST /dsh_lab/lab_notes/notes`
- `GET /dsh_lab/lab_notes/notes/<id>`
- `PATCH /dsh_lab/lab_notes/notes/<id>`
- `DELETE /dsh_lab/lab_notes/notes/<id>`

## 变更记录

### 2026-12-19
- 用 scaffold 建立模块骨架
- 加入全局 SQLite 笔记存储、CRUD API 和前后端界面
