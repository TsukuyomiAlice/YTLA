# Scaffold 与注册

## Scaffold 是正确的入口，但不是万能生成器

`scaffold` 的价值是让新建功能先拿到一套结构正确的目录，而不是让业务代码凭空出现。当前后端生成器主要创建目录和 `__init__.py`，前端会创建空组件、FlowManager、ModuleConfig、registry、service 与 store。

所以正确预期是：

```text
scaffold 负责结构
人和 AI 负责业务
测试负责证明它真的接上了
```

## 一次请求生成 Module

```json
{
  "is_core": false,
  "type_name": "home_inventory",
  "structure": "modules",
  "sub_type_name": "item_tracker",
  "gen_backend": true,
  "gen_frontend": true
}
```

字段含义：

- `is_core`：新业务必须为 `false`；
- `type_name`：feature 名；
- `structure`：`modules` 或 `cards`；
- `sub_type_name`：具体 Module/Card 的 subtype；
- `gen_backend/gen_frontend`：是否生成对应一侧。

第一次生成具体 subtype 时，会自动补 `_type`。新增第二个 Module 时只传新的 subtype。

## Type 级的 classic 文件要单独检查

当前 `scaffold` 有一个已知问题：给一个全新的 feature 直接生成具体 Module 时，父级 `_type` 的通用目录能创建出来，但 classic 的 type 级 avatar/locale 可能缺失；单独补跑 type 级生成时，type avatar 的生成器还会出现参数个数错误。

因此在“添加模组”页面里如果分类名显示成 i18n key 或没有图标，先手动补：

```text
modules/_type/avatar/Avatar.vue
modules/_type/locales/zh.json
modules/_type/locales/en.json
```

并把 `type_name`、`type_description` 写进去。不要因为 type 级生成失败就认为整个 feature 没生成。

## 前端和 CARD 注册要注意

Module 的具体 `registries.ts` 会以 `(moduleType, moduleSubType)` 组合键同时登记 `createModuleRegistry` 和 `createModuleFlowRegistry`，通常不需要手改。

Card 不一样。生成器生成的：

```text
cards/_type/registries/registries.ts
```

当前只是注释占位，需要手动接：

- `createCardRegistry`；
- `createCardEditorFlowRegistry`；
- 对应 card 的 registry；
- 编辑器 FlowManager。

Card 的 `Type` 是 feature 名，`subType` 是 card 名。Card 本身是全局的，不隶属 Plan，不要假设它有 `plan_id`。

## 后端 subtype 自动发现与 AVAILABILITY

后端不再维护硬编码的 `valid_subtypes`。添加 Module 时，后端扫描 `ytla_plan/features/<type>/modules/<subtype>/`，要求目录是一个有效的 Python 包（含 `__init__.py`），并读取 `utils/settings.ini`：

```ini
[settings]
AVAILABILITY=TRUE
```

- 新 subtype 由 scaffold 自动写入 `AVAILABILITY=TRUE`；
- 父级 `_type/utils/settings.ini` 由其下任一 subtype 是否为 TRUE 汇总；
- `_type` 永远不会进入可添加列表；
- 缺失 `settings.ini` 的 subtype 按不可用处理并记录告警；
- 同一个 `(type, subtype)` 组合重复时报错，不同 type 可以复用同名 subtype。

结果在进程内首次校验时计算并缓存。前端注册表能看到 Module，不代表后端一定允许添加，仍要检查目录、Python 包与 `settings.ini`。

## 哪些地方不用手改

- `app.py`：路由是扫描注册的；
- `main.ts`：前端注册表是 glob 加载的；
- `featuresRegistry.ts`：feature 级注册不是手工列表；
- `PLANS`/`MODULES` 表：核心已经通用，不需要为新业务迁移表结构。

## 不要重复执行

同一具体 subtype 的脚手架可能覆盖已有的：

- 具体组件文件；
- locale 文件；
- registry 文件；
- FlowManager；
- service/store 骨架。

因此：

- 生成前提交工作区；
- 生成前确认 subtype 不存在；
- 不要在已完成的 Module 上重跑；
- 新增第二个 Module 时，只针对新的 subtype 调用。

如果生成失败，先看返回的 `success` 和错误的目录，判断是权限、路径还是生成器异常；不要把“结构已经创建一半”当作成功。
