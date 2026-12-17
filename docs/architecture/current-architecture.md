# 当前项目架构

本文记录源码中的运行入口、数据流和已确认的实现差异。开发约束见[项目规范](../../AGENTS.md)。

## 1. 运行入口

| 入口 | 当前实现 |
| --- | --- |
| Web | `web.py` 实例化 Flask、启动 runtime，可在显式 web 角色使用 Waitress。按领域注册的路由提供同域 API 与页面。[Web 入口](../../web.py) · [应用装配](../../webui/app.py) |
| Worker | `worker.py` 以独立角色启动 runtime。装配清单列出任务恢复、注册及账号操作调度器、批量 worker 等执行组件。[Worker 入口](../../worker.py) · [运行组件清单](../../core/runtime/manifest.py) |
| CLI | `main.run_registration` 是现有调用门面，转发给注册领域的 dispatcher。各驱动的选择和执行由领域入口负责。[CLI](../../main.py) · [注册分发](../../core/registration/dispatcher.py) |
| WebUI | Flask 模板提供统一认证与 SPA 根壳层，Vite 配置构建单一 SPA（`index.html` + `src/app/main.ts`）到 `webui/static/console/`，11 个业务领域面板按需懒加载。登录态由 `/api/auth/session` 与 `/api/auth/login` 协同管理。[主模板](../../webui/templates/index.html) · [构建入口](../../frontend/vite.config.ts) · [SPA 入口](../../frontend/src/app/main.ts) · [主壳层](../../frontend/src/app/ConsoleShell.vue) |

应用由 `App.vue` 统筹登录态与控制台切换，`ConsoleShell.vue` 通过组合式导航、能力仓库与领域协调器按需挂载面板并预取闲置模块，统一样式与设计令牌通过 `styles/index.css` 并入构建产物。账号表在[读取列宽](../../frontend/src/features/accounts/useAccountColumnWidths.ts)时兼容早期缺少注册驱动的 15 列布局及旧版 16 列布局，按新版 15 列顺序保留其余列宽。`webui/assets.py` 解析 Vite 清单提供哈希资源引用，并汇总静态与模板摘要计算 `asset_version`；模板静态 include 及其静态资源共同参与页面内容版本，动态 include 不在当前扫描范围。[认证逻辑](../../webui/auth.py) · [登录视图](../../frontend/src/app/LoginView.vue) · [组合式导航](../../frontend/src/app/navigation.ts) · [导航历史](../../frontend/src/app/navigationHistory.ts) · [应用协调](../../frontend/src/app/appCoordinator.ts) · [能力仓库](../../frontend/src/app/capabilitiesStore.ts) · [全局样式](../../frontend/src/styles/index.css) · [内容版本](../../webui/assets.py)

## 2. 后端与存储

PostgreSQL 保存账号、资源和任务运行记录。Web 和 Worker 共享同一运行时装配入口，进程角色决定启动哪些组件。[运行时装配](../../core/runtime/assembly.py) · [存储架构](storage-architecture.md)

共享并发入口按任务类型解析额度，等待观察与原子认领分别处理。派发每轮读取全局与类型占用提示，满额候选集合观察等待原因，最终容量及公平仍由认领事务裁决。通过容量和公平判断后，再执行认领前后的结算范围复核，避免满额时反复查询其他账号。认领、许可、结算凭据及公平游标在同次事务提交。Worker 使用同一组许可状态续期、释放和排空。[并发入口](../../core/operations/concurrency.py) · [派发容量提示](../../core/operations/operation_dispatch_budget.py) · [额度策略](../../core/operations/concurrency_policy.py) · [原子认领](../../core/operations/concurrency_admission.py) · [许可生命周期](../../core/operations/permit_lifecycle.py)

连续、同批同类型同资源族且没有自定义容量处理器的普通全新受管 Run，可在内部最多六十四项的准入事务内共享策略、占用和公平读取，实际数量仍受执行器空位及原业务容量约束，立即消费已有候选而不等待凑组；特殊首项最多八项，普通前缀遇到特殊候选即停止扩组。按层级集合取锁并重新核对归属。普通新候选在原容量和公平规则下逐项模拟，再以同一保存点内的集合写入完成认领、事件、目标、投影待办、许可、作用域和请求删除；所有返回事实完整后才采用结果。账号忙或已存在精确投影事件时，先回滚集合写，再沿用逐项保存点；必需写入缺失或身份不符使整个准入事务失败。组前和组末分别取得全新数据库证明。结果在整笔事务提交、全部执行责任登记后才交给执行器。特殊状态及其他兼容路径按原序以最多八项的小组沿用原入口；宽组锁后不适用时，先确认整个准备事务回滚再重试小组，提交未知或已有票据的结果绝不拆组重领。[有界准入](../../core/operations/concurrency_admission_batch.py) · [集合写入](../../core/storage/operations/managed_admission_writes.py) · [存储事务](../../core/storage/operations/managed_admission.py)

集合准入的提交结果不明或提交后登记失败时，进程保留整组原票据并关闭本模块的新准入。恢复读取先有界取得原域的准入事务锁，确认原事务已结束，再精确判断提交或回滚；已提交的执行只进入原未启动补偿，不运行原业务。未确认责任计入运行时排空，停止认领后先处理这类责任，再排空结算和关闭连接；恢复只解除本模块拥有的门禁。[恢复责任](../../core/operations/managed_admission_recovery.py) · [原域结果核验](../../core/storage/operations/managed_admission_recovery.py) · [停机顺序](../../tests/runtime/test_managed_admission_drain.py)

公共准入事务锁仅用于新增许可和原子认领。许可归还对准确的许可与执行身份取行锁，再核对续期、原回执及未结资源，不等待无关账号的准入事务。归还只减少占用，未提交的释放仍计入并发额度。等待观察不取公共准入锁，其删除与提示更新按执行键统一升序写入，集合内部固定 C 排序，不能覆盖真实准入请求的身份与等待事实。[许可归还](../../core/storage/operations/permit_release.py) · [归还并发回归](../../tests/operations/test_permit_release_row_lock.py) · [等待观察并发](../../tests/operations/test_waiting_observation_lock.py)

结算扫描区分清理诊断与执行阻塞：已知持久清理项明确 `blocks_permit=False` 时，失败仍保留诊断及恢复重试，但不阻断正常任务准入或健康就绪。缺少明细、扫描范围未证实、真实存储失败和占用许可的清理仍按原规则阻塞；账号 tail、执行所有权、排空及资源释放证明继续独立核验。[结算准入](../../core/operations/settlement_admission.py) · [结算状态](../../core/operations/settlement_status.py)

