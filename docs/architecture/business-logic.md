# 业务数据口径与源码入口

## 批量任务与报告

`create_batch` 按名单 ID 和修订号受理批次。固定名单由 `freeze_selection` 保存。报告 `get_task_report` 的“当前结果”逐账号选最近请求轮次，“历史轮次”取指定轮次成员名单。报告读取整个范围，与明细表当前页独立。[批次受理](../../core/bulk_operations/service.py) · [名单冻结](../../core/storage/operations/bulk_selections.py) · [报告读取](../../core/storage/operations/bulk_report.py)

历史账号查询中，已停用的筛选字段只有空数组可按未选处理。原条件有值时，恢复草稿或复制条件后需调整或清空筛选再提交，防止无意扩大账号范围。按原固定名单再次执行仍使用原名单。[查询规范化](../../core/accounts/query.py) · [批量草稿](../../frontend/src/features/bulk/useBulkCreate.ts)

列表成功率的分母是成功、部分成功和失败的账号数之和，分母为零显示“—”。报告按各账号执行链的首次开始至最后结束计算耗时，并行步骤只计一次。只有范围已结束、全部目标进入终态且统计投影已追平，报告才标为完成。[列表统计 `resultSummary`](../../frontend/src/features/bulk/bulkListPresentation.ts) · [报告聚合 `aggregate_report`](../../core/storage/operations/bulk_report.py)

## 账号与贩卖区

`add_accounts` 读取来源账号，用 `source_id + account_id` 创建或找到销售条目。加入时保留来源账号和归档状态。活跃账号范围的查询会排除本机已有、且尚未释放的销售条目。[加入与状态操作](../../core/sales/service.py) · [账号查询范围 `resolve_query_scope`](../../core/storage/accounts/query_scope.py) · [查询条件 `compile_account_predicates`](../../core/storage/accounts/query.py)

移出使用销售条目 ID。`release_items` 核对活动销售任务、来源账号，有店铺绑定时还查原商品库存和成交记录。核验通过才将条目标为 `released`。原账号之后是否出现在活跃列表，仍取决于归档及其他范围条件。再次显式加入时，只有无销售历史的纯待售条目能由 `add_item` 直接恢复。[移出核验](../../core/sales/service.py) · [条目状态与事件](../../core/sales/store.py)

### ChatGPT Token 保存与当前状态

ChatGPT AT 的当前状态绑定 `token_revision`。Token 实际替换、清空或既有身份归属改变时，PostgreSQL 同步 hook 推进版本，使旧验证和旧 JWT 到期缓存失效；同 Token 重存保留原证据。原来没有凭据版本绑定的查活记录仍是历史操作结果，不迁改成当前 Token 有效证据。[数据库约束](../../core/storage/accounts/credential_schema.py) · [字段契约](../../core/storage/credential_fields.py)

凭据只能通过[专用仓储](../../core/storage/accounts/credentials.py)保存。`save_session` 在调用方事务内保存 Token、匹配的 Session 和新版本到期信息；保存成功本身不表示远端可用。已有兼容入口 `update_account_session` 转到该仓储，并继续承担原注册检查点推进；需要单纯保存或导入会话的调用方直接使用专用仓储，不借此推进注册状态。

发出在线请求前用 `current_reference` 固定账号、Token 版本和数据库观察序号，响应后用 `record_verification` 提交该引用的明确证据。版本、Token 或观察先后不匹配时拒绝更新当前结论；序号在不同 worker 之间排序，不使用机器时间猜测。引用包含私有凭据，只在执行内存传递，不进入任务回执、日志和 API。网络请求在事务外执行，状态提交复用原 Run、租约和业务事务；任一步失败整体回滚。

查活、刷新 AT、协议重置和套餐查询复用本次已有在线证据。补密码、Roxy 和 2FA 等只取得新会话的分支先保存为待验证，不额外添加登录、重试或业务探测请求。401 认证拒绝可确认为当前 AT 失效，普通 403、代理故障、超时和密码登录失败不足以否定既有 AT；不确定尝试保留最近明确结论。账号停用、密码、2FA、Codex 凭据和邮箱状态分别维护，成功保存 AT 不自动恢复账号。

