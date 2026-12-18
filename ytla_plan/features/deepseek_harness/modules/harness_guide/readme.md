<p>
  语言
  <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
  <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_guide

### Harness 指南

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

`harness_guide` 是 DeepSeek Harness 的知识库 Module。

Markdown 文件放在 `dataset/docs/`，是唯一的内容来源。`constHarnessDocs.py` 是白名单，只描述标题、分类、顺序和文件名，不复制正文。接口只读取白名单中的文件，不接受任意路径。

`POST /harness_guide/plan` 只生成计划，不写文件：

- scaffold 请求；
- 预计目录；
- 注册步骤；
- 冲突与提醒；
- PRD 骨架。

## 特性包目录

```text
harness_guide/
├─ const/constHarnessDocs.py
├─ dataset/docs/*.md
├─ process/processHarnessGuide.py
├─ routes/routeHarnessGuide.py
├─ ...
```

## 变更记录

### 2026-12-18
- 新建 Module
- 增加 Markdown 知识库与 feature 规划器