账号提交终态时，若本进程持有的线路与原执行、资源、子租约和释放任务一一对应，结算期间仅限制该账号。同一资源族的其他账号可继续认领，认领事务在领取前后复核原许可和资源。已创建的批次可以继续补充持久队列，每条任务开工前仍须通过账号和额度检查。资源新增或重新占用会撤销证明。外部线路或缺少归属证据时，仍须等原回调退出、句柄归还且数据库确认释放完成。存储异常、清理失败、未知阻塞义务及排空仍阻止新认领。[线路归属](../../core/operations/settlement_route_scope.py) · [跨账号派发回归](../../tests/operations/test_settlement_account_isolation.py)

普通全新同批受管任务在内部最多六十四项的边界内共享一次准入事务，业务并发额度不变。在任何认领写入前，先证明待收尾账号的隔离范围；逐项认领前后保留内存中的健康、账号冲突及资源代次围栏；全部写入后，对固定的成功集合重新取得数据库证明，才允许提交。组末证明失败会回滚整组许可、认领、事件和公平账本，提交成功后才登记责任、启动业务。单项入口沿用逐项前后取证。同一结算域的尾项在一个快照中集合核验，新增项或资源代次变化仍须增量重查，组末绝不复用组前通过位。整个增量过程共用原截止时间。[集合认领复核](../../core/operations/settlement_claim.py) · [增量回归](../../tests/operations/test_settlement_incremental_claim.py) · [组末重新证明](../../tests/operations/test_settlement_group_claim.py)

原账号的许可一直保留到所有阻塞项结清。新终态回执的内置依赖通知不阻塞许可归还，仍由持久清理队列重试并核对原 Run 代次；历史作业和显式阻塞义务保持原值。代理结算只合并与原执行、资源及子租约完全一致的重复释放任务。单次推进预算覆盖显式义务及可能追加的日志、终态依赖通知，最多连续处理八项，共用同一截止时间。清理队列为空或遇到等待、异常、排空预算缩短时让出。[结算推进](../../core/operations/settlement_cleanup.py) · [代理范围回归](../../tests/operations/test_settlement_route_scope.py)

回调退出后，不同账号的清理与补偿最多由八个受管理的工作槽并行推进。移交与归还请求立即尝试调度，工作槽完成后接续明确待办，不依赖协调线程完成域扫描后补队。同一执行只有一份排队或运行中的 Future，需求位避免无进展重复调度；原责任及归还阶段继续互斥。未提交回执的重试和域扫描仍由协调线程处理。排队项、在途调用及真实线程都纳入排空，停止共用原截止时间，超时保留责任与工作池，不能提前关闭数据库或启动新代。[结算工作槽](../../core/operations/settlement_workers.py) · [事件补槽回归](../../tests/operations/test_settlement_immediate_workers.py) · [并行及生命周期回归](../../tests/operations/test_settlement_parallel_workers.py)

原终态回执已经持久移交，且首次待处理的阻塞义务仅有已物理释放的资源确认和依赖通知时，可在原许可、Task、清理记录及资源的准确身份围栏内集合认领、更新与完成。同一事务提交后才唤醒依赖调度，日志继续由原扫描器在锁外处理。未知义务、重试、错误、未确认资源或竞争失败回到逐项清理，许可归还前仍再次核验全部阻塞义务和资源。[同回执清理](../../core/storage/operations/settlement_receipt_cleanup.py) · [竞争与回滚回归](../../tests/operations/test_settlement_receipt_cleanup.py)

同回执的一组清理义务按输入顺序集合插入，每块最多一千条，使用原事务且不限制总义务数。显式义务仍先于内置义务，同键冲突保留首条，Team 日志检查点仍逐项捕获；任一块失败由原事务回滚。[清理义务插入回归](../../tests/operations/test_settlement_cleanup_insert.py)

首次正常终态回执的空阻塞提示只用于跳过空清理。此时持久 handoff 与阻塞状态读取复用同一连接和事务，发现新阻塞时移除提示并恢复原清理。许可释放仍在精确 Permit 锁内重新核对真实阻塞作业和资源，不能以先前快照授权释放。[同事务移交快照](../../tests/operations/test_settlement_handoff_snapshot.py)

普通受管套餐查询首次成功结算时，可复用原事务已锁定的 Run、Task 和唯一 final lease，集合写入 Run、Task、终态事件、资源状态和精确租约删除。缺少必需返回事实时整事务回滚。回执仍使用原 Python 摘要与同步持久化；诊断、父链、远端写入、注册关联和历史多租约等路径沿用原编排。[终态集合写入](../../core/storage/operations/settlement_terminal_write.py) · [终态及历史回归](../../tests/operations/test_managed_terminal_write.py)

标准原生提交器可将同域、同批、不同账号的最多八项正常成功终态放入一次集合事务。最多收集两毫秒，同一批次最多八组由各组原调用线程并行提交，不建立新的提交线程池；单项标量事务也占用自己的组槽位。选择器不跨数据库 I/O 持有，同批在途集合不能共享 Run、Task、Account 或 Target，各组分别保留发布、异常及排空责任；每个调用者仍等待自己的持久回执。存储分层锁定完整集合，锁后先重读回执，再核对新鲜租约与资源，集合更新终态、账号链、投影事件及回执和清理义务。业务阶段错误证据按原线路规则一次集合读取。准备阶段不适用或锁忙时回滚全部部分锁，明确未写的成员由原调用者以原意图和期限重新取得标量槽位；写后缺少必需事实则整事务失败，提交结果不明时保留原意图和许可，不转为标量重试。[有限集合入口](../../core/storage/operations/managed_terminal_batch.py) · [提交责任](../../core/operations/terminal_submit_batch.py)

正常终态的回调和全部本地演员真正停止后，可在精确 Permit 锁内用一笔事务持久移交、读取最新阻塞事实并归还许可。新快路不把本地空提示作为授权；完整票据、原回执、实际 handoff 与 Permit 返回事实必须匹配。提交结果不明时保留本地冻结，禁止新增清理义务或重新占用资源，直到原票据取得确切 ACK 或确认许可仍活跃；真实心跳线程和原责任仍纳入排空。[原事务归还](../../core/storage/operations/settlement_permit_handoff.py) · [冻结与精确重试](../../core/operations/permit_handoff.py)

正常回执的归还核验在同一数据库快照内读取精确许可、回执、未完成阻塞作业及未确认资源，减少逐项往返。票据版本与身份继续由存储核对，历史字符串元数据和无回执处置沿用原解码、摘要及资源确认路径。[许可归还读模型](../../core/storage/operations/settlement_reconciliation.py) · [单快照及历史回归](../../tests/operations/test_settlement_release_read_model.py)

独立清理扫描每个域最多连续推进八项正常作业，达到一百毫秒软预算后让出，整轮共用原截止时间。无作业、等待、错误、诊断、停止或排空预算缩短时立即退出，不以较晚的成功覆盖先前诊断，保留原完整域恢复核查。[扫描器](../../core/operations/settlement_scan.py) · [预算与诊断回归](../../tests/operations/test_settlement_scan_budget.py)

