# 新建 Feature 线的七步法

以 `home_inventory` 这条家庭物品管理线为例，第一条 Module 叫 `item_tracker`。

## 第一步：先定义边界

先写清楚：

- 这条线解决什么问题；
- 第一版包含哪些 Module、哪些 Card；
- 哪些事情明确不做；
- 数据属于每个 Module 实例、整个 Plan，还是全局共享；
- API 草案和验收标准。

一个 feature 只是命名空间。真正可运行的是 Module 和 Card。Module 挂在 Plan 里，Card 是全局侧边栏能力，不隶属 Plan。

如果只是给现有 `data_power` 增加一个数据工具，应该新增 Module，而不是新开一条 feature。只有业务域真正独立，才建立新的 feature。

## 第二步：确定命名

建议统一使用 ASCII 小写加下划线：

```text
feature type: home_inventory
module subtype: item_tracker
card subtype: expiry_reminder
```

三个规则要记住：

- `(feature type, module_sub_type)` 组合键必须唯一；不同 feature 可以复用同一个 subtype，但当前 feature 下不能重复；
- 目录名和 Python 包名不能用连字符、空格或中文；
- 中文显示名放在 locale JSON 里，不要拿来当目录名。

在干净分支上开始，先提交当前工作区。脚手架对具体 subtype 的部分文件是覆盖写入的，不要对已经实现的 Module 重复执行。

## 第三步：用 scaffold 生成骨架

后端启动后调用：

```json
POST /scaffold/generate

{
  "is_core": false,
  "type_name": "home_inventory",
  "structure": "modules",
  "sub_type_name": "item_tracker",
  "gen_backend": true,
  "gen_frontend": true
}
```

生成位置：

```text
ytla_plan/features/home_inventory/modules/item_tracker/
ytla_plan_vue/src/features/home_inventory/modules/item_tracker/
```

第一次生成具体 subtype 时，父级 `_type` 会自动建立。后端主要生成目录、`__init__.py`、文档占位和 `utils/settings.ini`（新 subtype 默认 `AVAILABILITY=TRUE`，并同步父级 `_type` 的汇总值）；前端会生成空的 Main/Sub 组件、FlowManager、ModuleConfig、registry（组合键写法）、service 和 store。

脚手架不会生成：

- 真正可用的 route 和 process；
- 数据库表；
- 业务组件逻辑。

如果之后还要 Card，再以 `structure: "cards"` 调用一次。

## 第四步：补注册信息

补 feature 的 `_type` locale：

```text
ytla_plan_vue/src/features/home_inventory/modules/_type/locales/zh.json
```

```json
{
  "type_name": "家庭物品",
  "type_description": "管理家庭物品与库存"
}
```

补具体 Module 的 locale：

```text
ytla_plan_vue/src/features/home_inventory/modules/item_tracker/locales/zh.json
```

至少包含：

```json
{
  "subtype_name": "物品台账",
  "subtype_description": "记录、查询和维护家庭物品"
}
```

后端不再维护手写白名单。添加 Module 时，后端按 `(type, subtype)` 从 `features/<type>/modules/<subtype>/` 自动发现，并读取该目录的：

```text
ytla_plan/features/<type>/modules/<subtype>/utils/settings.ini
```

```ini
[settings]
AVAILABILITY=TRUE
```

scaffold 会为新 subtype 自动写入 `AVAILABILITY=TRUE`，并把父级 `_type/utils/settings.ini` 汇总为其下任一 subtype 是否为 TRUE。`_type` 本身永远不会进入可添加列表；缺失 `settings.ini` 的 subtype 按不可用处理。重启后端并刷新前端后，去“计划 → 添加模组”确认能看到这条线。

## 第五步：做后端纵切

先让一个最简单的接口通，再补数据库。

推荐调用链：

```text
route -> process -> dao -> sqliteConnector
```

路由文件名必须以 `route` 开头，Blueprint 变量必须以 `_bp` 结尾。每个 Blueprint 名称和 API 路径要唯一。不要在 `app.py` 里手动注册。

如果数据按 Module 实例隔离：

```python
sqliteConnector.execute_cursor_plan_module(
    plan_id,
    module_id,
    'inventory',
    'SELECT ... FROM ITEMS',
    ()
)
```

数据库路径会自动落到：

```text
{DATA_SOURCE_PATH}/plan_<plan_id>/module_<module_id>/inventory.db
```

目录和数据库文件可以自动建，表要用 `CREATE TABLE IF NOT EXISTS` 自己建。API 仍然要校验 `module_id` 是否真的属于传入的 `plan_id`，并且 module type/subtype 是否匹配。

## 第六步：做前端纵切

生成器会得到外层容器和两个内部组件，以 `item_tracker` 为例：

```text
Item_trackerMain.vue      外层
Item_trackerMain_00.vue   实际内容
```

新 Module 通常改写 `_00` 文件。组件里不要直接写 `fetch`，用 service 和 Pinia store。

Module 实例身份从当前上下文读取：

```ts
const processStore = useModuleProcessStore()
const planId = processStore.belongPlanId
const moduleId = processStore.moduleId
```

不要写死 `plan_id` 或 `module_id`。注册表文件是自动扫描的，不需要在 `main.ts` 里手动 import。模块的 `moduleType` 必须等于 feature 名，`moduleSubType` 必须等于 subtype，registry 和 flow 都使用 `(moduleType, moduleSubType)` 组合键。

最后运行：

```text
npm run type-check
npm run build
```

## 第七步：在 Plan 里验收

验收不是“页面能打开”，而是：

- 在计划中添加实例成功；
- 增删改查能工作；
- 刷新后数据还在；
- 同一 Plan 的两个同类型实例数据不串；
- 两个 Plan 之间数据不串；
- 用错误的 `plan_id/module_id` 调接口会被拒绝；
- 前端构建和后端启动日志没有报错。

至少跑完这些，才继续加第二个 Module 或 Card。

## 继续扩展

第一条 Module 稳定后，再做：

- 第二个 Module，例如 `shopping_list`；
- 一个全局 Card，例如 `expiry_reminder`；
- AI 调用，复用 `llm_caller`；
- 定时任务、文件上传、外部 API。

顺序应该是：**先稳定一条数据链，再加节省时间的入口。**
