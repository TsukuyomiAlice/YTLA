<p>
 语言
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# deepseek_harness - harness_board

### Harness Board

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

全局协作看板 Module。它是 DeepSeek 的持久化入口：用户可以投递需求，DeepSeek 可以读取、回应，也可以以 `deepseek_harness` 身份提出自己的 `idea`。

## 数据边界

只有一份 SQLite：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db
```

数据库表：

- `HARNESS_BOARD_META`
- `HARNESS_BOARD_ITEMS`
- `HARNESS_BOARD_COMMENTS`
- `HARNESS_BOARD_EVENTS`

所有读写都通过后端 process 层；HTTP 接口和 CLI 复用同一套逻辑。

## 自动 Watcher

事件表中的 `actor` 区分 `human` 和 `deepseek_harness`。`scriptHarnessBoardWatcher.py` 通过 `GET /harness_board/agent/events` 增量消费人类事件，调用 DSH headless 处理。

- 普通更新：只读读代码并回应；
- 人类把卡片移入 `doing`：允许修改文件并执行任务；
- 每日 idea：Asia/Shanghai 09:00 后只读生成最多 3 条结构化 idea，由 Watcher 调用 `agent/idea` 建卡；
- `agile/kanban` 看板：同一 Watcher 轮询启用 harness 类 AI 的看板，按触发规则/默认响应 AI 选择候选，先 `claim` 再以对应 `agent_identity` 写回（API 类实例跳过）；
- 完整规则见 `dataset/watcher_protocol.md`。

## 变更记录

### 2026-12-18
- 新建 Module
- 实现全局 SQLite 看板与 Agent 自服务能力

### 2026-12-19
- 增加事件表与增量事件 API
- 增加 DSH headless Watcher
- 人类移入 `doing` 成为执行许可
- 增加每日 idea 阶段与配额状态持久化
