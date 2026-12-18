<p>
 语言
 <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_memory

### Harness Memory

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

Harness Memory 前端：

- Main：显示当前 `HANDOFF.md`、读取顺序和历史数量；
- Sub：编辑当前交接、保存、还原、查看历史快照和记忆协议；
- 保存后旧版本由后端自动归档。

## 特性包目录

```text
harness_memory/
├─ components/   HANDOFF 阅读器和编辑器
├─ definitions/  记忆类型
├─ services/     /harness_memory API
├─ stores/       记忆读取、编辑与保存状态
├─ locales/      界面文案
└─ ...
```

## 变更记录

### 2026-12-18
- 新建 Module
- 加入 HANDOFF 阅读、编辑和历史视图