列表、状态轮询、精确计数和批量范围共用[当前状态投影](../../core/storage/accounts/credential_state.py)：无 Token、本版 JWT 已到期、本版已验证、本版被拒绝、待验证。前端渲染后端 `token_state`，不再从任意历史 `live_check_status` 推断当前 Token 失效。`live_check_*` 继续展示最近查活尝试，套餐和 Codex 历史错误不随 Token 变更而清除。

新增入口通过 `save_session` 保存凭据；有明确在线证据时再捕获、提交引用。禁止直接拼写当前验证或到期字段，也不能在请求结束后读取最新 Token 当成本次已验证对象。[架构门禁](../../tests/architecture/test_account_credential_boundaries.py)检查源码绕写，真实 PostgreSQL 用例验证原始 SQL、patch 和 upsert 的数据库兜底。发布时整套切换 Web 与 Worker，旧 worker 排空后再升级，避免新旧写入语义混用。[发布与回退](../deployment/operations.md)

## Codex 授权与远端同步

凭证的个人空间显示同邮箱、同空间会话中的昵称，Team 显示精确工作区名称。Sub2API 上传以邮箱、工作区和成员身份共同匹配；新建导入禁止覆盖已有记录，并核对回执与回读身份。同邮箱不同空间不视为同一条远端账号。[名称读模型](../../core/storage/codex/workspace_metadata.py) · [身份与上传](../../core/integrations/sub2api/client.py)

Token 更新后，单条同步与巡检集合入队仅在目标权限已核实、稳定凭据 ID 和邮箱一致、当前工作区与成员身份完整时，接续缺少 `credential_scope` 的旧补传行并补齐绑定。已有身份冲突、其他凭据行以及删除或取消的目标仍沿用原保护，不凭同名文件继承关联。[接续规则](../../core/storage/sub2api_repair_ownership.py) · [隔离库回归](../../tests/storage/test_sub2api_legacy_binding_continuation.py)

已有 Sub2API 账号的凭据更新保留远端当前分组，不把上传配置重写到原账号。只有远端明确无分组或新建导入时，才使用 `SUB2API_UPLOAD_GROUP_IDS`；配置留空不指定分组。缺失或格式不明的分组信息不足以证明无分组，此时保留远端现状。巡检范围仍由独立的 `SUB2API_MONITOR_GROUP_IDS` 控制。[更新载荷](../../core/integrations/sub2api/upload_payloads.py) · [分组回归](../../tests/integrations/test_sub2api_group_preservation.py)

手动选择凭证与巡检确认原凭据后的重授权均固定凭据 ID、工作区、成员与类型；执行前在账号租约内复核，最终 Token 还须匹配目标身份。历史未保存精确来源的账号级任务保留原输入兼容；已有来源无法核验时停止，不静默回退到另一个空间。[手动受理](../../core/codex/bulk_submission.py) · [巡检目标](../../core/integrations/sub2api/monitor_reauthorization.py) · [执行核验](../../core/codex/reauthorization_target.py)

同邮箱的旧无身份绑定记录指向同一远端目标时，巡检只在远端完整邮箱、工作区和成员身份唯一匹配本地凭据后消解遗留歧义，并保存完整来源供 Token 换代后接续。已有非空身份绑定或完整来源与当前身份冲突时仍停止。无法继续的账号在巡检诊断中保留有界的账号及远端目标编号样本，不把扫描完成当作逐账号修复成功。[凭据选择](../../core/integrations/sub2api/monitor_ownership.py) · [诊断样本](../../core/operations/diagnostics/adapters/scan_subjects.py)

## Team 成员与邀请

Team HTTP 成功响应含 `ok: true`、`request_id` 和 `data`，错误响应含 `ok: false`、`request_id` 和 `error`（`code/message/field/retryable/details`）。本地实体 ID 使用正整数十进制字符串传递。写入按幂等键、路径和请求内容复用回执。同一键不能改作其他请求。读取以及候选解析、加入预检这两个只读 POST 均无需幂等键。[HTTP 边界](../../webui/routes/teams.py) · [ID 与幂等键校验](../../core/teams/validation.py) · [前端请求适配](../../frontend/src/api/teams.ts)

