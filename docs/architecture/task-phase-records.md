# 任务阶段投影审计（41 个模板）

本报告只读核对真实入口并使用合成输入验证，不连接生产，不执行注册、远端账号操作或销售。Task2仅修改读模型、模板、展示与定向回归；执行器诊断边界由Task3负责。

## 投影约定

- `record_status=complete|gaps|unknown` 与业务 `state/display_status` 分开；`record_gaps=[{step_id,reason}]` 保留具体缺口。
- 同 Run、线路、当前认证边界后的明确Token可确认业务认证；未结束子阶段、历史失败、实例与原事件保持，不补造其成功/结束时间/耗时。
- Run成功和下一条note不能代替阶段结束；明确业务摘要只确认其对应结果并标明过程记录缺口，绝不使用Run起止时间伪造阶段时钟。
- 未记录条件保持unknown；明确未进入有具体原因。实际已发生分支不会因冻结配置/计划缺项而丢失稳定业务ID。

下表列举模板节点，不表示固定执行顺序或并行关系；实际执行顺序、线路和分支均从所选 Run 的事件读取。

## 逐模板清单

| # | 任务类型 | 模板阶段（另含result，非固定顺序） | 实际入口 | 边界与结论 |
| --- | --- | --- | --- | --- |
| 1 | `registration` | network、email、browser、authenticate、profile、token、codex、set_twofa、plan_check | core/registration/service.py；core/registration/dispatcher.py；core/accounts/operation_handlers.py | 注册/续跑驱动共享认证子阶段；浏览器与后续开关按冻结配置，旧wrapper转交不推断子任务成功；仅同Run/线路当前认证后的明确Token回执可确认认证业务 |
| 2 | `registration_resume` | network、email、browser、authenticate、profile、token、codex、set_twofa、plan_check | core/registration/service.py；core/registration/dispatcher.py；core/accounts/operation_handlers.py | 注册/续跑驱动共享认证子阶段；浏览器与后续开关按冻结配置，旧wrapper转交不推断子任务成功；仅同Run/线路当前认证后的明确Token回执可确认认证业务 |
| 3 | `codex_retry` | preflight、network、browser、auth_url、authenticate、workspace、phone_verify、consent、callback、credential、sub2api_sync | core/codex/operation_service.py；core/codex/retry_service.py | OAuth认证、短信/工作区和自动上传均保留条件；实际可选分支事件优先于旧配置/计划 |
| 4 | `twofa_retry` | network、browser、authenticate、set_twofa、plan_check | core/accounts/setup_execution.py；core/codex/retry_service.py | 按planned_steps与驱动保留实际分支；account_setup外层生命周期独立，不当成认证/改密成功；twofa_retry保留历史兼容 |
| 5 | `account_setup_retry` | network、plan_check、browser、authenticate、set_password、set_twofa | core/accounts/setup_execution.py；core/codex/retry_service.py | 按planned_steps与驱动保留实际分支；account_setup外层生命周期独立，不当成认证/改密成功；twofa_retry保留历史兼容 |
| 6 | `password_setup` | network、browser、authenticate、set_password | core/accounts/setup_execution.py；core/codex/retry_service.py | 按planned_steps与驱动保留实际分支；account_setup外层生命周期独立，不当成认证/改密成功；twofa_retry保留历史兼容 |
| 7 | `password_change` | network、browser、authenticate、set_password、password_completion | core/accounts/setup_execution.py；core/codex/retry_service.py | 按planned_steps与驱动保留实际分支；account_setup外层生命周期独立，不当成认证/改密成功；twofa_retry保留历史兼容 |
| 8 | `password_reset_required` | network、authenticate、set_password、password_completion | core/accounts/setup_execution.py；core/codex/retry_service.py | 按planned_steps与驱动保留实际分支；account_setup外层生命周期独立，不当成认证/改密成功；twofa_retry保留历史兼容 |
| 9 | `twofa_setup` | network、set_twofa | core/accounts/setup_execution.py；core/codex/retry_service.py | 按planned_steps与驱动保留实际分支；account_setup外层生命周期独立，不当成认证/改密成功；twofa_retry保留历史兼容 |
| 10 | `twofa_change` | network、browser、authenticate、set_twofa | core/accounts/setup_execution.py；core/codex/retry_service.py | 按planned_steps与驱动保留实际分支；account_setup外层生命周期独立，不当成认证/改密成功；twofa_retry保留历史兼容 |
| 11 | `account_completion` | plan、refresh_dispatch、account_setup_dispatch、network、plan_check、browser、authenticate、set_password、set_twofa、codex_dispatch | core/accounts/completion_execution.py；core/accounts/completion_dependencies.py | 分派成功与子任务结果分开；保留等待/失败子任务、后续计划及具体引用 |
| 12 | `live_check` | preflight、network、access_token | core/accounts/liveness/service.py | 只校验现有AT；内联刷新在父步骤隔离；401不扩大为账号停用 |
| 13 | `token_refresh` | preflight、network、authenticate、refresh_token、token | core/accounts/liveness/service.py | 认证、刷新与Token持久化分开；失败历史与未进入分支不批量涂绿 |
| 14 | `codex_token_refresh` | preflight、refresh_token、credential | core/codex/token_refresh_service.py | 与Task3新增credential_persist/credential_confirm边界对齐，归入稳定credential阶段；无独立重复凭据卡片 |
| 15 | `c2a_scan` | preflight、c2a_scan、c2a_repair | core/integrations/c2a/monitor.py | 扫描与修复分别记录；历史note只证明进入，后续note/Run成功不补造阶段结束 |
| 16 | `c2a_session_reimport` | preflight、c2a_resolve、c2a_authenticate、c2a_platform_oauth、c2a_safety、c2a_update | core/integrations/c2a/manual_sync.py | 定位、认证、Platform OAuth、安全策略与写回隔离；远端已满足时实际skipped记录优先 |
| 17 | `sub2api_scan` | preflight、sub2api_scan、sub2api_repair | core/integrations/sub2api/monitor.py | 配置/本地状态/远端扫描提前失败不得凭初始化processed=0制造扫描成功；summary只作为无时钟业务回执并标缺口 |
| 18 | `sub2api_sync` | preflight、sub2api_sync | core/integrations/sub2api/jobs.py | 旧代际superseded为跳过；真实同步与读回边界映射稳定sub2api_sync |
| 19 | `sub2api_manual_upload` | preflight、sub2api_sync | core/integrations/sub2api/manual_upload.py | 预检与上传/本地元数据读回边界映射；summary不套用Run起止时钟 |
| 20 | `bulk_mutation` | bulk_mutation | core/operations/bulk_mutation_worker.py | 实际分块实例保留；最终回执可确认聚合业务结果但不伪造阶段时钟 |
| 21 | `bulk_terminate` | bulk_terminate | core/operations/bulk_terminate_command.py；core/storage/operations/bulk_terminate.py | 历史兼容模板；当前持久终止类型为task_terminate_bulk，受理/结果与每个目标原Run保持隔离 |
| 22 | `task_terminate_bulk` | bulk_terminate | core/operations/bulk_terminate_command.py | 实际批量终止的单阶段；部分完成保留每项原结果，不推断原业务成功 |
| 23 | `account_inspection` | preflight、network、authenticate、token、plan_check | core/accounts/inspection/service.py；core/storage/accounts/inspections.py | 纠正真实ITEM_TYPE=account_inspection错配；本地有效/已删/已废只明确跳过未进入网络分支，实际事件优先 |
| 24 | `account_inspection_batch` | preflight、dispatch | core/storage/accounts/inspections.py | 父协调任务；子任务聚合计数不伪造dispatch成功或Run时钟 |
| 25 | `account_inspection_item` | preflight、network、authenticate、token、plan_check | core/accounts/inspection/service.py；core/storage/accounts/inspections.py | 保留旧名称兼容，真实新建项为account_inspection；认证/token/plan映射保持兼容 |
| 26 | `team_probe` | manager_auth、workspace_discovery、permission_check | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 27 | `team_sync` | manager_verify、state_check、persist | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 28 | `team_reverify` | manager_verify、persist | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 29 | `team_join_request` | state_check、dispatch | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 30 | `team_join` | manager_verify、state_check、invite、member_auth、accept、member_verify、persist | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 31 | `team_invite` | manager_verify、state_check、invite、persist | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 32 | `team_accept` | member_auth、accept、member_verify、persist | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 33 | `team_member_roles` | manager_verify、state_check、role_change、persist | core/teams/role_changes.py | 父协调与单成员执行分开；manager/state/role/persist原失败和重试实例保留 |
| 34 | `team_member_leave` | member_auth、state_check、member_leave、persist | core/teams/member_leaves.py | 成员身份、状态与退出/持久化按实际回执；未确认退出不制造成功 |
| 35 | `team_outbox_drain` | dispatch | core/teams/execution.py | 管理/成员认证、状态检查、邀请/接受/持久化按实际回执；父协调等待不冒充成员动作；结束缺口单独显示 |
| 36 | `sentinel_maintenance_check` | preflight、sentinel_check | core/maintenance/sentinel.py | 预检与候选资源校验分别记录；仅明确回执确认结果，无Run时钟代填 |
| 37 | `sales_sync` | preflight、sales_sync、sales_listing、sales_archive | core/sales/runtime.py；core/sales/jobs.py | 按冻结action=list/sync与archive_only过滤适用分支；action未知保持条件未知，已发生其他分支恢复稳定ID |
| 38 | `plan_check` | preflight、network、refresh_token、plan_check | core/accounts/plans/service.py | 可选AT刷新与逐国实例隔离；真实事件按稳定ID保留，缺失时间不制造耗时 |
| 39 | `deactivation_mail` | preflight、mailbox_scan | core/accounts/deactivation/mail_scan.py | 邮箱来源不支持/未进入与查询失败分开；扫描事实由实际事件确认 |
| 40 | `extract_link` | preflight、access_token、refresh_token、extract_link、remote_sync、payment、plus、aftercare | core/extract_link/service.py | 提链、支付、到账与查活独立；旧metadata缺失但实际optional事件存在时恢复稳定ID，不误成unknown |
| 41 | `email_change` | email、network、submit_email、login_password、email_otp | core/accounts/email_change/service.py | 邮箱、网络、发起、重认证与新邮箱OTP按实际边界；明确跳过与未知条件分开 |

