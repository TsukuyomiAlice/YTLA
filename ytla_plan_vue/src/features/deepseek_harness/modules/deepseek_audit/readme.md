# deepseek_audit (frontend)

DeepSeek 使用审计模块前端：展示审计概览、运行记录、筛选、完整轨迹、token 与估算费用明细，并支持增量同步/回填本工程的 DSH 会话。Main 包含返回计划仪表盘按钮、刷新/同步、统计、筛选与运行列表；Sub 默认显示范围与边界说明，选中一条运行后切换为该轮完整详情并提供“返回默认信息”按钮。

- Main: `deepseek_harness.modules.deepseek_audit.main.*`
- API: `/deepseek_audit/overview`, `/deepseek_audit/runs`, `/deepseek_audit/runs/<run_id>`, `POST /deepseek_audit/sessions/sync`, `/deepseek_audit/pricing`
- 默认按 RMB 展示估算费用，原始币种与价格快照保留在每条运行记录中。
