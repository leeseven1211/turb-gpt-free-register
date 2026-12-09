# 任务终态诊断覆盖

下表按 `core/operations/stages.py` 的实际类型列出入口和回归文件。原生 handler 一栏指 runtime manifest 或各域注册函数实际绑定的方法。测试列给出可以定位的断言范围。带「旧模板」的两行只有历史消费入口。HTTP、页面与查询由公共读模型消费，不据此宣称每个类型分别跑过浏览器。

## 持久化和读取

| 路径 | 终态事实与消费者 | 回归证据 |
| --- | --- | --- |
| 原生 | handler 返回或 context 主动完成 → `runtime.finish_run` → 锁定本次 Run 后写诊断。等待/defer 沿用原结算语义。 | `tests/operations/test_diagnostic_gateway.py`、`tests/operations/test_diagnostic_behavior_compatibility.py` |
| 旧账号任务 | `legacy_task_store.finish_task` → `projection.sync_account_task`，在同一 cursor 为已投影的对应 Run 首写。 | `tests/operations/test_diagnostic_read_model.py` 中 compatibility 两项 |
| 注册 | 终态 Job 与 RegistrationRun 投影后，按 Run/Job/Attempt/执行身份与来源摘要调用 `refresh_registration_diagnostic`。独立 CLI 归属原 RegistrationRun。 | `tests/operations/test_registration_diagnostic_projection.py`、`tests/registration/test_protocol_standalone.py` |
| 共享查询和 API | 公开默认展示最新 Run，历史按指定 Run；列表、详情、progress 和结果关键词搜索直接读取持久诊断。普通 GET 不核对来源或事件指纹，不自动补写。已有快照为 ready，无快照为 legacy。 | `tests/operations/test_diagnostic_read_model.py`、`tests/operations/test_diagnostic_filter_store.py`、`tests/operations/test_diagnostic_api_filters.py` |
| 共享页面 | 任务中心列表和详情消费后端主原因、证据缺口与次要原因。注册表格、日志及 batch slot 走按 Job 映射的实际 Run。 | `frontend/src/features/tasks/diagnostic.test.ts`、`frontend/src/features/tasks/diagnosticItems.test.ts`、`frontend/src/features/registration/RegistrationPage.test.ts`；注册 HTTP 在上述 read_model 用例 |
| 历史 | 41 个注册项分发到各域历史适配器，与同 Run 的受控事实一并规范化。没有原始证据的历史记录可表达 missing。 | `tests/operations/test_diagnostic_type_coverage.py` 的逐类型无证据用例及跨执行范围测试 |

## 类型与实际入口

下列模块以 `core/` 为代码根，测试模块以 `tests/` 为根。同一格中的「旧」指仍可被已存在的旧任务调用的入口。「原生」与「注册」采用上表相应持久化及读路径。