`preview_join` 计算候选和容量，`submit_join` 保存目标账号、邮箱快照及加入请求，返回受理回执。工作区的邀请和成员分别由 `list_invitations`、`list_members` 读取。[预检与受理](../../core/teams/service.py) · [邀请与成员查询](../../core/storage/teams/reads.py)

账号的 Team 归属取已核验的成员记录。`apply_sync_snapshot` 写入同步结果，`get_account_memberships` 读取 `joined` 关系。优先按账号 ID 关联，未绑定 ID 的成员只能通过唯一匹配的邮箱关联。邀请已发送本身不足以确认成员身份。[同步写入](../../core/storage/teams/joins.py) · [账号归属读取](../../core/storage/teams/reads.py)

Team 认证先复用已有凭据与会话，再核验可访问的工作区。复用期间读取会话或工作区权限的 GET 请求超时且未收到响应时，先完成当前线路的其他可用材料尝试，再沿用同一账号、设备身份和目标工作区换线恢复一次；两条线路均失败时保留各次认证证据。重新登录流程保持既有恢复行为，取消与租约失效按原控制信号退出。邀请、接受邀请等业务写入不经过该恢复分支。[认证入口](../../core/teams/auth.py)

父任务按本次执行绑定的子 Run 汇总诊断，单一且一致的失败位置逐层保留；多个子项位置不同或证据不足时，查看各子任务明细。任务中心将 `cookie_token_probe` 展示为“核验会话工作区权限”，API 中仍保留原阶段标识。[父子诊断](../../core/teams/diagnostics.py) · [阶段词汇](../../core/operations/stage_catalog.py)

成员列表提供“移出成员”和“退出工作区”。“移出成员”通过 `POST /api/teams/{team_id}/members/remove` 受理固定成员名单，由管理母号认证并执行；目标成员已停用或未关联本地账号时仍可处理，不使用目标成员的登录凭据。“退出工作区”沿用成员本人认证的自退流程。两者保留各自的任务、回执与重跑入口。[成员接口](../../webui/routes/team_routes/members.py) · [移出任务](../../core/teams/member_removals.py) · [自行退出](../../core/teams/member_leave.py)

移出任务先核验母号权限、精确工作区和完整成员名单，禁止移出当前管理母号或最后一位 Owner。发送移除请求后通过完整名单确认目标缺席，再保存独立移出回执并核对本地成员关系与占用释放，全部确认后才报告成功。重跑先核对远端事实；已有确认回执时仅补本地保存，不重发移除请求。远端结果不明时保留待核验状态。[远端核验](../../core/teams/member_remove_remote.py) · [逐项执行](../../core/teams/member_remove.py)

任务中心按一次 Team 操作展示主任务，内部执行子任务在主任务详情中查看，可进入指定子运行并返回原主运行。公开列表的分页、总数和分面共用主任务可见范围；按成员邮箱或账号查找时仍可找到所属主操作。子任务详情、逐项回执和重跑入口保留。父任务缺失或已被用户删除时，子任务仍在列表中可见，避免历史记录失联。按任务 ID 筛选只匹配列表中的主任务，已知子任务 ID 可直接打开详情。内部任务恢复查询沿用完整父子任务范围。

Team 的 `waiting_reason` 来自所选 Run 的实际延期记录，仅在 `queued` 或 `waiting` 状态提供。等待子任务、等待账号、执行暂停各自展示对应原因；固定成员名单的最后一项或身份子运行已经结束时，显示正在汇总结果。等待展示不修改持久状态、调度或动作资格。没有账号范围的主任务遇到通用准入阻塞时显示等待执行条件，终态不沿用历史等待提示。

### Team 后台投递与状态核对

[出站队列](../../core/storage/teams/outbox_queue.py)在同一事务保存待投递记录并发送无内容的 PostgreSQL 通知。重复受理沿用原有去重键。Team 任务写入终态时也通知状态核对。通知按数据库和 schema 隔离，提交后生效，事务回滚时取消。通知只负责唤醒，任务依据仍为数据库中的记录。

