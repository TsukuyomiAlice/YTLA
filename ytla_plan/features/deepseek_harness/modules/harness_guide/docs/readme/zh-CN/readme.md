<p>
  语言
  <a href="../zh-CN/readme.md"> 简体中文 </a>
  <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_guide

### Harness 指南

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

文档阅读与 feature 规划 Module。

- Markdown 数据集位于 `dataset/docs/`
- 文档索引位于 `const/constHarnessDocs.py`
- 读取和规划逻辑位于 `process/processHarnessGuide.py`
- HTTP 接口位于 `routes/routeHarnessGuide.py`

## API

- `GET /harness_guide/health`
- `GET /harness_guide/documents`
- `GET /harness_guide/documents/<id>`
- `POST /harness_guide/plan`

## 变更记录

### 2026-12-18
- 新建 Module
- 加入文档读取与规划接口
