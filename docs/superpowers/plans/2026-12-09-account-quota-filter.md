# 账号额度列筛选实施计划

> **执行说明：** 按 `superpowers:executing-plans` 执行，使用直接相关回归及一次独立代码审查。

**目标：** 账号额度列支持按完整窗口组合多选筛选，列表、统计、轮询、跨页选择和批量范围保持一致。

**方案：** 复用现有列头筛选与版本化 `AccountQuery`。新增动态筛选字段 `quota`，从已保存的 `quota_windows` 生成去重、稳定排序的窗口组合，例如 `five_hour+daily` 与 `daily`；标签显示 `5H + DAY` 与 `DAY`。不修改额度查询或注册行为，不新增存储迁移。

**技术栈：** Vue、TypeScript、现有 JavaScript 查询适配器、Flask、PostgreSQL JSONB。

## 全局约束

- 在独立工作区实施；保留主工作区现有修改，不使用递归删除命令。
- 账号窗口优先于本次查询状态；无窗口按现有界面顺序区分 `pending`、`failed`、`empty`、`unqueried`。
- 未识别的非空窗口归入 `other`，不误判为未查询；已知窗口包括 `five_hour`、`daily`、`weekly`、`monthly`、`custom`。
- 同列多选 OR、不同列 AND，分面只排除自身条件；完整组合精确匹配。
- 存储回归仅连接本机 `turb_test`，继承 `PostgresTestCase` 使用独立 schema。
- 前端构建在本地完成；不推送或部署到未指定的实例。

## 审查重点

- `DAY` 与 `5H + DAY` 精确区分，窗口顺序和重复不影响组合。
- 查询失败保留的历史窗口、空窗口及异常 JSON 不产生漏筛或 SQL 异常。
- 列表、轮询、计数、动态分面及批量固定名单共用条件。
- 查询条件在 URL、跨页选择、批量操作和筛选摘要中不丢失。
- 新增筛选不影响既有账号范围及注册主流程。

## 任务 1：补齐额度筛选完整链路

**文件：** `core/accounts/query.py`、`core/storage/admin_repository.py`、`webui/routes/accounts.py`、`contracts/accounts.openapi.json`、`webui/static/js/shared/account-query.js`、`webui/static/js/shared/common.js`、账号前端筛选与状态文件、直接相关测试及 README。

- [x] 先添加账号 API、SQL 查询与分面回归，确认缺少额度筛选时失败。
- [x] 为共享账号查询增加 `quota`，在只读仓储生成窗口组合和空窗口状态投影，两个读取接口接收新条件。
- [x] 更新 API 契约和生成类型，列头增加额度筛选，查询适配器、分面保留和摘要支持 `quota`。
- [x] 运行直接相关后端、前端回归及 `npm --prefix frontend run build`，检查文档与 diff。
- [ ] 独立审查改动并修复实质问题；按小改动约定合并本地 main，保留用户已有改动。

## 执行记录

- 已确认根因：额度只有展示投影，前后端筛选字段均缺失。
- 已建立隔离工作区并复用现有依赖；测试入口已核验连接 `127.0.0.1:55432/turb_test`，禁用 dotenv 与生产放行。

- 前端账号与批量相关回归：40 个文件、609 项通过；类型检查与构建通过。
- 后端额度、账号多选与批量查询回归通过；分面完整响应预期补充额度后，分面模块 8 项及 65 个子用例通过。
- 独立代码审查通过。用户要求只合并本地 main，不部署、不重启、不推送。
