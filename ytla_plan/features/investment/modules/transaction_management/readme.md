<p>
 语言
 <a href="./docs/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./docs/readme/en-US/readme.md"> English </a>
</p>


# investment - transaction_management

version 1.0

后端语言及开发框架: Python-Flask  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-22

## 概念

交易记录管理模块，拥有当前 module 目录下的 `transaction.db`（多个 module 可各自拥有独立交易库）。
提供基金列表、某基金历史交易、待处理交易列表，以及新增（x1）、修改/确认（x1 -> x1/x8/x9、x8 -> x9）、只读查看（x9）和物理删除。

## 变更记录

### 2026-12-22
新建：从 `fund_transaction` 迁入交易 DAO、写入脚本与 `/transaction_management/*` 接口。