| 类型 | 实际终态入口和持久化 | 已有回归文件与所查事实 |
| --- | --- | --- |
| `twofa_retry` | `codex.retry_service.run_twofa_worker`；注册 Job 包装 `registration.service._run_twofa_retry_job` | `accounts/test_twofa_diagnostic_contract.py`，原生及旧任务回执 |
| `account_setup_retry` | `accounts.setup_execution.handle_native_account_setup`、旧 `codex.retry_service.run_twofa_worker` | `accounts/test_account_setup_step_results.py`，多步骤各自结果 |
| `password_setup` | 同一 `handle_native_account_setup`，密码单步；旧设置 worker | `accounts/test_account_setup_diagnostic_contract.py`、`accounts/test_password_reset_p1.py` |
| `password_change` | `accounts.setup_execution.handle_native_account_setup` 的变更模式 | `accounts/test_account_setup_diagnostic_contract.py`、`accounts/test_account_setup_step_results.py` |
| `password_reset_required` | 同一 `handle_native_account_setup`，调用 `run_protocol_password_reset(prime_login=True)` | `accounts/test_account_setup_diagnostic_contract.py` 的五个真实前置边界、两种有效重置要求及历史身份；`operations/test_diagnostic_type_coverage.py` 的实际重置动作；未单独执行真实账号或浏览器验收 |
| `twofa_setup` | `accounts.setup_execution.handle_native_account_setup` 的设置单步 | `accounts/test_account_twofa_direct.py`、`accounts/test_twofa_diagnostic_contract.py` |
| `twofa_change` | `accounts.setup_execution.handle_native_account_setup` 的变更单步 | `accounts/test_account_twofa_direct.py`、`accounts/test_account_setup_step_results.py` |
| `email_change` | `accounts.email_change.service._handle_email_change` | `accounts/test_email_change_reporting.py`，原写回结果及次因 |
| `live_check` | `accounts.liveness.service._handle_live_operation`、旧 worker/report | `accounts/test_accounts_health_diagnostic.py`，查活预检 |
| `token_refresh` | `accounts.liveness.service._handle_live_operation` 的强制刷新模式 | `accounts/test_roxy_token_refresh_driver.py`、`accounts/test_accounts_health_diagnostic.py`，读回与实际回执 |
| `plan_check` | `accounts.plans.service._handle_plan_operation`，另有逐国、旧任务和内联调用方 | `accounts/test_plan_failure_causes.py`、`accounts/test_accounts_health_diagnostic.py` |
| `deactivation_mail` | `accounts.deactivation.mail_scan._handle_deactivation_operation` 及旧扫描 worker | `accounts/test_deactivation_mail_reporting.py`，单项和共享目标 |
| `account_inspection` | `accounts.inspection.service._handle`；无需入队的快照子项在 `storage.accounts.inspections._create_children` 直接结算 | `accounts/test_account_inspection.py`、`accounts/test_accounts_health_diagnostic.py` |
| `account_inspection_batch` | `storage.accounts.inspections.create_inspection/reconcile_parent_cur`，重跑集合另由 `inspection_retry_many._finish_parents` 更新 | `accounts/test_account_inspection.py`，空批及子项结果计数 |
| `account_inspection_item` | 旧模板，当前创建器的 ITEM_TYPE 为 `account_inspection`；旧行进入历史适配与共享读取 | `operations/test_diagnostic_type_coverage.py`、`accounts/test_accounts_health_diagnostic.py` |
| `codex_retry` | `codex.operation_service._execute_run`、旧 `codex.retry_service.run_worker` 及 `registration.service._run_codex_retry_job` | `codex/test_codex_operation_semantics.py`、`codex/test_settlement_codex.py` |
| `codex_token_refresh` | `codex.token_refresh_service._handle_operation_context`、同步刷新和旧任务委托 | `codex/test_codex_token_refresh_durable.py`、`codex/test_codex_task_diagnostics.py` |
| `c2a_scan` | `integrations.c2a.monitor._handle_scan` | `codex/test_codex_task_diagnostics.py`、`integrations/test_c2a_monitor.py`，本轮关联执行 |
| `c2a_session_reimport` | `integrations.c2a.manual_sync._handle` | `integrations/test_c2a_manual_sync.py` |
| `sub2api_scan` | `integrations.sub2api.monitor._handle_scan` | `codex/test_codex_task_diagnostics.py`，巡检使用实际修复 Run |
| `sub2api_sync` | `integrations.sub2api.jobs._handle` | `codex/test_codex_task_diagnostics.py`，确认与代次写回 |
| `sub2api_manual_upload` | `integrations.sub2api.manual_upload._handle` | `integrations/test_sub2api_manual_upload.py`，成功回执及写回 |
| `extract_link` | `extract_link.service._handle_extract_operation`；已结束 Run 的独立确认见 `storage.extract_link.jobs._reconcile_completed_payment` | `extract_link/test_independent_payment_integration.py`、`extract_link/test_extract_commerce_diagnostic.py` |
| `sales_sync` | `sales.runtime._execute`、`sales.jobs.execution` | `sales/test_sales_service.py`、`sales/test_sales_task_diagnostic.py`，独立读回和写回 |
| `account_completion` | `accounts.completion_execution.handle_native_account_completion/run_account_completion_worker`；依赖写回 `storage.operations.runtime.apply_task_dependency_result` | `accounts/test_completion_dependency_diagnostic.py`、`accounts/test_completion_execution_boundaries.py` |
| `team_probe` | `teams.execution._probe`，含身份子项或协调父 | `teams/test_execution.py`、`teams/test_task_diagnostic_aggregation.py` |
| `team_sync` | `teams.execution._sync` | `teams/test_execution.py`、`teams/test_sync_availability_execution.py` |
| `team_reverify` | `teams.execution._reverify` | `teams/test_execution.py`，切换负责人仍保留原回执 |
| `team_join_request` | `teams.execution._join_request` | `teams/test_task_diagnostic_aggregation.py`，逐目标计数 |
| `team_join` | `teams.execution._join` | `teams/test_execution.py`，当前父子关系与既有状态 |
| `team_invite` | `teams.execution._invite` | `teams/test_execution.py`，邀请子执行及失败状态 |
| `team_accept` | `teams.execution._accept` | `teams/test_execution.py`，接受子执行及既有回执 |
| `team_member_roles` | `teams.role_changes.execute_member_roles` | `teams/test_member_roles.py`，当前轮次与明细 |
| `team_member_leave` | `teams.member_leaves.execute_member_leaves` | `teams/test_member_leaves.py`，当前实际子任务 |
| `team_outbox_drain` | `teams.execution._drain` | `teams/test_task_diagnostic_aggregation.py`，原异常与 defer |
| `bulk_mutation` | `operations.bulk_mutation_worker._handle_claimed_bulk_mutation` | `operations/test_bulk_aggregate_diagnostic.py`、`operations/test_aggregate_diagnostic_contract.py` |
| `bulk_terminate` | 旧模板，当前 worker 登记 `task_terminate_bulk`；旧 Run 经历史批量适配 | `operations/test_diagnostic_type_coverage.py`、`operations/test_aggregate_diagnostic_contract.py` |
| `task_terminate_bulk` | `operations.bulk_terminate_command.handle` | `operations/test_bulk_terminate_command.py`、`operations/test_bulk_aggregate_diagnostic.py` |
| `registration` | `registration.service._run_one_job`、独立 `registration.standalone`；子任务协调另经 `storage.operations.runtime._reconcile_parent_task_cur` | `registration/test_registration_route_worker.py`、`registration/test_protocol_standalone.py`、`operations/test_registration_diagnostic_projection.py` |
| `registration_resume` | 注册 worker 与旧 `accounts.operation_handlers.handle_native_registration_resume`；旧包装按来源缺失、入队异常、拒绝、已转交四种结果观察，不替代真实子任务结果；父任务直接收口见 `storage.operations.registration_completion.reconcile/reconcile_parent_registration_job_for_child` 及通用父协调 | `operations/test_registration_followup_closeout.py`、`operations/test_diagnostic_terminal_coverage.py`、`registration/test_registration_task_diagnostic.py`；`accounts/test_registration_resume_diagnostic.py` 覆盖 handler→结算→API（handler→结算→API 四种出口已通过隔离 PG 验收） |
| `sentinel_maintenance_check` | `maintenance.sentinel._handle_check` | `auth/test_sentinel_maintenance.py`、`registration/test_registration_task_diagnostic.py` |

## 跨类型终态

`runtime.request_run_cancel` 可直接使排队 Run 结束。进程恢复有 `recovery._recover_participating_one` 与 `recover_interrupted_runtime_runs` 两个写入口。批量入口另见 `bulk_control_facts.cancel_owned_runs_many`、`bulk_retry_reconcile._write_changes`、`bulk_retry_registration.reconcile_registration_many`、`registration.batch_stop.request_stops` 和对应批量投影。抽链的集合取消走 `extract_link.bulk_cancel._cancel_chunk`。旧事实投影还有 `projection._repair_terminal_task_projection`。这些都是独立的数据库写入口，应以其各自测试核对是否写入本次 Run 的诊断。

父协调器结算曾经观察到的各子任务状态，可形成计数。只有子 Task 的当前指针、没有本轮接管的确切子 Run 时，不能据此把子原因当作父执行的主因。补项收口或正式更正改变已终态结果时，在写入侧更新诊断并追加修订；相同结果的同步重放保留原修订。普通查询只展示已保存快照。
