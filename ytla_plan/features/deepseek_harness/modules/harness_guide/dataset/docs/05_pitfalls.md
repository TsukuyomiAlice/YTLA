# 避坑清单

这些都是当前框架里真实存在的边界，不是理论问题。

## 1. 后端目录或 settings.ini 没补齐

前端会从 registry 展示 Module，但后端会按 `features/<type>/modules/<subtype>/` 自动发现并检查：

- 目录必须是有效 Python 包（含 `__init__.py`）；
- `utils/settings.ini` 必须存在且 `[settings] AVAILABILITY=TRUE`；
- `_type` 永远不会作为可添加 subtype；
- 缺失配置会按不可用处理并记录告警。

结果就是“页面看得到，点了添加却失败”。新 subtype 必须同时存在于：

- 前端 registry；
- 后端 Module 目录（含 `__init__.py`）；
- 后端 `utils/settings.ini`；
- ModuleConfig；
- locale。

scaffold 会自动生成 `settings.ini` 并维护 `_type` 汇总；手工创建目录时不要漏掉。

## 2. type/subtype 组合键

前端 module registry、flow registry 和 panel 状态都改为 `(moduleType, moduleSubType)` 组合键；不同 feature 可以复用同名 subtype，但同一个组合必须唯一，否则会互相覆盖。后端 Blueprint 名称也采用 `{type}_{subtype}` 形式，避免 Flask 注册冲突。

## 3. Scaffold 不是幂等的

对已有 subtype 重跑可能覆盖组件、locale、register 和 flow。先提交，再生成；不要让脚手架碰到已经写好的业务文件。

## 4. Type 级 classic 文件可能缺失

新 feature 的具体 Module 生成后，`_type` 的 classic avatar/locale 可能没有生成；type 级 avatar 生成器还有已知参数错误。手动补齐 `_type/locales` 和 `_type/avatar`，再检查“添加模组”页面。

## 5. 路由导入错误会被吞掉

`processRouter.py` 对每个 route 文件捕获异常并打印，启动仍然可能继续。如果接口 404，不要先怀疑前端；先看后端日志里有没有：

```text
Error registering blueprint from ...
Registered blueprint: ...
```

## 6. 数据隔离不是自动的

`module_id`、`plan_id` 只是参数，框架不会自动把它注入到查询条件里。DAO 要用对应的数据库路径函数，API 要验证归属。否则一个错误 ID 就可能读到别的实例的数据。

## 7. Card 的 registry 还是手动接线

生成器在 `_type/registries/registries.ts` 里只放注释；要自己调用 `createCardRegistry` 和编辑器 Flow 注册。Card 是全局的，也没有自动的 Plan 上下文。

## 8. 这套工程还没有完整的认证链路

`users/account` 中有用户和权限的处理代码，但当前 HTTP 路由没有把认证完整接起来。不要把它当成已经完成的生产级登录系统。如果业务涉及多用户和敏感数据，认证授权要在框架层先处理。

## 9. 不要每个功能都新开 feature

同业务域的另一个应用，应当放到现有 feature 下作为新的 Module。feature 越细碎，注册、导航、数据边界和文档维护成本越高。

## 10. 不要依赖 feature_maker 自动生成

`feature_maker` 当前主要是规范、导入分析和查看器，不是自动构建闭环。`scaffold` 负责骨架，业务代码和验收仍然需要人或 AI 完成。

## 11. 不要修改无关的 core

业务代码应该尽量限制在自己的 feature 目录。新增 module subtype 不再需要修改 core 白名单，只需要遵循目录与 `utils/settings.ini` 约定；只有确实要修改框架能力时才显式改动 core。不要为了让一条业务线跑起来，把业务逻辑塞进 `core/classic`。

## 最后检查

- 类型检查通过；
- 前端构建通过；
- 后端启动日志里能看到新 Blueprint；
- 模块能在 Plan 中添加；
- 同类型两个实例的数据隔离；
- 两个 Plan 的数据隔离；
- 错误参数返回错误，而不是返回数据；
- 更新 feature 文档和 PRD。
