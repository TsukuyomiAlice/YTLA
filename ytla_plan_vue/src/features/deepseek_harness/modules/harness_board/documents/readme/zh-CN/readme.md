<p>
 语言
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_board

### Harness Board

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

Harness Board 的看板界面。Main 是五列 Kanban，Sub 是协作台、详情/评论/编辑和 Agent 协议。

`doing` 列现在也承担自动执行许可：人类把卡片移入该列，独立 Watcher 才会开始修改文件、执行任务。

## 变更记录

### 2026-12-18
- 新建 Module
- 加入看板、条目详情和 Agent 协议视图

### 2026-12-19
- 补充 `doing` 列的执行许可提示