## 验证范围

新增纯输入输出回归逐个覆盖41模板所有稳定业务节点、明确终态/开记录/无证据、Run成功无业务回执、巡检三种本地短路、销售三分支/未知action/反向实际证据、认证跨Run/线路/重入/迟到Token/缺结束实例、C2A note历史、后台摘要无时钟、Codex真实凭据报告与Sub2API提前扫描失败。

有效红灯已观察：初始54失败/1通过；全41无回执检查8失败/33通过；可选实际节点检查extract_link失败；直接认证Token检查失败；Sub2API提前扫描失败3例失败；前端缺口文案2失败/22通过。最终通过结果见下方最终验证记录。

报告不等同真实业务验收；未提交、推送或部署。

## 最终验证记录

- 2026-12-09：通过 `tools/test_isolated.py`，独立 `turb_test` / `test_task_phase_records`，运行阶段记录、进度、关系、作业进度、Team子任务与Team阶段6份定向测试：302 passed，62 deselected（默认profile），36 subtests passed。
- 前端 `npm --prefix frontend test -- --run src/features/tasks/detail/flowPresentation.test.ts`：24项通过。
- `git diff --check`：本Task拥有文件通过。
- reviewer发现的Codex新凭据报告跨Task映射、Sub2API初始化计数误判、认证伪证据/迟到事件、冻结计划已满足但阶段跳过四类边界均已补有效失败再修复。

## 最终复核补充：阶段开始证据

明确终态事件仍确认原业务结果，事件时刻仅保留为已知结束时间；没有 running 或明确 started_at 时，success/failed/skipped/stopped 均不再把结束时刻代作开始，也不生成 0ms。成功或失败缺少开始记录/时间以 record_gaps 表达，明确未执行的 skipped 保留其跳过语义。正常 running→success 或成功回执明确携带真实 started_at 时继续保留已知时钟与完整性。原事件、Run与业务执行均未改写。

有效红灯：success-only有/无实例2例失败，其余真实开始/正常生命周期4例通过；扩为4终态参数化后failed/skipped/stopped额外3例失败、success通过。最终同一组6份定向后端回归：312 passed、62 deselected（默认profile）、36 subtests passed；diff check通过。
