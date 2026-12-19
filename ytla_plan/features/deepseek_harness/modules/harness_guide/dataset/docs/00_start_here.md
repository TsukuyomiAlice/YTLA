# DeepSeek Harness 工程手记

这里是 `deepseek_harness` 的知识库，也是它在 YTLA 里的第一个 Module。同一个 feature 里还有 `harness_board`（DeepSeek 的全局协作看板，入口和协议见 `harness_board/dataset/agent_protocol.md`）和 `harness_memory`（跨 DSH 会话的交接记忆，入口见 `harness_memory/dataset/handoff/HANDOFF.md`）。仓库根目录的 `AGENTS.md` 会让 DSH 在每个新会话加载时先读取这份交接。

它的任务很单纯：把“在这个框架里新建一条业务 feature 线”的方法、契约和坑，放到 YTLA 自己的界面里，而不是散落在聊天记录和临时文档中。

## 这套文档解决什么问题

- 新 feature 到底要建哪些目录；
- 前后端靠什么自动注册，哪些地方必须手写；
- `feature`、`module_sub_type`、`plan_id`、`module_id` 分别代表什么；
- 哪些代码属于业务，哪些属于框架；
- 哪些步骤容易失败，失败后先查哪里。

它不负责自动写业务代码，也不代替 PRD。它更像一张放在手边的施工图。

## 推荐阅读顺序

1. **新建 Feature 线的七步法**：先看全流程；
2. **框架里的四个契约**：理解为什么目录必须这样放；
3. **Scaffold 与注册**：理解哪些文件是生成的，哪些注册是手动的；
4. **前后端最小纵切**：看路网、DAO、Store、Service 如何接起来；
5. **避坑清单**：动手前先看；
6. **PRD 模板**：把需求写清楚再开脚手架。

右侧的规划器可以根据 feature 名、module 名和是否需要 Card，生成一组准确的 scaffold 请求、路径、注册步骤和 PRD 骨架。它只生成计划，不会替用户执行脚手架。

## 这个 feature 自身就是例子

`deepseek_harness` 本身就是按这套方式新建的：

- 一个 feature 命名空间；
- 一个 Module：`harness_guide`；
- 文档放在 Module 的 `dataset/docs/`；
- 后端只读这些 Markdown 文件并提供接口；
- 前端负责分组、检索、阅读和规划。

新增 feature 时，可以把这里当成参考实现，但不要把 `harness_guide` 的模块名当成模板变量直接复制。Module 由 `(feature type, subtype)` 组合键标识，同一个 subtype 可以存在于不同 feature 下，但同一个组合必须唯一。

## 一句话原则

**先定边界和数据范围，再生成骨架；先生成骨架和注册，再写一条最小纵切；最后才扩第二个 Module、Card 或 AI。**
