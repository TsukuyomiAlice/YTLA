<p>
  语言
  <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
  <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness

### DeepSeek Harness

### Tsukuyomi Alice

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

DeepSeek Harness 是 YTLA 的工程手册 feature，当前包含一个 `harness_guide` Module。

- 主面板：Markdown 知识库目录、检索和阅读；
- 子面板：feature 规划器，生成 scaffold 请求、注册步骤和 PRD 骨架。

文档正文来自后端 Module 的 `dataset/docs/`，前端不内置副本。

## 应用包目录

```text
src/features/deepseek_harness/
├─ modules/
│  ├─ _type/
│  └─ harness_guide/
│     ├─ components/
│     ├─ composables/
│     ├─ definitions/
│     ├─ services/
│     ├─ stores/
│     └─ ...
└─ documents/
```

## 变更记录

### 2026-12-18
- 新建 feature
- 加入指南阅读器与规划器