[维护线程](../../core/teams/maintenance.py)归 Worker 生命周期管理，使用一条专用连接。启动先恢复，订阅成功后重新核对，正常空闲每 30 秒补查，遇到临近重试时间或过期租约提前处理。连接中断时每 2 秒补查，约每 5 秒重连。核对已完成的业务状态并恢复中断任务，随后按原租约领取事件和提交任务。业务任务继续使用统一执行许可。没有工作时只更新进程内计数。Web 不运行维护线程。排空时停止领取并等待维护退出。

旧版 `team_outbox_drain` 每两秒重新排队。升级后已排队的旧任务完成最后一轮并结束，未成功投递的事件保留在原队列。回退到旧版后，启动恢复会重新启用原常驻任务。升级和回退均保留历史日志及原有去重键。

[轮询任务日志](../../core/storage/operations/settlement_run_log.py)仅对服务端首次生成的内置延期和结束事件保存原始查重位置。回执绑定文件身份、完整行偏移和首尾采样摘要，重试仍从原位置验证完整事件编号。日志按只追加约定写入，旧记录或位置校验失败时完整检查。未确认的半行保留待重试，由运维检查文件。历史日志保留在原 Run，新增的业务日志按各自的 Run 分开。

## 邮箱库存与服务归属

库存列表由 `list_email_pool` 按来源、状态、搜索等条件分页。注册库存的 `summary` 与 `claim` 共用领取资格条件，除行状态外还核对占用和来源条件。因此列表中标为可用的行数可能高于当时实际可领取的数量。[列表查询](../../core/storage/admin_repository.py) · [库存统计与领取](../../core/email/inventory.py)

服务归属按完整邮箱地址记录。`enqueue_import_many` 保存本地永久导入事实并追加 `openai` 标签，`validate_fact` 单独核对 Butler 的永久事实回执。这个标签表示曾导入该服务。当前租约、是否已注册和能否再次领取各有独立记录。退回时按原交接关系处理。[服务事实与退回](../../core/email/email_butler/service_facts.py)

## 任务观测与错误分类

Task 标识逻辑任务，Run 标识一次执行。查询某次执行的进度、事件与日志时，同时使用 `task_id`、`run_id`。`list_run_events` 用事件 ID 续读，`read_run_logs` 用文件游标续读。诊断观测由 `record_native_observation` 或 `record_legacy_observation` 绑定到对应 Run 的事件。[执行查询](../../core/operations/query_service.py) · [观测写入](../../core/storage/operations/observations.py)

任务进度经 `build_progress_snapshot` 汇总当前 Run 的事件、阶段实例与回执。历史事件先按来源适配，再按 Run 和线路归属投影，旧线路的步骤与失败进入各自的线路记录。注册批次列表通过 `registration_progress_summary` 生成短摘要。 阶段词汇、任务模板和展示条件独立维护，阶段解析沿用原入口与历史原始阶段映射。[阶段入口](../../core/operations/stages.py) · [词汇](../../core/operations/stage_catalog.py) · [模板](../../core/operations/stage_templates.py) · [展示条件](../../core/operations/stage_presentation.py)[进度快照](../../core/operations/progress.py) · [线路归属](../../core/operations/progress_routes.py) · [注册短摘要](../../core/operations/registration_progress_summary.py)

根因、证据和展示短语分别有对应入口。`normalize_diagnostic` 结合当前执行身份与证据选择主因，`project_diagnostic` 根据原因目录生成原因和类别标签。旧错误结构的短摘要由 `short_error_label` 按结构化字段映射。[前端目录生成器](../../tools/maintenance/generate_task_error_labels.py)复用诊断原因和别名的短语，单独保留同码异文案和未覆盖的规则。[前端查找](../../frontend/src/shared/errorLabels.ts)优先使用对应字段的差异项。排查时以同一 Run 的原始事件和诊断证据为准。[诊断归一](../../core/operations/diagnostics/normalize.py) · [诊断展示](../../core/operations/diagnostics/presentation.py) · [错误短语](../../core/operations/error_labels.py)
