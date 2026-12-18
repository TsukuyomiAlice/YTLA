<p>
  语言
  <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
  <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_guide

### Harness 指南

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

`harness_guide` 是 DeepSeek Harness 的指南 Module。

- Main：阅读 Markdown 文档、分类浏览与搜索；
- Sub：生成新 feature 的脚手架规划。

前端通过 `/harness_guide/*` 接口读取内容与规划结果，不复制后端文档。

## 特性包目录

```text
harness_guide/
├─ components/
├─ composables/
├─ definitions/
├─ services/
├─ stores/
├─ registries/
├─ locales/
└─ ...
```

## 变更记录

### 2026-12-18
- 新建 Module
- 增加 Markdown 阅读器与规划器
