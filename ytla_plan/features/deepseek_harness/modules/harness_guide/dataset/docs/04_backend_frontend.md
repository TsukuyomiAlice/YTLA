# 前后端最小纵切

这一章只看一条能跑通的最小链路：一个 Module 读自己的数据，前端能展示和修改。

## 后端路由

在 `routes/` 下建一个以 `route` 开头的文件：

```python
from flask import Blueprint, jsonify, request
from core.classic.frame._type.func.loggerConfig import router_log
from features.home_inventory.modules.item_tracker.process import processItemTracker

home_inventory_item_tracker_bp = Blueprint('home_inventory_item_tracker', __name__)

@home_inventory_item_tracker_bp.route('/item_tracker/items', methods=['GET'])
@router_log
def list_items():
    plan_id = request.args.get('plan_id', type=int)
    module_id = request.args.get('module_id', type=int)
    if not plan_id or not module_id:
        return jsonify({'success': False, 'message': '缺少 plan_id 或 module_id'}), 400
    return jsonify(processItemTracker.list_items(plan_id, module_id))
```

规则：

- 文件以 `route` 开头；
- Blueprint 变量以 `_bp` 结尾；
- Blueprint 变量和名称使用 `{type}_{subtype}` 形式，避免不同 feature 下同名 subtype 冲突；路径保持全局唯一；
- 不要在 route 里写 SQL；
- 返回结构保持统一，例如 `success`、`data`、`message`。

动态扫描会捕获导入错误并打印，但应用仍可启动。接口返回 404 时，先去后端日志找 Blueprint 注册记录。

## 数据层

如果按 Module 实例隔离：

```python
from core.classic.frame.database.func import sqliteConnector

def list_items(plan_id, module_id):
    rows = sqliteConnector.execute_cursor_plan_module(
        plan_id,
        module_id,
        'inventory',
        'SELECT ITEM_ID, NAME, QUANTITY FROM ITEMS ORDER BY ITEM_ID',
        ()
    )
    return {'success': True, 'data': rows}
```

路径会是：

```text
{DATA_SOURCE_PATH}/plan_<plan_id>/module_<module_id>/inventory.db
```

`sqliteConnector` 会自动建目录和数据库文件，但不会自动建表。用一个幂等的初始化入口：

```sql
CREATE TABLE IF NOT EXISTS ITEMS (
  ITEM_ID INTEGER PRIMARY KEY AUTOINCREMENT,
  NAME TEXT NOT NULL,
  QUANTITY REAL DEFAULT 0
)
```

不要用字符串拼接用户输入。参数化查询是默认规则。需要 Plan 级共享数据时用 `execute_cursor_plan`；只有真正全局共享的数据才考虑 feature 级数据库和 `config_database_sqlite.py`。

## 前端上下文

Module 里的组件通过当前上下文拿到实例：

```ts
import { useModuleProcessStore } from '@/core/classic/modules/moduleCard/stores/moduleProcessStore.ts'

const processStore = useModuleProcessStore()
const planId = processStore.belongPlanId
const moduleId = processStore.moduleId
```

这个 Module 实例的 `moduleId` 是数据库里的实例 ID，不是 subtype 名。不要把 `moduleId` 写死在 service 或组件里。

## Service、Store、组件

推荐三层：

```text
components -> stores -> services -> backend API
```

- `services/` 封装 fetch、URL、响应类型；
- `stores/` 持有加载态、错误态、当前文档、表单和结果；
- `components/` 只负责渲染和用户交互。

组件不直接拼 URL，service 不持有界面状态。前端使用 `VITE_API_BASE`，不要自己改成一个新的硬编码地址。

如果 Module 需要注册文件，使用生成的：

```text
registries/<subtype>ModuleConfig.ts
registries/registries.ts
flows/<subtype>FlowManager.ts
```

生成的 `registries.ts` 会注册模块和 Flow。不要手工在 `main.ts` 里再 import 一遍。

## 数据可能不在这里

这个 Guide Module 不需要自己的业务数据库。它读取的是 feature 内的 Markdown 数据集：

```text
modules/harness_guide/dataset/docs/*.md
```

后端只负责列出文档、读取内容、生成规划结果；前端负责阅读器和配置器。这个例子说明：**不是每个 Module 都必须有 DAO 和数据库。** 只有需要持久化用户数据时，才引入存储层。

如果后面需要用户收藏、阅读进度，再增加独立的 Plan/Module 级数据，不要和指南 Markdown 混在一起。

## 验证顺序

1. 后端健康检查；
2. 启动日志里能看到 Blueprint；
3. 接口直接能返回数据；
4. 前端能渲染；
5. 刷新后仍能打开；
6. 模块能加入 Plan；
7. 两个实例不串数据；
8. `npm run type-check` 和 `npm run build` 通过。
