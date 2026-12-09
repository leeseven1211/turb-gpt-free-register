# 贩卖区移出入口实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在贩卖区提供可确认、可重试的单条与批量移出操作，并部署 Oracle。

**Architecture:** 前端调用已有释放 API；服务端继续核验平台库存、订单和活动任务，页面负责确认及逐项反馈。

**Tech Stack:** Vue 3、TypeScript、Vitest、现有 Waitress + worker 部署工具。

**Spec:** `docs/superpowers/specs/2026-12-09-sales-release-ui-design.md`

## Global Constraints

- 用户已有未提交改动必须保留，全部开发在当前独立工作区。
- 中文文案；禁止 `rm -r` / `rm -rf`。
- 仅接入已有 `POST /api/sales/items/release`，不调整后端或注册行为。
- 保留跨页选择，不添加账号数量限制。
- 前端产物必须本地构建并提交，Oracle 不运行 npm。

## Review Focus

- 确认及取消不会误发真实账号操作，行内操作不包含其他勾选项。
- 跨页选择完整传递，不用当前页替代。
- 部分失败或网络失败保留重试上下文和具体错误。
- 请求未结束时防重复点击及弹窗意外关闭。
- 删除末页最后一项后返回有效页，列表与统计同步。

### Task 1: 接入释放 API 与销售页面操作

**Files:** `frontend/src/api/sales.ts`、`frontend/src/features/sales/useSalesList.ts`、`frontend/src/features/sales/SalesPage.vue`、相关前端测试、`README.md`、本地构建产物。

**Interfaces:** 消费 `POST /api/sales/items/release` 的 `{item_ids:number[]}`；响应沿用逐项回执和 `success_count`、`failed_count`，额外 `released_count:number`；输出单条及批量确认入口。

- [x] 运行现有销售页面测试建立基线；先补取消、单条、跨页、部分失败、网络失败、重复提交、末页回退和 API 请求测试，确认新增用例失败。
- [x] 实现最小接入，沿用既有弹窗、按钮、逐项回执与通知。释放成功后刷新、取消成功项勾选；失败项保留。
- [x] 运行直接相关测试，确认通过；运行 `npm --prefix frontend run build`，检查 README 链接及 `git diff --check`。
- [x] 更新 README 删除“页面没有释放按钮”的过期说明；提交源码、测试、说明和构建产物，等待根代理审查。

### Task 2: 审查与 Oracle 发布

**Files:** 无额外产品文件，使用现有 `tools/deploy.py`。

**Interfaces:** 消费 Task 1 的已审查提交；输出 Oracle 部署回执和浏览器验收证据。

- [ ] 独立 review diff，核对用户改动未混入。
- [ ] 合并 main、推送 self，核对推送 SHA；只读确认 Oracle 工作区及版本关系。
- [ ] 预览并执行 `python3 tools/deploy.py oracle --revision <SHA> --apply`；活动资源非空时按工具等待，不强杀。
- [ ] 核验双角色 PID/cwd、版本、端口、日志及 health/ready/login；真实浏览器验收入口与取消，不移出真实账号。