持续并发回归使用真实 PostgreSQL、批次后台供给、Run 派发和结算协调器，250 个合成账号各自执行固定时长业务，不调用外部服务。许可均设为 50，核对实际回调并发、队列供给、多人结算期间开工、补位延迟及最终资源归还。该用例验证调度承载，真实套餐和 AT 刷新网络表现另行观察。[持续并发验收](../../tests/operations/test_settlement_sustained_fifty.py)

任务网关保留提交与执行入口。任务受理保存配置快照，执行处理器使用同一个 Run 上下文写进度和结算。普通 Run 和依赖任务分别由各自的持久调度器领取，业务提交成功后唤醒相应调度器。结算放开准入或归还许可后，只要仍可认领任务就通知 Run 调度器。准入被拒时只撤销本地预留并检查下一候选，整轮无提交则等待通知或下次轮询。[任务网关](../../core/operations/task_gateway.py) · [任务受理](../../core/operations/operation_submission.py) · [运行上下文](../../core/operations/operation_context.py) · [Run 调度](../../core/operations/operation_run_dispatcher.py) · [依赖调度](../../core/operations/operation_dependency_dispatcher.py)

注册服务向 WebUI、CLI 和 Worker 提供原有入口。派发器负责选取作业并移交执行器，单作业围绕同一执行状态处理身份、线路、驱动结果和清理。重跑资格及受理共用原任务与 Attempt 事实。[注册服务](../../core/registration/service.py) · [派发器](../../core/registration/job_scheduler.py) · [单作业](../../core/registration/job_worker.py) · [重跑资格](../../core/registration/retry_policy.py) · [重跑受理](../../core/registration/retry_submission.py)

Codex 授权和 Token 刷新各自提供任务受理、执行和结算入口。授权按远端调用、写回和回执、后续同步组织执行。Token 刷新在原执行中核对请求边界与租约，将凭据读回、确认回执和结算标记交给各自模块。[Codex 授权](../../core/codex/operation_service.py) · [授权执行](../../core/codex/operation_execution.py) · [Token 刷新](../../core/codex/token_refresh_service.py) · [刷新执行](../../core/codex/token_refresh_attempt.py)

[认证配置](../../core/accounts/liveness/execution_auth_context.py)区分直接调用与冻结任务。直接调用未传快照时读取当前配置（默认 `device_profile`）。旧协议任务缺少 `auth_profile_mode` 时仍沿用 `current`，显式保存的 `device_profile`、`current` 和 `account_stable` 保持原值，非法值拒绝执行且不写入日志。套餐单项和批量重跑[补齐旧配置](../../core/accounts/plans/handlers.py)时遵守同一规则。手动重跑刷新 AT 仍以当前配置创建新 Run，原 Run 的快照不变。

Python 刷新 AT 统一使用 `protocol`，先复用通过账号身份校验的加密会话，未命中时按服务端的密码、邮箱 OTP 或 MFA 挑战重新认证；`browser_roxy` 和 `rust` 保持各自独立的驱动实现。新配置不再提供 `OPENAI_PROTOCOL_VERSION`、`ACCOUNT_TOKEN_REFRESH_DRIVER`、`ACCOUNT_AUTH_V2_ENABLED`，新提交及重跑生成的刷新 Run 只固定驱动，不保存协议版本选择器。历史终态 Run 的驱动、版本、快照和诊断原样保留；套餐等任务重跑仅在新 Run 中迁移退役的刷新选择器，保留其他历史认证策略。发布前须排空仍可能执行或派生旧协议刷新的非终态任务；恢复时遇到退役协议快照，在认证网络请求前给出明确诊断，不改写旧快照或静默切换流程。[统一协议刷新](../../core/accounts/liveness/protocol/refresh.py) · [刷新重跑](../../core/accounts/liveness/durable_tasks.py) · [套餐重跑](../../core/accounts/plans/handlers.py)

协议认证的共用方法按职责复用：[login_steps](../../core/auth/protocol/login_steps.py) 负责页面预热、线路预检与邮箱 OTP，[auth_steps](../../core/auth/protocol/auth_steps.py) 负责密码、MFA、TOTP 与响应分类，统一的 `protocol.refresh` 编排会话缓存、认证和成功保存。账号补全、改密、换绑、Team 与 Codex 等业务操作继续持有自己的步骤流程，并明确是否允许缓存、是否必须验证密码；它们调用同一份共用方法，使公共认证修复覆盖全部调用方。旧 `v1/v2/v3` 模块仅保留薄兼容导出，不再维护三套完整状态机。 普通改密先复用账号设备档案，在新的待认证会话中进入忘记密码步骤，不导入已经完成登录的 Cookie，以免授权直接回调应用后失去待重置的用户名上下文。配置要求的改密前刷新仍执行，刷新失败仍停止，成功材料只用于重选设备。登录要求重置的分支继续在共享预检的会话初始化步骤恢复已有 Cookie，先于页面预热、CSRF 和 signin，随后在同一会话确认 reset-required；不在新授权事务建立后覆盖 Cookie。初始化校验失败关闭本次会话并返回失败，不进入网络换线重试；清理中的取消、租约和结算控制信号沿既有优先级传播。

Rust 普通刷新选中完整主档或 Rust 副档后，把与该槽位一致的完整原生指纹交给刷新内核，DID、硬件、UA、Client Hints 和语言来自同一身份。原始候选按当前账号、邮箱和 DID 读取，再与所选档案核对；不采用已经漂移的缓存补成原档案。旧投影仅在字段可完整恢复且自洽时转换，缺证或读取失败明确结束，不以重抽硬件代替复用。首次缺少 Rust 档案仍可生成并在成功后保存独立副档。已有完整 Rust 身份在无登录缓存时仍补种双域 DID Cookie；禁止复用会话时只提供身份 Cookie，不提供登录 Cookie。原生可能先执行一次匿名会话 GET，成功返回后还须核对结果与受信 Cookie 的 DID，漂移不得保存或进入成功回调。普通刷新不启用严格回放的 VM 与构建绑定；严格回放仍使用原注册证据及原校验。[普通刷新](../../core/kernels/rust/sentinel_rs/refresh.py) · [指纹解析](../../core/kernels/rust/sentinel_rs/refresh_profile.py)

