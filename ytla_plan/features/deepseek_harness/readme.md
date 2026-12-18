<p>
  语言
  <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
  <a href="./docs/readme/en-US/readme.md"> English </a>
</p>

# deepseek_harness

### YTLA 应用

### DeepSeek Harness

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-18

## 概念

把“如何在 YTLA 里新建一条 feature 线”的施工手册，以及 DeepSeek 自己的协作看板，放进 YTLA 自身。

当前包含两个 Module：

- `harness_guide`：Markdown 知识库、文档阅读接口、feature 脚手架规划器；
- `harness_board`：全局 Kanban，供人投递需求、DeepSeek 回应和主动提出想法。

DeepSeek 的自服务入口和操作约定见 [agent_protocol.md](modules/harness_board/dataset/agent_protocol.md)。

## 应用包目录

```text
deepseek_harness/
├─ modules/
│  ├─ _type/
│  ├─ harness_guide/
│  └─ harness_board/
└─ docs/
```

## 数据

`harness_guide` 不依赖数据库；文档来自 `dataset/docs/`。

`harness_board` 使用唯一一组全局 SQLite：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db
```

## 主要 API

- `GET /harness_guide/documents`
- `GET /harness_guide/documents/<id>`
- `POST /harness_guide/plan`
- `GET /harness_board/board`
- `GET /harness_board/agent/brief`
- `POST /harness_board/agent/respond`
- `POST /harness_board/agent/idea`
- `GET /harness_board/agent/protocol`

## 变更记录

### 2026-12-18
- 新建 feature 与 `harness_guide`
- 加入 Markdown 知识库、读取接口和 feature 规划器
- 新增 `harness_board` 全局看板与 Agent 自服务协议
