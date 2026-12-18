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

所有读写都通过后端 process 层；HTTP 接口和 CLI 复用同一套逻辑。

## 变更记录

### 2026-12-18
- 新建 Module
- 实现全局 SQLite 看板与 Agent 自服务能力