查活与刷新 AT 共用服务入口。刷新驱动与部署能力由配置模块解释，代理申请和刷新预算的配置与分类由代理策略模块解释。受理材料、配置字段和响应转换由受理模块维护，单号任务通过持久受理模块提交。Web 装配重跑和取消动作，Worker 安装执行处理器。同步调用由内联入口继承父 Run 的执行上下文。服务保留原调用入口、进程锁和队列许可，执行协调器调用预检、认证上下文和终态报告。每次执行由同一个线路对象管理代理领取、租约与展示快照。普通探测、主刷新调用和 Roxy 兜底通过各自入口执行，刷新驱动共用本次执行的请求回执与网络恢复。写回、取消与失败、资源收尾分别维护。阶段报告生成旧 Reporter 与原生 Run 的事件投影。[服务入口](../../core/accounts/liveness/service.py) · [受理材料](../../core/accounts/liveness/submission.py) · [单号受理](../../core/accounts/liveness/native_submission.py) · [处理器](../../core/accounts/liveness/durable_tasks.py) · [内联入口](../../core/accounts/liveness/inline.py) · [执行协调](../../core/accounts/liveness/execution.py) · [执行预检](../../core/accounts/liveness/execution_preflight.py) · [认证上下文](../../core/accounts/liveness/execution_auth_context.py) · [终态报告](../../core/accounts/liveness/execution_reporting.py) · [线路](../../core/accounts/liveness/execution_routes.py) · [普通探测](../../core/accounts/liveness/ordinary_probe.py) · [主刷新](../../core/accounts/liveness/refresh_execution.py) · [Roxy 兜底](../../core/accounts/liveness/refresh_fallback.py) · [刷新回执](../../core/accounts/liveness/refresh_receipts.py) · [网络恢复](../../core/accounts/liveness/network_recovery.py) · [写回](../../core/accounts/liveness/writeback.py) · [资源收尾](../../core/accounts/liveness/execution_cleanup.py) · [取消与失败](../../core/accounts/liveness/execution_failures.py) · [结果分类](../../core/accounts/liveness/refresh_outcomes.py) · [认证诊断投影](../../core/accounts/liveness/result_projection.py) · [阶段报告](../../core/accounts/liveness/reporting.py) · [刷新配置](../../core/accounts/liveness/settings.py) · [代理策略](../../core/accounts/liveness/proxy_policy.py)

账号补全由 Worker 和兼容调用入口协调冻结计划。单次执行共享账号结果、诊断和父租约，独立子任务受理与旧内联配置使用各自路径。子任务续接由原生结算义务或兼容依赖通知恢复，父任务按原始要求读回账号事实后生成终态。[补全入口](../../core/accounts/completion_execution.py) · [执行状态](../../core/accounts/completion_execution_state.py) · [子任务受理](../../core/accounts/completion_child_submission.py) · [兼容内联配置](../../core/accounts/completion_inline_setup.py) · [依赖交接](../../core/accounts/completion_handoff.py)

密码重置入口保留原调用签名。执行协调器围绕同一候选检查点管理会话、派发与回执事实，恢复选择、Python 与原生请求、异常投影和会话收尾分别维护。[重置入口](../../core/accounts/password_setup/reset.py) · [执行协调](../../core/accounts/password_setup/reset_execution.py) · [单次状态](../../core/accounts/password_setup/reset_execution_state.py) · [会话准备](../../core/accounts/password_setup/reset_session.py) · [Python 派发](../../core/accounts/password_setup/reset_python_execution.py) · [原生派发](../../core/accounts/password_setup/reset_native_execution.py) · [异常投影](../../core/accounts/password_setup/reset_execution_failures.py)

密码重置辅助入口装配认证页适配、候选密码、响应解释和邮箱预检。响应和邮箱模块抛出同一错误类型。异常采集模块保留异常身份识别及私有现场写入，公开诊断只投影允许的字段和冷却事实。[辅助入口](../../core/accounts/password_setup/reset_support.py) · [响应](../../core/accounts/password_setup/reset_response.py) · [邮箱预检](../../core/accounts/password_setup/reset_mailbox.py) · [错误类型](../../core/accounts/password_setup/reset_errors.py) · [异常采集](../../core/accounts/password_setup/transport_diagnostics.py) · [公开诊断](../../core/accounts/password_setup/public_transport_diagnostics.py)

