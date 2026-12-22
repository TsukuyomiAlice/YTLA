# investment - transaction_management

交易记录管理模块，拥有当前 module 的 `transaction.db`。

## 接口（均为 POST）

- `/transaction_management/funds`：基金列表（按最近交易日期倒序）
- `/transaction_management/transactions`：某基金历史交易（按交易日期、交易编号倒序）
- `/transaction_management/pending`：全部待确认/待完成交易（x1 / x8）
- `/transaction_management/transaction`：单条交易
- `/transaction_management/add`：新增交易（仅允许 x1：01/11/21/31/41）
- `/transaction_management/update`：修改/确认交易（类别不可变；x1 -> x1/x8/x9，x8 -> x9，x9 只读）
- `/transaction_management/delete`：物理删除（任意状态）
