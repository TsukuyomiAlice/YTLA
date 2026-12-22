<p>
 语言
 <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab - idea_incubator

### YTLA特性

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-19

## 概念

`idea_incubator`（点子孵化器）是 DSH_lab 的第二个实验模块：
在主区域统计、按状态/类别筛选、搜索和浏览点子，点击“从看板导入”可把 Harness Board
的每日想法一键导入并显示新增/跳过数量，在右侧创建、编辑、查看详情、流转状态和删除点子。

## 特性包目录

```text
idea_incubator/
├─ avatar/        模块图标
├─ components/    Main / Sub 页面
├─ definitions/   类型定义
├─ flows/         FlowManager
├─ locales/       中英文文案
├─ registries/    模块注册
├─ services/      /dsh_lab/idea_incubator API
├─ stores/        Pinia 状态
└─ utils/         时间格式化
```

## 变更记录

### 2026-12-20
- 主区域新增“从看板导入”按钮，导入后展示新增/跳过数量并刷新列表与统计

### 2026-12-19
- 新增点子孵化器模块前端
- 完成统计、状态/类别筛选、搜索、卡片列表、创建、编辑、详情、状态流转和删除确认界面