改密收尾入口核验新密码的认证会话，写回凭据并逐项读回，业务身份核验通过后按检查点版本完成收尾。请求前固定凭据引用，同一事务核对版本并提交当前 Token 的成功证据、更新查活摘要、清理待收尾标记；已完成检查点的重跑沿只读核验入口。[凭据状态口径](business-logic.md#chatgpt-token-保存与当前状态) · [收尾入口](../../core/accounts/password_setup/reset_completion.py) · [会话证据](../../core/accounts/password_setup/reset_session_evidence.py) · [读回和业务核验](../../core/accounts/password_setup/reset_completion_verification.py) · [结果投影](../../core/accounts/password_setup/reset_completion_results.py)

套餐查询服务装配常规查询、逐国查询和注册后的同步查询。常规与逐国执行分别协调线路、AT 恢复和写回，单次请求与限速规则由各执行入口复用。单号受理保存任务和配置快照，处理器负责重跑与执行注册。结果摘要、当次响应的优惠和国家展示，以及 Reporter 与逐次响应回执由对应模块处理。优惠入口维护分类和旧 Plus 字段，证据模块提取并脱敏活动与诊断快照。[套餐服务](../../core/accounts/plans/service.py) · [优惠分类](../../core/accounts/plans/promotion.py) · [优惠证据](../../core/accounts/plans/promotion_evidence.py) · [常规执行](../../core/accounts/plans/execution.py) · [逐国执行](../../core/accounts/plans/country_execution.py) · [注册后查询](../../core/accounts/plans/registration_execution.py) · [单次请求](../../core/accounts/plans/query_execution.py) · [限速与配置](../../core/accounts/plans/query_policy.py) · [受理](../../core/accounts/plans/submission.py) · [快照配置](../../core/accounts/plans/settings.py) · [处理器](../../core/accounts/plans/handlers.py) · [结果摘要](../../core/accounts/plans/result_summary.py) · [展示](../../core/accounts/plans/result_presentation.py) · [报告与回执](../../core/accounts/plans/reporting.py)

WebUI 响应投影按用途归入 `webui/presentation/`。账号列表字段与按需复制取值分别维护；任务单行摘要调用诊断展示，批次按根任务归并尝试并复用单行摘要。批次选择保留原始行对象，当前尝试的摘要供尝试历史复用。`route_helpers.py` 保留 HTTP 辅助函数并转出原函数名，`webui.app` 继续提供原任务摘要和批次入口。[兼容入口](../../webui/route_helpers.py) · [账号列表](../../webui/presentation/account_list.py) · [复制取值](../../webui/presentation/account_values.py) · [任务诊断](../../webui/presentation/job_diagnostics.py) · [单任务摘要](../../webui/presentation/job_rows.py) · [批次进度](../../webui/presentation/job_batches.py)

账号路由工厂创建同一个兼容 Blueprint，再按职责注册查询、凭据、补齐、邮箱操作、本地修改、后台检查、外部集成和 CPA 下载。各组在注册时绑定原有日志、队列或预备下载回调，共享请求键装饰器归辅助模块。原账号入口继续导出已有共享模块对象和辅助名称。[装配入口](../../webui/routes/accounts.py) · [查询](../../webui/routes/account_routes/queries.py) · [凭据](../../webui/routes/account_routes/credentials.py) · [账号补齐](../../webui/routes/account_routes/setup.py) · [邮箱操作](../../webui/routes/account_routes/email_operations.py) · [本地修改](../../webui/routes/account_routes/mutations.py) · [后台检查](../../webui/routes/account_routes/checks.py) · [外部集成](../../webui/routes/account_routes/integrations.py) · [CPA 下载](../../webui/routes/account_routes/cpa_export.py) · [请求辅助](../../webui/routes/account_routes/common.py)

Codex 路由按查询、状态修改、凭证下载和后台操作注册到同一个兼容 Blueprint。原辅助名称与共享模块对象继续由装配入口导出，下载和操作组在注册时绑定原日志与补跑回调。[装配入口](../../webui/routes/codex.py) · [查询](../../webui/routes/codex_routes/queries.py) · [状态修改](../../webui/routes/codex_routes/mutations.py) · [下载](../../webui/routes/codex_routes/exports.py) · [后台操作](../../webui/routes/codex_routes/operations.py) · [辅助函数](../../webui/routes/codex_routes/common.py)

邮箱池路由将库存、同步与旧入口兼容查询，导入编排，以及单条和批量修改分组注册。原解析、公开批次与同步状态辅助名称继续可从装配入口导入，Butler 服务调用仍在原分支延迟导入。[装配入口](../../webui/routes/email_pool.py) · [查询](../../webui/routes/email_pool_routes/queries.py) · [导入](../../webui/routes/email_pool_routes/imports.py) · [修改](../../webui/routes/email_pool_routes/mutations.py) · [解析与公开投影](../../webui/routes/email_pool_routes/common.py)

旧注册任务接口按查询、提交、批量控制、debug、diagnostics 和原供应商订单核验分组注册。工厂保留原 Blueprint 和浏览器不可用异常处理器，进度投影与诊断事件契约保留旧辅助名称。各函数仍按原分支调用注册服务、读取证据及返回产物。[装配入口](../../webui/routes/jobs.py) · [查询](../../webui/routes/job_routes/queries.py) · [提交](../../webui/routes/job_routes/submission.py) · [批量控制](../../webui/routes/job_routes/mutations.py) · [debug](../../webui/routes/job_routes/debug.py) · [diagnostics](../../webui/routes/job_routes/diagnostics.py) · [原订单核验](../../webui/routes/job_routes/remail.py) · [共享投影与契约](../../webui/routes/job_routes/common.py)

Team 服务组织工作区管理和动作受理。列表、详情、候选和加入预览使用只读快照，写入路径复用已有事务中的连接读取关联记录。请求键回执在动作事务中保存，提交后唤醒调度器。任务详情按所选父 Run 读取固定的加入子 Run 或成员动作轮次，投影模块统一生成阶段、结果和轮询修订号。[Team 服务](../../core/teams/service.py) · [快照读取](../../core/teams/snapshots.py) · [子任务读取](../../core/storage/operations/team_progress.py) · [子任务投影](../../core/storage/operations/team_progress_projection.py)

任务中心列表以 `/api/operations` 为例。路由解析查询参数，`query_service.list_operations` 调用任务仓储读取当前页，再按请求决定是否包含分面、批次和公开字段。动作入口负责单项分发，批量受理、Team 请求回执和历史任务兼容由各自模块处理。[任务路由](../../webui/routes/operations.py) · [查询服务](../../core/operations/query_service.py) · [操作服务](../../core/operations/action_service.py) · [批量受理](../../core/operations/action_bulk.py) · [Team 回执](../../core/operations/action_bulk_receipts.py) · [历史任务兼容](../../core/operations/action_compatibility.py)

任务中心使用同一个兼容 Blueprint 注册列表、单项与批量动作、诊断修订清单和 Run 读取。Run 读取按任务归属提供进度、事件、日志和调试产物，日志下载沿用原响应头。诊断修订清单按原接口预览、受理和查询。[Run 读取](../../webui/routes/operation_routes/runs.py) · [诊断修订](../../webui/routes/operation_routes/diagnostic_maintenance.py)

Run 日志入口管理文件位置、路径校验和共享写锁。文件追加、字节游标读取与流式导出、内容脱敏分别归对应模块，归档继续通过日志入口读取并核验同一 Run 的文件。[日志入口](../../core/operations/run_log.py) · [写入](../../core/operations/run_log_writes.py) · [读取](../../core/operations/run_log_reads.py) · [脱敏](../../core/operations/run_log_redaction.py)

任务详情由 `useTaskDetail` 持有 Task/Run 会话、可见性、统一取消边界、进度和刷新轮询；事件与日志窗口分别持有游标、在途读取及静默反馈，日志搜索和阶段筛选归日志窗口。展示门面保留原导出，标签、通用展示与业务结果分开；详情 CSS 入口按原级联顺序导入各职责样式。[详情状态](../../frontend/src/features/tasks/detail/useTaskDetail.ts) · [事件窗口](../../frontend/src/features/tasks/detail/useTaskEventStream.ts) · [日志窗口](../../frontend/src/features/tasks/detail/useTaskLogStream.ts) · [展示门面](../../frontend/src/features/tasks/presentation.ts) · [样式入口](../../frontend/src/features/tasks/detail/detail.css)

账号列表和状态轮询共用前端序列化器和[服务端参数解析](../../webui/routes/account_routes/queries.py)。两者按 `page` 和 `page_size` 返回分页对象，默认第 1 页，每页最多 500 条。优惠筛选使用 `promotion`。API 层持有生成的查询类型、序列化接口及分页和分面签名。领域适配器保留视图范围、规范化、URL 回放及原查询类型出口，委托纯 TypeScript 模块 `accountQuery.ts`。账号筛选的字段声明、查询规范化和 SQL 谓词有独立入口。[客户端](../../frontend/src/api/accounts.ts) · [客户端查询契约](../../frontend/src/api/accounts/query.ts) · [纯查询内核](../../frontend/src/features/accounts/accountQuery.ts) · [领域适配器](../../frontend/src/features/accounts/queryAdapter.ts) · [HTTP 路由](../../webui/routes/accounts.py) · [字段声明](../../contracts/account_filters.py) · [查询规范化](../../core/accounts/query.py) · [SQL 谓词](../../core/storage/accounts/query.py)

账号受理结果未确认时，页面会话保留原请求键，用户可手动查询已受理的任务。账号 API 负责读取该回执并归一原 Task 和 Run 标识，查询结果继续由页内会话展示和打开。[回执 API](../../frontend/src/api/accounts.ts) · [页内回执](../../frontend/src/features/accounts/operationReceipts.ts)

[账号页](../../frontend/src/features/accounts/AccountsPageShell.vue)按[工具栏](../../frontend/src/features/accounts/accountToolbar.ts)的动作标识调用领域服务或打开换绑、Team 和 C2A 弹窗。[账号面板](../../frontend/src/app/panels/AccountsPanel.vue)通过[账号协调](../../frontend/src/app/accountsCoordinator.ts)、[跨页详情导航](../../frontend/src/app/accountDetailNavigator.ts)与[批量/Team 桥接](../../frontend/src/app/bulkTeamsBridge.ts)负责跨页加入贩卖区、创建批次、打开任务历史、共享加载及按共享剪贴板模块复制。Vue 持有列表查询、选择和详情消费者，跨页动作沿用冻结的完整选区及旧邮箱快照。

配置 API 持有字段元数据、保存请求/响应及客户端接口类型，领域层持有草稿、密钥编辑、保存结果和 Vue 状态。原领域契约入口继续转导出传输类型。[配置客户端](../../frontend/src/api/config.ts) · [传输契约](../../frontend/src/api/config/contracts.ts) · [草稿契约](../../frontend/src/features/config/contracts.ts)

配置页面保留反馈、保存/撤销与生命周期接线；导航记忆、搜索和字段聚焦归 composable，菜单与字段映射、分类规则及 schema 数组投影分别维护，旧导航入口继续转导出。设置展示使用同一个草稿 owner，按原顺序渲染开关、参数和工具。[页面](../../frontend/src/features/config/ConfigPage.vue) · [导航状态](../../frontend/src/features/config/useConfigNavigation.ts) · [兼容入口](../../frontend/src/features/config/navigation.ts) · [投影与缓存](../../frontend/src/features/config/navigationProjection.ts) · [设置展示](../../frontend/src/features/config/ConfigSettingsSection.vue)

配置字段外壳装配状态、控件和帮助，值转换与复合输入继续读写原草稿 owner，国家名称和默认选项缓存在模块内共享。控件同步转发原输入事件与编辑意图，帮助独立维护结构化说明和原截断阈值；密钥仍使用保留、设置和明确清除三态。[字段装配](../../frontend/src/features/config/ConfigField.vue) · [值转换](../../frontend/src/features/config/configFieldValue.ts) · [选项与缓存](../../frontend/src/features/config/useConfigFieldOptions.ts) · [控件](../../frontend/src/features/config/ConfigFieldControl.vue) · [帮助](../../frontend/src/features/config/useConfigFieldHelp.ts)

配置维护工具保留原动作门面，HTTP 路径和请求构造归 API，连接测试、巡检和并发动作分别编排。单一状态 owner 管理请求代次、提交去重、凭证及保存观察、可见性和原 1500/3000ms 轮询；工具展示只转发操作意图，派生与 Roxy 选择仍使用原草稿 owner，配置保存流程独立。[动作门面](../../frontend/src/features/config/configActions.ts) · [请求层](../../frontend/src/api/config/tools.ts) · [状态 owner](../../frontend/src/features/config/tools/useConfigActionState.ts) · [连接动作](../../frontend/src/features/config/tools/configConnectionActions.ts) · [巡检动作](../../frontend/src/features/config/tools/configInspectionActions.ts) · [并发动作](../../frontend/src/features/config/tools/configConcurrencyActions.ts) · [工具装配](../../frontend/src/features/config/ConfigActionTools.vue) · [展示派生与观察](../../frontend/src/features/config/tools/useConfigToolPresentation.ts)

配置全局样式入口按原级联顺序导入职责分片，导航、分组、字段布局与控件、帮助反馈、选择浮层、工具、保存栏和响应式分别维护。浮层仍挂到 body 并使用全局规则，开关保留对基础输入样式的尺寸覆盖；组件原有 scoped 样式继续归对应组件。[样式入口](../../frontend/src/features/config/config.css) · [字段控件](../../frontend/src/features/config/styles/field-controls.css) · [Portal 浮层](../../frontend/src/features/config/styles/picker-portal.css) · [响应式](../../frontend/src/features/config/styles/responsive.css)

邮箱 API 持有库存、导入、预检、批次和批量变更的传输类型。库存 API 将页码、条数和最近活动日期转换为 HTTP 参数，整理返回的行、总数和分面。库存列表持有已提交筛选、页码、选区和越界补读。领域层保留视图、页面 handle、挂载回调及存储依赖，旧类型入口继续转导出。[邮箱客户端](../../frontend/src/api/email.ts) · [传输契约](../../frontend/src/api/email/contracts.ts) · [库存列表](../../frontend/src/features/email/useEmailInventory.ts) · [领域契约](../../frontend/src/features/email/contracts.ts)

代理 API 持有记录视图、查询、分页响应、统计、池快照和客户端接口类型，领域层保留模块视图、宿主依赖、页面 handle 及详情快照，旧类型入口继续转导出。[代理客户端](../../frontend/src/api/proxy.ts) · [传输契约](../../frontend/src/api/proxy/contracts.ts) · [领域契约](../../frontend/src/features/proxy/contracts.ts)

Team 详情将快照读取与任务受理、精确 Task/Run 跟踪分开，3 秒轮询按原顺序补读详情和成员，直到终态后的读取成功。详情组件保留成员/邀请引用和刷新门面，摘要、提示与独立指标分别渲染；页面壳负责装配，导航与弹窗会话各有状态入口。[详情读取](../../frontend/src/features/teams/useTeamDetailQuery.ts) · [详情任务](../../frontend/src/features/teams/useTeamDetailTasks.ts) · [详情组件](../../frontend/src/features/teams/TeamDetailView.vue) · [页面导航](../../frontend/src/features/teams/useTeamsNavigation.ts) · [弹窗会话](../../frontend/src/features/teams/useTeamModalSessions.ts)

Team 候选弹窗分别管理查询、跨页选择和粘贴解析，筛选栏、列表与解析面板只渲染并发事件。关键词草稿与已提交查询分开，回车立即提交或等待 260ms 防抖，翻页只带已提交条件。越界最多补读一次。隐藏时取消列表和粘贴解析，恢复后按最终条件读取一次列表，保留跨页选区及首次邮箱快照。明确关闭弹窗（含离开 Team 应用页）或更换目标 Team 时重置会话。高级选人继续传递目标 Team 到账号页。候选筛选与分页的 HTTP 参数由 API 适配器转换。[弹窗装配](../../frontend/src/features/teams/TeamCandidatePickerModal.vue) · [候选查询](../../frontend/src/features/teams/useTeamCandidatesQuery.ts) · [候选读取 API](../../frontend/src/api/teams/candidateRead.ts) · [跨页选择](../../frontend/src/features/teams/useTeamCandidateSelection.ts) · [粘贴解析](../../frontend/src/features/teams/useTeamCandidateResolve.ts)

Team 绑定与更换母号共用一个弹窗会话，账号 HTTP 与响应解析归 API，关联索引完整遍历后才生效，探测与提交各自保留原取消和回包归属。账号、探测、工作区和本地选项分组件渲染；探测仍按 1500ms 轮询，成功后每 5 秒检查到期，更换母号只核验原工作区。[会话协调](../../frontend/src/features/teams/useTeamBinding.ts) · [账号 API](../../frontend/src/api/teamBindingAccounts.ts) · [关联索引](../../frontend/src/features/teams/useTeamManagerAssociations.ts) · [探测](../../frontend/src/features/teams/useTeamBindingProbe.ts) · [提交](../../frontend/src/features/teams/useTeamBindingSubmit.ts)

Team 加入弹窗由单一会话协调预检、补设上限、提交和分页回执，七类名单统计与净新增占席沿用后端结果。保存上限核对目标和修订，提交冲突只重新核算并等待二次确认；迟到受理仍上报原 Team，同会话隐藏时保留回执，回执沿用可见性感知的 3 秒轮询。首次明细按每页 20 条读取，API 层转换传输字段，后续翻页和轮询沿用响应的实际页条数。[会话协调](../../frontend/src/features/teams/useTeamJoin.ts) · [预检读取](../../frontend/src/features/teams/useTeamJoinPreview.ts) · [上限保存](../../frontend/src/features/teams/useTeamJoinLimit.ts) · [提交](../../frontend/src/features/teams/useTeamJoinSubmit.ts) · [回执](../../frontend/src/features/teams/useTeamJoinReceipt.ts) · [回执分页 API](../../frontend/src/api/teams/joinReceiptRead.ts)

Team 全局样式入口按原级联顺序导入 `styles/` 分片，基础控件、表格、详情、弹窗与响应式各有归属。原生 dialog、挂到 body 的菜单和账号页选人横幅仍使用全局选择器；账号桥接分片末尾保留原位置的表格覆盖。[样式入口](../../frontend/src/features/teams/teams.css) · [Portal 菜单](../../frontend/src/features/teams/styles/table-actions.css) · [账号桥接](../../frontend/src/features/teams/styles/account-bridge.css) · [响应式](../../frontend/src/features/teams/styles/responsive.css)

总览由 `useDashboard` 持有核心统计、能力、每日统计及读取与轮询状态。页面接线、纯数据投影、邮箱卡片、资产卡片与任务卡片分开；资产卡片以多根组件保留原 DOM 顺序。页面和卡片样式分别以 `scoped` 加载，每日统计沿用独立组件和原日期口径。[读取状态](../../frontend/src/features/dashboard/useDashboard.ts) · [页面](../../frontend/src/features/dashboard/DashboardPage.vue) · [纯投影](../../frontend/src/features/dashboard/dashboardViewModel.ts) · [每日统计](../../frontend/src/features/dashboard/DailyRegistrationStats.vue)

注册页提供发起注册、当前批次进度和日志入口。`useRegistration` 保留元数据、库存及生命周期协调，批次读取、日志详情和操作编排分别管理；批次面板的筛选、展开与阶段读取归独立 composable，标题操作与统计筛选组件负责展示和发事件。注册任务历史统一在任务中心查看，配置页“查看任务”按 `registration,registration_resume` 筛选，直接访问使用 `#tasks`。`GET /api/jobs` 要求 `view=batch`。注册页按 `progress_batch_id` 读取批次，轮询时传 `progress_detail=0`，展开时读取单任务进度。服务端按[根任务分组](../../core/registration/batch_progress.py)，以重试序号、任务编号选出当前尝试，重跑资格、进度和展示共用这次分组结果。批次切换仍支持取消请求及缺失批次回退。独立注册记录表和手工邮箱验证码输入界面已退役。[注册页面](../../frontend/src/features/registration/RegistrationPage.vue) · [协调入口](../../frontend/src/features/registration/useRegistration.ts) · [批次读取](../../frontend/src/features/registration/useRegistrationBatch.ts) · [批次 API](../../frontend/src/api/registration.ts) · [日志详情](../../frontend/src/features/registration/useRegistrationDetail.ts) · [操作编排](../../frontend/src/features/registration/registrationActions.ts) · [批次面板状态](../../frontend/src/features/registration/useRegistrationBatchPanel.ts) · [页面导航](../../frontend/src/app/navigationHistory.ts) · [任务/配置桥接](../../frontend/src/app/taskConfigBridge.ts)

## 3. 现有列表实现

| 列表 | 当前查询和分页如何工作 |
| --- | --- |
| 任务中心 | `useTaskList` 管已提交查询、请求序号和轮询。顶部目标输入以一次 250ms 防抖提交，回车立即提交并取消待读取，统一归首页、清选择和失效旧响应；列筛选和外部导航沿用原调度，纯文本条件仍等待 260ms；分面缓存和轮询保持原规则。列表持有页码、条数和筛选快照，API 适配器转换分页和分面参数，再发送到 `/api/operations`。[任务列表](../../frontend/src/features/tasks/useTaskList.ts) · [查询适配](../../frontend/src/api/taskListRead.ts) · [任务 API](../../frontend/src/api/tasks.ts) |
| 代理 | API 将页码与条数转成 `limit/offset`，校验响应中的条数、总数和偏移，并按响应的实际偏移判断列表越界。[代理 API](../../frontend/src/api/proxy.ts) |
| 批量任务 | `useBulkList` 持有筛选、后端游标与真实回退栈，API 层转换日期、请求参数和响应。筛选、表格和统计组件分别渲染。创建页通过 API 适配器读取分面和冻结名单状态。[分面与名单 API](../../frontend/src/api/bulkCreateRead.ts) · [批量列表](../../frontend/src/features/bulk/useBulkList.ts) · [列表 API](../../frontend/src/api/bulkList.ts) |
| Team | `useTeamsList` 持有查询、读取、分面、跨页选择与轮询接线，`useTeamsListActions` 负责同步动作。页面管理菜单和删除焦点，表头、表格与行组件分别渲染。工作区列表、母号关联和加入弹窗共用读取适配器。原客户端保留 HTTP 参数、ID/JSON 解析与幂等写请求。仓储按同一筛选计算总数并取页。[列表状态](../../frontend/src/features/teams/useTeamsList.ts) · [同步动作](../../frontend/src/features/teams/useTeamsListActions.ts) · [API 入口](../../frontend/src/api/teams.ts) · [工作区查询 API](../../frontend/src/api/teams/workspaceQueries.ts) · [查询](../../core/storage/teams/reads.py) |
| Team 成员 | `useTeamMembersList` 持有已提交筛选、分页、分面、当前页选择与轮询。API 适配器转换查询参数与分面键，页签保留角色及退出弹窗接线。普通读取清选择，静默读取保留当前页仍可操作的选择。[列表状态](../../frontend/src/features/teams/useTeamMembersList.ts) · [成员查询 API](../../frontend/src/api/teams/memberRead.ts) · [页签](../../frontend/src/features/teams/TeamMembersTab.vue) |
| Team 邀请 | `useTeamInvitationsList` 持有已提交筛选、分页和请求追踪，选择与写动作分别抽离。API 适配器转换列表参数与分面键，并用同一取消信号读取最终有效页的受理回执。清除入组批次筛选时仍追踪原受理回执。[列表状态](../../frontend/src/features/teams/useTeamInvitationsList.ts) · [列表与回执 API](../../frontend/src/api/teams/invitationRead.ts) · [业务动作](../../frontend/src/features/teams/useTeamInvitationActions.ts) · [跨页选择](../../frontend/src/features/teams/useTeamInvitationSelection.ts) |
| 账号 | `useAccounts` 协调已提交查询、分页、列表及状态轮询、分面失效；`useAccountSelection` 持有跨页选择与冻结动作快照；`useAccountPlanDetails` 持有详情缓存、共享请求及消费者租约。原 owner 继续提供兼容接口，筛选与表格沿用现有组件。[列表状态](../../frontend/src/features/accounts/useAccounts.ts) · [选择](../../frontend/src/features/accounts/useAccountSelection.ts) · [详情缓存](../../frontend/src/features/accounts/useAccountPlanDetails.ts) |
| 贩卖区 | `useSalesList` 分开搜索草稿和已提交条件，回车提交并归首页，来源/店铺/状态切换只带已提交搜索。同轮分页事件合并成一次最终条件读取，提交时立即使旧响应失效；同查询翻页或改条数保留选区，新筛选清选区，重复显示通知不重复读取，隐藏后恢复最终已提交条件。越界最多补读一次；补读期间总数再次收缩时校正页码、清空错页内容并提示手动刷新。API 适配器将页码、条数和已提交筛选转换为原列表请求参数。[列表状态](../../frontend/src/features/sales/useSalesList.ts) · [列表 API](../../frontend/src/api/salesListRead.ts) · [筛选展示](../../frontend/src/features/sales/SalesFilters.vue) · [页面接线](../../frontend/src/features/sales/SalesPage.vue) |

Team 工作区、成员和邀请列表会合并公共分页组件在同一轮发出的页码与条数事件，改条数时只读取一次新条数的首页。已生效筛选沿用原值。搜索输入先保存在草稿中，回车立即提交，连续输入 250ms 后仅提交最终关键词。组合输入完成后才开始防抖，逐项清除保留其余条件。 [Team 查询调度](../../frontend/src/features/teams/useTeamPagination.ts) · [Team 搜索](../../frontend/src/features/teams/useTeamSearch.ts)

Team 三张主列表在应用页签切走或浏览器标签隐藏时暂停读取及轮询，并取消在途请求。重新可见时先提交待发的关键词，再按最终条件读取一次含分面的列表。工作区和邀请的静默轮询从下一轮间隔继续，成员任务先恢复进度跟踪，后续静默刷新等待当前列表读取完成。邀请已受理的批次在隐藏期间仍可记录，恢复后继续跟踪原回执。[可见性门禁](../../frontend/src/features/teams/useTeamVisibility.ts) · [Team 轮询](../../frontend/src/features/teams/useTeamPolling.ts) · [详情任务](../../frontend/src/features/teams/useTeamDetailTasks.ts)

Team 工作区、成员和邀请读取时按相同筛选下的总数校正越界页码，最多补读一次。补读继续使用原筛选、条数和分面选项。若总数再次收缩，列表更新页码和总数、清空行并提示刷新。普通补读失败时清空无效页并提示重试，静默补读失败时保留此前显示。工作区删除后的列表刷新走同一路径。[Team 分页](../../frontend/src/features/teams/useTeamPagination.ts)

## 4. 与统一规范的差距

- **任务中心改条数与连续缩量。** 正常分页组件变更条数时同时发送首页事件，直接调用列表的 `setSize` 保留当前页。越界由已提交页码变化触发后续读取，连续缩量可能多次读取。[列表状态](../../frontend/src/features/tasks/useTaskList.ts) · [分页组件](../../frontend/src/components/ListPagination.vue)
- **代理记录补读。** 首次越界后最多补读一次，补读结果总数再次收缩时继续使用该次响应。三个记录表由页面共用读取协调。[代理记录状态](../../frontend/src/features/proxy/useProxyTraffic.ts)
- **候选账号 ID 搜索。** 输入框提示可搜索 `#ID`，实际查询按去除首尾空白后的原字符串精确匹配账号 ID，不去掉 `#` 或前导零。当前按 ID 查询应输入不带 `#`、不补前导零的数字；邮箱仍按输入值模糊匹配。本次保留原语义，提示与查询的统一需单独处理。[筛选栏提示](../../frontend/src/features/teams/TeamCandidateFilters.vue) · [后端匹配](../../core/teams/queries.py)
- **注册旧日志详情可见性。** 文档隐藏、关闭详情或卸载会取消读取；仅切换离开注册菜单不单独取消旧详情读取。[日志详情](../../frontend/src/features/registration/useRegistrationDetail.ts) · [生命周期协调](../../frontend/src/features/registration/useRegistration.ts)
- **注册注入请求的同步异常。** 若注入的 `create` 或 `action` 在返回 Promise 前同步抛错，历史执行顺序会缓存已拒绝的在途请求，影响同一实例的后续提交。本次拆分保留原顺序，行为修正需独立处理。[操作编排](../../frontend/src/features/registration/registrationActions.ts)
- **旧手工验证码参数。** `/api/manual-otp` 的非整数 `job_id` 在查询前转换时触发服务器错误。当前保留历史处理次序，该参数校验可独立修正。[验证码入口](../../webui/routes/job_routes/submission.py)

## 5. 兼容入口

`core.db`、`core.operation_task_store` 和 `core.account_task_store` 仍把旧模块名绑定到对应存储实现；层外调用只限公开目录中同一函数对象对应的领域能力。普通实体读写由存储仓储内部 ORM 完成，事务、兼容与专用 SQL 的归属见[存储架构](storage-architecture.md#orm兼容与事务)。任务列表、详情和重跑统一经 `/api/operations` 提供。旧 `/api/account-tasks` 的三个路由已退役。统一列表不附带旧列表中的 `token_refresh` 和 `codex_token_refresh` 调度配置。外部客户端须使用统一列表返回的任务 ID 查询详情和重跑，不能直接沿用旧账号任务 ID。历史记录由 `account_action_tasks` 投影到任务中心，重跑由操作服务按执行记录的来源 ID 分派。账号配置和 Codex 补跑[准备日志](../../core/codex/retry_log.py)时优先使用传入路径，未提供时按任务编号仅读取日志列，仍为空才使用默认路径。[业务存储别名](../../core/db.py) · [统一任务存储别名](../../core/operation_task_store.py) · [旧账号任务存储别名](../../core/account_task_store.py) · [路由](../../webui/routes/operations.py)

按功能查找代码和定向测试可用[功能地图](functional-map.md)，进程和服务健康核验见[发布与验证](../development/release-verification.md)。
