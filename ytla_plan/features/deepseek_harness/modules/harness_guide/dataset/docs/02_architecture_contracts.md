# 框架里的四个契约

YTLA 的扩展能力不靠一个巨大的配置文件，而靠多组约定同时成立。新建功能时，最容易出问题的也是这些约定没有对齐。

## 1. Feature、Module、Card

- **Feature**：一类能力的命名空间，不是一个能直接运行的对象；
- **Module**：完整应用，挂在某个 Plan 里，有实例和实例 ID；
- **Card**：全局侧边栏工具，不隶属 Plan。

因此，`deepseek_harness` 是 feature，`harness_guide` 是它下面的一个 Module。文档阅读器是这个 Module 的主要页面，右侧规划器是同一 Module 内的辅助交互。同一个 feature 里还有独立的 `harness_board` Module。

一个 feature 可以有多个 Module，也可以有 Card；一个 Module 可以出现在多个 Plan 中，每次添加产生一个新的 `module_id`。同类型 Module 的多个实例应当能保持数据隔离。

## 2. Core 和 Feature

后端典型结构：

```text
ytla_plan/
├─ core/classic/
│  ├─ cards/
│  ├─ modules/
│  ├─ plans/
│  ├─ users/
│  └─ frame/
└─ features/<feature>/
   ├─ cards/<card_sub_type>/
   └─ modules/<module_sub_type>/
```

前端结构在 `ytla_plan_vue/src` 下镜像对应。`core` 是运行时约定，业务功能不要放进去。feature 内的包再按 `routes`、`process`、`dao`、`instance`、`caller`、`dataset`、`ai_tools`、`docs` 等职责拆分。

后端包职责大致是：

```text
routes/      HTTP 适配
process/     业务编排
dao/         数据访问
instance/    领域对象与类型
dataset/     静态数据、题库、文档
caller/      跨模块能力入口
ai_tools/    AI 辅助实现
prompts/     提示词
utils/       配置与辅助
```

不需要为了凑目录把所有包都写满。结构先合法，再按需要长出来。

## 3. 前后端自动发现的契约

后端启动时会扫描：

```text
core/**/routes/route*.py
features/**/routes/route*.py
```

导入模块，找名字以 `_bp` 结尾的 Blueprint `*_bp`，再注册到 Flask。所以：

- 路由文件名必须以 `route` 开头；
- Blueprint 变量必须以 `_bp` 结尾；
- `app.py` 不需要手动 import；
- 路由导入错误会被捕获并打印，进程不一定会失败。必须看启动日志。

前端通过 `import.meta.glob` 预加载注册表：

```text
features/**/modules/**/registries/registries.ts
features/**/cards/_type/registries/registries.ts
```

具体 Module 的 `registries.ts` 以 `(moduleType, moduleSubType)` 组合键调用 `createModuleRegistry` 和 `createModuleFlowRegistry`。所以：

- 不需要在 `main.ts` 里手动 import registry；
- 页面刷新后应自动出现；
- 如果文件生成了但 UI 看不到，先查 `registries.ts`、locale 和构建日志。

## 4. 命名、实例和数据的契约

一个 Module 至少要在这些位置保持一致：

```text
feature 目录名
module_type 字段
ModuleConfig.moduleType
locale 命名空间
```

一个 subtype 也要保持一致：

```text
module 目录名
module_sub_type 字段
ModuleConfig.moduleSubType
registry / flow 组合键
locale 文件名
后端 utils/settings.ini
```

前端 module registry、flow registry 和 panel 状态都使用 `(module_type, module_sub_type)` 组合键，因此不同 feature 可以复用同名 subtype；但同一个组合必须唯一，否则会互相覆盖。后端 Blueprint 名称也统一使用 `{type}_{subtype}` 形式。后端发现逻辑会拒绝同一组合的重复定义；缺失 `utils/settings.ini` 或缺 `AVAILABILITY=TRUE` 的 subtype 不可添加。

后端数据隔离目前没有“自动魔法”。有两种常用方式：

- 按 Plan 隔离：`execute_cursor_plan(plan_id, ...)`；
- 按 Plan + Module 实例隔离：`execute_cursor_plan_module(plan_id, module_id, ...)`。

前端通过 `useModuleProcessStore()` 取得当前的 `belongPlanId` 和 `moduleId`。后端要用它们做归属校验，不能只看 ID 是否存在。

如果业务明确要求“所有 Plan 和 Module 实例共用一份数据”，可以使用全局 feature 模式：在目标 Module 的 `utils/config_database_sqlite.py` 中声明一个逻辑库名与文件名，例如：

```python
db_files = {
    "deepseek_harness_board": "harness_board.db"
}
```

它只会加载一个全局 SQLite 文件：

```text
{DATA_SOURCE_PATH}/deepseek_harness/harness_board/harness_board.db
```

这种模式下不要设计 `plan_id`/`module_id` 字段，也不要把每个 Plan 的数据拆到不同数据库。它适合全局收件箱、协作看板、跨 Plan 配置；不适合需要实例隔离的用户数据。

`harness_board` 就是这种模式的参考实现。

## 结论

把四个契约记牢：

- feature type；
- module subtype；
- plan_id；
- module_id。

Feature 只是命名空间，plan/module 是运行时身份，数据和接口都要围绕它们保持一致。
