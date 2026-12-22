<p>
 语言
 <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./documents/readme/en-US/readme.md"> English </a>
</p>

# dsh_lab - watcher_monitor

### YTLA特性

### DeepSeek Harness

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-22

## 概念

`watcher_monitor`（Watcher 观测器）是 DSH_lab 的第三个实验模块的前端：
只读展示 Harness Board Watcher 的状态文件、今日每日想法阶段与剩余配额、
事件游标、inflight 恢复提示、已处理事件统计和日志尾部。

主区域包含：

- 状态文件是否存在及最后更新时间、最近轮询时间；
- 最后事件游标 `last_event_id`；
- 今日（Asia/Shanghai）每日想法阶段状态、今日已创建数量与剩余配额；
- 未清理的 inflight 事件摘要与恢复提示（含动作、卡片、事件 ID、开始时间、持续时长、run_id、pid、fingerprint）；
- 已处理事件数量与最近处理时间；
- 可折叠的日志尾部区域（可选 50 / 100 / 200 行）及刷新按钮。

所有数据只来自 `GET /dsh_lab/watcher_monitor/status`；
前端不读取本地文件、不写入 watcher 状态或日志、不启动或停止 Watcher。
右侧面板展示只读边界与数据来源说明。

## 特性包目录

```text
watcher_monitor/
├─ avatar/        模块图标
├─ components/    Main / Sub 页面
├─ definitions/   类型定义
├─ flows/         FlowManager
├─ locales/       中英文文案
├─ registries/    模块注册
├─ services/      /dsh_lab/watcher_monitor API
├─ stores/        Pinia 状态
└─ utils/         时间与持续时长格式化
```

## 变更记录

### 2026-12-22
- 新增 Watcher 状态观测器前端模块：Main 展示状态、配额、游标、inflight、已处理事件与可折叠日志尾部，补齐 avatar、locales、注册项和说明
