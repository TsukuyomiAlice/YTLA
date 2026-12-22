<p>
 语言
 <a href="./documents/readme/zh-CN/readme.md"> 简体中文 </a>
 <a href="./documents/readme/en-US/readme.md"> English </a>
</p>


# investment - transaction_management

### YTLA特性

version 1.0

前端语言及开发框架: Vue3, typescript  
适用YTLA core版本: **classic**  
文件更新日期: 2026-12-22

## 概念

基金交易记录管理模块。每个 `transaction_management` 实例拥有自己的
`{DATA_SOURCE_PATH}/ytla_plan/plan_{plan_id}/module_{module_id}/transaction.db`，
支持新增（x1）、修改/确认（x1 -> x1/x8/x9、x8 -> x9）、只读查看（x9）与物理删除交易记录。

## 变更记录

### 2026-12-22
新建：从 `fund_transaction` 迁入交易写入、确认与删除功能。
