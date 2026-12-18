<p>
  语言
  <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
  <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness

### DeepSeek Harness

### Tsukuyomi Alice

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

把“如何在 YTLA 里新建一条 feature 线”的施工手册放进 YTLA 自身。

这个 feature 当前只有一个 Module：`harness_guide`。它做两件事：

- 读取 Module 内的 Markdown 数据集，提供文档目录与正文接口；
- 根据 feature/module/card 命名生成脚手架请求、注册步骤和 PRD 骨架。

它不执行脚手架，也不替用户添加 Module。规划结果需要开发者确认后再执行。

## 应用包目录

```text
deepseek_harness/
├─ modules/
│  ├─ _type/
│  └─ harness_guide/
│     ├─ const/       文档清单与规划常量
│     ├─ dataset/docs/  Markdown 知识库
│     ├─ process/     文档读取与计划生成
│     ├─ routes/      文档、计划 API
│     └─ ...
└─ docs/
```

## API

- `GET /harness_guide/health`
- `GET /harness_guide/documents`
- `GET /harness_guide/documents/<id>`
- `POST /harness_guide/plan`

## 变更记录

### 2026-12-18
- 新建 feature 与 `harness_guide` Module
- 增加 Markdown 知识库、读取接口和 feature 规划器
