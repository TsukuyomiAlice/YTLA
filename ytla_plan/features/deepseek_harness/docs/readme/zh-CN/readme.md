<p>
  语言
  <a href="../zh-CN/readme.md"> 简体中文 </a>
  <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness

### DeepSeek Harness

### Tsukuyomi Alice

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

DeepSeek Harness 是 YTLA 里用于保存工程方法和脚手架规划的 feature。当前包含一个 `harness_guide` Module。

这个 feature 不依赖新的数据库表。文档存于 Module 内的 Markdown 文件，规划器只组合现有脚手架契约和路径检查。

## 应用包目录

```text
features/deepseek_harness/
├─ modules/
│  ├─ _type/
│  └─ harness_guide/
└─ docs/
```

## 变更记录

### 2026-12-18
- 新建 feature
- 加入 harness_guide Module
