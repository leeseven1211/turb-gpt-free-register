# 业务数据口径与源码入口

## 批量任务与报告

`create_batch` 按名单 ID 和修订号受理批次。固定名单由 `freeze_selection` 保存。报告 `get_task_report` 的“当前结果”逐账号选最近请求轮次，“历史轮次”取指定轮次成员名单。报告读取整个范围，与明细表当前页独立。[批次受理](../../core/bulk_operations/service.py) · [名单冻结](../../core/storage/operations/bulk_selections.py) · [报告读取](../../core/storage/operations/bulk_report.py)

列表成功率的分母是成功、部分成功和失败的账号数之和，分母为零显示“—”。报告按各账号执行链的首次开始至最后结束计算耗时，并行步骤只计一次。只有范围已结束、全部目标进入终态且统计投影已追平，报告才标为完成。[列表统计 `resultSummary`](../../frontend/src/features/bulk/bulkListPresentation.ts) · [报告聚合 `aggregate_report`](../../core/storage/operations/bulk_report.py)

## 账号与贩卖区

`add_accounts` 读取来源账号，用 `source_id + account_id` 创建或找到销售条目。加入时保留来源账号和归档状态。活跃账号范围的查询会排除本机已有、且尚未释放的销售条目。[加入与状态操作](../../core/sales/service.py) · [账号查询范围 `resolve_query_scope`](../../core/storage/accounts/query_scope.py) · [查询条件 `compile_account_predicates`](../../core/storage/accounts/query.py)

移出使用销售条目 ID。`release_items` 核对活动销售任务、来源账号，有店铺绑定时还查原商品库存和成交记录。核验通过才将条目标为 `released`。原账号之后是否出现在活跃列表，仍取决于归档及其他范围条件。再次显式加入时，只有无销售历史的纯待售条目能由 `add_item` 直接恢复。[移出核验](../../core/sales/service.py) · [条目状态与事件](../../core/sales/store.py)

## Codex 授权与远端同步

凭证的个人空间显示同邮箱、同空间会话中的昵称，Team 显示精确工作区名称。Sub2API 上传以邮箱、工作区和成员身份共同匹配；新建导入禁止覆盖已有记录，并核对回执与回读身份。同邮箱不同空间不视为同一条远端账号。[名称读模型](../../core/storage/codex/workspace_metadata.py) · [身份与上传](../../core/integrations/sub2api/client.py)

手动选择凭证重跑会固定凭证 ID、工作区、成员与类型，执行前在账号租约内复核，最终 Token 还须匹配目标身份。[受理](../../core/codex/bulk_submission.py) · [目标核验](../../core/codex/reauthorization_target.py)

当前自动巡检的 OAuth 子任务仍使用账号级工作区解析，未沿用手动重跑的精确凭证目标。同邮箱存在多个空间时可能授权失败，或被后续同步的身份校验拒绝；这一路径需要另行设计和验证。[巡检子任务](../../core/integrations/sub2api/monitor_collections.py) · [目标回退](../../core/codex/reauthorization_target.py)

## Team 成员与邀请

Team HTTP 成功响应含 `ok: true`、`request_id` 和 `data`，错误响应含 `ok: false`、`request_id` 和 `error`（`code/message/field/retryable/details`）。本地实体 ID 使用正整数十进制字符串传递。写入按幂等键、路径和请求内容复用回执。同一键不能改作其他请求。读取以及候选解析、加入预检这两个只读 POST 均无需幂等键。[HTTP 边界](../../webui/routes/teams.py) · [ID 与幂等键校验](../../core/teams/validation.py) · [前端请求适配](../../frontend/src/api/teams.ts)

`preview_join` 计算候选和容量，`submit_join` 保存目标账号、邮箱快照及加入请求，返回受理回执。工作区的邀请和成员分别由 `list_invitations`、`list_members` 读取。[预检与受理](../../core/teams/service.py) · [邀请与成员查询](../../core/storage/teams/reads.py)

账号的 Team 归属取已核验的成员记录。`apply_sync_snapshot` 写入同步结果，`get_account_memberships` 读取 `joined` 关系。优先按账号 ID 关联，未绑定 ID 的成员只能通过唯一匹配的邮箱关联。邀请已发送本身不足以确认成员身份。[同步写入](../../core/storage/teams/joins.py) · [账号归属读取](../../core/storage/teams/reads.py)

## 邮箱库存与服务归属

库存列表由 `list_email_pool` 按来源、状态、搜索等条件分页。注册库存的 `summary` 与 `claim` 共用领取资格条件，除行状态外还核对占用和来源条件。因此列表中标为可用的行数可能高于当时实际可领取的数量。[列表查询](../../core/storage/admin_repository.py) · [库存统计与领取](../../core/email/inventory.py)

服务归属按完整邮箱地址记录。`enqueue_import_many` 保存本地永久导入事实并追加 `openai` 标签，`validate_fact` 单独核对 Butler 的永久事实回执。这个标签表示曾导入该服务。当前租约、是否已注册和能否再次领取各有独立记录。退回时按原交接关系处理。[服务事实与退回](../../core/email/email_butler/service_facts.py)

## 任务观测与错误分类

Task 标识逻辑任务，Run 标识一次执行。查询某次执行的进度、事件与日志时，同时使用 `task_id`、`run_id`。`list_run_events` 用事件 ID 续读，`read_run_logs` 用文件游标续读。诊断观测由 `record_native_observation` 或 `record_legacy_observation` 绑定到对应 Run 的事件。[执行查询](../../core/operations/query_service.py) · [观测写入](../../core/storage/operations/observations.py)

任务进度经 `build_progress_snapshot` 汇总当前 Run 的事件、阶段实例与回执。历史事件先按来源适配，再按 Run 和线路归属投影，旧线路的步骤与失败进入各自的线路记录。注册批次列表通过 `registration_progress_summary` 生成短摘要。 阶段词汇、任务模板和展示条件独立维护，阶段解析沿用原入口与历史原始阶段映射。[阶段入口](../../core/operations/stages.py) · [词汇](../../core/operations/stage_catalog.py) · [模板](../../core/operations/stage_templates.py) · [展示条件](../../core/operations/stage_presentation.py)[进度快照](../../core/operations/progress.py) · [线路归属](../../core/operations/progress_routes.py) · [注册短摘要](../../core/operations/registration_progress_summary.py)

根因、证据和展示短语分别有对应入口。`normalize_diagnostic` 结合当前执行身份与证据选择主因，`project_diagnostic` 根据原因目录生成原因和类别标签。旧错误结构的短摘要由 `short_error_label` 按结构化字段映射。排查时以同一 Run 的原始事件和诊断证据为准。[诊断归一](../../core/operations/diagnostics/normalize.py) · [诊断展示](../../core/operations/diagnostics/presentation.py) · [错误短语](../../core/operations/error_labels.py)
