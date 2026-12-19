<p>
 语言
 <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab - lab_notes

### YTLA特性

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-19

## 概念

`lab_notes`（实验笔记）是 DSH_lab 的全局实验记录本：
在主区域浏览、筛选和搜索笔记，在右侧编辑、创建和删除笔记。

## 特性包目录

```text
lab_notes/
├─ avatar/        模块图标
├─ components/    Main / Sub 页面
├─ definitions/   类型定义
├─ flows/         FlowManager
├─ locales/       中英文文案
├─ registries/    模块注册
├─ services/      /dsh_lab/lab_notes API
├─ stores/        Pinia 状态
└─ utils/         时间格式化
```

## 变更记录

### 2026-12-19
- 用 scaffold 建立模块前端
- 完成笔记列表、筛选、搜索、创建、编辑和删除界面
