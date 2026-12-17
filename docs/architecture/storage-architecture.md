# 存储架构

PostgreSQL 保存本实例的业务事实。Python 数据库实现只归 `core/storage/`；业务层通过已审阅的领域查询、命令或有限工作单元访问。访问约束见[数据库访问](../../AGENTS.md#数据库访问)，本文维护实际入口、事务与专用实现归属。具体字段以表定义和显式映射为准。

## 连接与启动保护

- `postgres.py` 保留连接门面，数据库与 schema 保护在 `postgres_guards.py`，普通连接池、借还、专用连接和截止时间包装在 `postgres_connections.py`。`require_ready()` 在缺少连接配置或数据库不可用时终止启动，生产库 `turb_console` 默认受连接保护。[连接门面](../../core/storage/postgres.py) · [连接实现](../../core/storage/postgres_connections.py) · [连接保护](../../core/storage/postgres_guards.py)
- 等待连接达到 250 毫秒时，`db_pool_checkout_slow` 在借到时取样，归还后记录 `checkout_ms` 和含归还处理的 `borrow_ms`。超时事件 `db_pool_checkout_timeout` 在超时点取样。仅在驱动提供有效整数时记录池大小、上限、空闲数与排队数。取样不重置统计，不包含池名、连接串和语句。单次快照不能代表整个等待区间。[诊断回归](../../tests/storage/test_settlement_deadline.py)
- 期限游标对标准 Psycopg 连接和游标、非自动提交、内置非空参数容器且没有外层管线的指令，将剩余预算设置与实际 SQL 按顺序放入同一 pipeline，结果同步后才返回。不支持或不满足条件时保留原执行方式，空参数多语句、自动提交和 `executemany` 不改变。异常不重放 SQL，仍由原事务或保存点处理。[结果、错误与兼容回归](../../tests/operations/test_deadline_pipeline.py)
- Web 与 Worker 在同一实例共用数据库与 schema。用于开发和测试的隔离库与临时 schema 由[验证入口](../development/release-verification.md)约束，同一实例的运行目录和数据库身份见[部署与运维](../deployment/operations.md)。
- 账号、注册任务、邮箱池、凭证等基础行表由 `record_tables` 定义，`record_rows` 通过显式 ORM 映射读写，版本由 `records.py` 调度。任务、Team、销售和运行配置另有领域表及映射。[行表定义](../../core/storage/record_tables/) · [基础读写](../../core/storage/record_rows/) · [版本调度](../../core/storage/records.py)

## ORM、兼容与事务

`orm/base.py` 的 `Base` 和同一 registry 管理显式映射；结构升级仍归各领域 schema 初始化入口。共享行表从已有 `TableSpec` 声明列，不访问数据库反射；已有表上的历史自定义 `TableSpec` 同样不触发建表。完整注册事实与历史基础 Attempt 分开映射，基础任务库不必补齐事实扩展列。[映射基类](../../core/storage/orm/base.py) · [共享行表映射](../../core/storage/orm/record_entities.py) · [基础任务映射](../../core/storage/orm/operation_entities.py) · [注册事实映射](../../core/storage/orm/registration_entities.py)

`orm_session` 只绑定调用仓储已持有的非 autocommit 连接。引擎使用 `NullPool`，creator 返回既有连接视图，不创建或保留第二份物理连接。Session 禁止 commit/rollback，关闭会话不提交、回滚或归还调用方连接。自动开始、自动 flush 与关系懒加载不参与业务流程，写入在仓储内显式执行或 flush，返回前复制为字典、列表、标量等独立值。DBAPI 错误恢复为原 Psycopg 异常，保留错误分类和 SQLSTATE。[会话适配](../../core/storage/orm/session.py)

独立操作的事务由原仓储连接上下文持有；跨表操作由存储层的有限工作单元持有。业务服务只持有命名能力，不接收原始连接。有限能力不得接收可取得连接的仓储对象或 reader 注入；离线替身应 patch 固定存储模块的明确调用点，不能把可替换 reader/仓储当作公开工作单元参数。历史 `conn=None`、`cur` 等签名仍供存储内部同事务组合及兼容，不能作为层外传句柄的许可。operation、permit 与注册 schema 分别按原事务域翻译，结算使用已捕获的域，不能重新解析当前配置替代原域。[运行实体与域翻译](../../core/storage/orm/runtime_access.py) · [Team 工作单元](../../core/storage/teams/work_unit.py)

旧 `core.db`、`core.operation_task_store`、`core.account_task_store` 绑定到对应存储模块；兼容名只允许访问与公开目录中同一函数对象对应的有限能力。私有导出、通用行表或原始 SQL 不因旧别名成为公开接口。原入口、动态替换点和结果形状继续保留，新调用优先使用所属领域入口。[兼容门面](../../core/storage/db_legacy.py) · [领域重导出](../../core/storage/legacy_domain_exports.py) · [公开目录契约](../../tools/ci/storage_access/README.md)

映射保留提升列与扩展 JSONB 的合并、SQL NULL 与 JSON null、历史文本/布尔转换、`xmin` 乐观版本和冲突不覆盖语义。集合写入使用映射 DML、数组或单份 JSONB 记录集，不先逐项回查。SQL 次数在 DBAPI 层观测，首次方言探测与业务热路径分开计数。映射执行、同连接、外层回滚、只读和 schema 隔离由下表关联用例核对；这些契约和用例不代表本版本全仓门禁、部署或真实业务已经验收。

### 只读查询

公开 `task_queries.task_query()` 使用同一 ContextVar 标记只读范围，将缺 schema、表或列映射为 `TaskSchemaUnavailable`，退出及异常恢复原上下文。存储读取在此范围跳过初始化，不以请求补建结构。它是查询范围协议；需要一致快照时仍由仓储显式设置 PostgreSQL 事务。[公开范围](../../core/storage/task_queries.py) · [内部连接适配](../../core/storage/task_query_context.py)

Team 的 `read_snapshot()` 使用一条连接和 `REPEATABLE READ READ ONLY`，整个列表、详情或预览共用快照，工作单元拒绝写入。账号、任务、仪表盘等读取复用所属领域的已提交条件；读取缺失可选历史能力时沿用各自兼容结果，必需结构缺失则报错，不通过读取执行迁移。[Team 快照](../../core/storage/teams/snapshots.py) · [只读回归](../../tests/teams/test_storage_reads.py)

内部 `orm_read_session` 兼容原 autocommit 读取，不切换连接选项或建立新的物理事务，只接受映射 SELECT，拒绝文本 SQL、DML、写入 CTE、行锁和 flush/事务控制能力。普通写会话继续禁止 autocommit；仅 Worker 的历史 `begin_generation`、`heartbeat` 两个私有单语句 CAS 入口保留原 autocommit 写契约。[只读契约测试](../../tests/storage/test_orm_read_sessions.py) · [Worker 适配](../../core/storage/orm/runtime_workers.py)

## 业务表与读写入口

| 查找对象 | 事实和操作入口 |
| --- | --- |
| 账号 | `registered_accounts` 保存账号事实，明确筛选字段可建列或生成列，其他属性保存在 `data`。原账号仓储入口转发记录读取、读模型、凭据与会话、套餐和注册相关写入。生命周期、阶段抢占和批量读取各有对应仓储。[账号仓储入口](../../core/storage/accounts/repository.py) · [记录读取](../../core/storage/accounts/record_reads.py) · [读模型](../../core/storage/accounts/projection.py) · [阶段抢占](../../core/storage/accounts/stage_claims.py) |
| 注册 | `registration_jobs` 保存作业，`registration_attempts`、`registration_runs` 关联注册意图与执行实例。账号页的原任务来源由[注册来源查询](../../core/storage/registration/account_retry_sources.py)批量读取。领取作业时由数据库检查旧状态。批次邮箱领取记录独立保留。待运行作业的集合取消和历史作业删除归注册仓储，取消后更新统一任务投影。[作业状态](../../core/storage/registration/job_status.py) · [历史删除](../../core/storage/registration/job_deletion.py) · [Run 投影](../../core/storage/operations/projection_registration_run.py) · [作业仓储](../../core/storage/registration/jobs_repository.py) · [批量受理](../../core/storage/registration/bulk_submission.py) |
| 邮箱 | `email_pool_*` 保存各来源库存，`email_address_allocations` 保存地址分配。Butler 领取映射和供应商订单各自保留原身份，退还与删除走领域仓储。[库存](../../core/storage/email/pool_repository.py) · [地址分配](../../core/storage/email/address_allocations.py) · [Butler 领取](../../core/storage/email/butler_claims.py) · [订单](../../core/storage/email/provider_orders.py) |
| 代理 | `proxy_pool_resources` 保存库存资源状态，`proxy_leases` 保存任务占用与归还事实。`pool.py` 保留库存入口，领取与交付在 `pool_leases.py`，维护在 `pool_maintenance.py`；均由数据库协调。[库存](../../core/storage/proxy/pool.py) · [租约](../../core/storage/proxy/leases.py) |
| 任务与执行 | `operation_tasks` 保存任务，`operation_runs` 区分历次执行，事件与资源按任务、Run 关联。`runtime.py` 保留写入入口，提交、领取、租约、依赖、取消和终态分别由同目录 `runtime_*` 模块实现，远端意图与回执在 `remote_checkpoint.py`。列表和详情从统一仓储读取。[表定义](../../core/storage/operations/schema.py) · [执行写入](../../core/storage/operations/runtime.py) · [查询](../../core/storage/operations/store.py) |
| 批量任务 | 选择表固定目标，`operation_batch_controls`、`operation_batch_rounds` 保存冻结设置和轮次，运行关联表保存每轮对应的 Run。建表与保护触发器沿用同一初始化事务。选择仓储按来源约束范围，在冻结事务内固定目标与资格证据。批量命令保存逐项回执，Team 内联重跑与通用分页读取使用各自仓储。控制协调使用带 owner 和 fence 的租约。 批量结果筛选、公开结果转换和历史部分成功计数复用原 Run 证据。执行准入在批量运行仓储，Run 归属与持久通知、目标物化与受理回执分别由对应仓储保存。[批量表](../../core/storage/operations/bulk_schema.py) · [数据库保护](../../core/storage/operations/bulk_schema_guards.py) · [选择仓储](../../core/storage/operations/bulk_selections.py) · [冻结事务](../../core/storage/operations/bulk_selection_freeze.py) · [来源约束](../../core/storage/operations/bulk_selection_sources.py) · [批量命令](../../core/storage/operations/bulk_mutations.py) · [Team 回执](../../core/storage/operations/bulk_team_retry_receipts.py) · [回执分页](../../core/storage/operations/bulk_mutation_receipt_reads.py) · [协调租约](../../core/storage/operations/bulk_work_leases.py) · [结果投影](../../core/storage/operations/bulk_result_projection.py) · [准入](../../core/storage/operations/bulk_runtime.py) · [Run 归属](../../core/storage/operations/bulk_run_ownership.py) · [目标受理](../../core/storage/operations/bulk_target_submission.py) |
| 销售 | `sales_items` 通过来源标识关联原账号，`sales_item_events` 记录条目事件。销售条目与来源账号各自维护生命周期。[销售仓储](../../core/storage/sales/) · [销售服务](../../core/sales/service.py) |

### 账号认证与生命周期

账号级认证身份、Run 认证上下文及访问审计在各自仓储维护。原入口保留记录器和审计后读取，认证上下文按原配置和保留窗口清理。[认证入口](../../core/storage/accounts/auth.py) · [稳定身份](../../core/storage/accounts/auth_identity.py) · [运行上下文](../../core/storage/accounts/auth_context.py) · [审计与清理](../../core/storage/accounts/auth_audit.py)

账号封号与恢复、邮箱换绑、查活写回分别使用对应仓储。调用方仍可通过原生命周期入口访问。[兼容入口](../../core/storage/accounts/lifecycle.py) · [封号与恢复](../../core/storage/accounts/deactivation.py) · [换绑](../../core/storage/accounts/email_change.py) · [查活写回](../../core/storage/accounts/liveness.py)

**长期档案与短期会话。** [档案仓储](../../core/storage/accounts/device_profiles.py)按当前账号、规范化邮箱与 v1 密文信封共同校验归属。只读缺表返回空，不负责初始化。历史签名中的 `overwrite=True` 仅允许同源、同 ID 的完整补全或同值命中，`False` 仅首次插入。原行不可读、绑定冲突或内容不一致时保留原行。仅同值命中或显式触碰推进已有完整主档的使用时间。副档案独立保存，同一槽位的不同身份不得覆盖。原位变更保留原信封及审计扩展，读取只投影许可字段。

[原生指纹来源查询](../../core/storage/accounts/rust_profile_sources.py)只读当前账号、规范化邮箱和 DID 绑定的 `sentinel_rs/runtime` 快照，返回固定元数据与原生指纹标量，不返回 Cookie、HTTP 或 VM 现场。注册来源独立读取，操作按 ID 分页扫描最多 128 条，最多返回 32 条候选；尚未凑满请求数量且仍有历史未扫描时返回 `rust_profile_sources_scan_limit`。查询不初始化缺表或回填档案，旧来源落在有限候选之外时由领域明确报告缺证，不能静默生成替代身份。

[只读完整性检查](../../core/accounts/device_profile_service.py)区分不可读取、残缺和完整。已有按国家查询只读取完整主档案，不拼接副槽、不回填。读取失败的日志不包含原始异常。

[显式回填](../../core/storage/accounts/device_profile_backfill.py)由写入方单独调用，已有完整行直接返回副本。优先使用绑定一致的历史会话，其次取账号旧资料中的一组完整字段。只含数字账号 ID 的历史派生记录无法确认归属，跳过。回填不恢复登录态，也不批量更改既有账号。

**取证快照。** [快照写入校验](../../core/storage/accounts/device_snapshot_codec.py)要求首次注册的 `capture_kind` 和 `operation` 同为 `registration`。续跑和存量登录只能写操作快照。新增快照过滤凭据、代理和调试连接字段及其嵌套路径，历史快照不重写，不重新计算存储摘要。

**邮箱换绑。** [换绑事务](../../core/storage/accounts/email_change.py)核验未完成的密码恢复、邮箱分配及旧池记录的归属。首次成功在同一事务推进账号 `email_binding_version`（缺失按 0），更新凭据、重绑档案并清除旧短期会话。任一写入失败或归属冲突均回滚。未携带操作证据的同邮箱提交、已受控账号的旧式占用或写回均拒绝。

[受控写回](../../core/storage/accounts/email_change_guard.py)要求占用、标记运行和提交传递同一执行身份与请求号。事务中先锁 Run 再锁账号。账号只保存操作摘要和版本，目标与原绑定的校验摘要、操作归属及本地提交标记保存在 Run 的 `email_change_binding` 中。只有匹配的同代已提交回执可只读返回成功。执行失效、矛盾回执、核验材料不足均不得重写账号。[换绑执行方](../../core/accounts/email_change/execution.py)在领取目标邮箱前生成一次校验请求号，准备未获批准时停止。无执行凭据的历史接口不用于自动补偿。

[换绑 Worker](../../core/accounts/email_change/worker.py)在账号租约内读取绑定。仅本次执行在远端意图出现前的明确失败或可核对的拒绝回执允许清除本次占用。目标重复、已有邮箱认证占用、订单或远端结果未知、写回未确认及丢失执行权时都不返还目标邮箱。结果不明时保留未决证据，核实订单、远端结果、执行归属及账号当前版本后再处理，不按超时或地址相同推断完成。回退前应排空执行并隔离旧版的档案覆盖写入，保留未决操作并核实备份可恢复。

### Team 工作区与加入事实

`team_workspaces` 引用管理账号。成员、邀请、加入请求及逐项结果分别落表。写入口在同一事务中保存关联事实及待派发记录。列表从对应领域表读取，受理回执与成员事实分别查询。[表定义](../../core/storage/teams/schema.py) · [仓储入口](../../core/storage/teams/repository.py) · [工作区写入](../../core/storage/teams/workspace_writes.py) · [绑定探测](../../core/storage/teams/binding_probes.py) · [回执与待派发记录](../../core/storage/teams/request_outbox.py) · [认证上下文](../../core/storage/teams/auth_contexts.py) · [加入事务](../../core/storage/teams/joins.py)

Team 执行围栏对账号使用 `FOR NO KEY UPDATE`，继续阻止并发账号变更和删除，同时允许同步事务为邀请外键取得 `KEY SHARE`。其他来源的执行围栏沿用原锁定方式，不能用弱化账号互斥或增加远端重试处理锁冲突。

### Codex 凭证与回执

`codex_credentials` 保存凭证与刷新状态。`codex_callback_receipts` 保存外部回调的提交回执。确认回调和取得可用凭证有各自的记录。同步任务和远端账号关联由对应同步仓储维护。[表定义](../../core/storage/record_tables/runtime.py) · [凭证仓储](../../core/storage/codex/repository.py) · [同步关联](../../core/storage/sub2api_associations.py)

## 查询与投影

后台原有的 `admin_repository` 和 `PageRequest` 继续服务现有调用方。账号、Codex 和邮箱列表由对应仓储分页读库，注册只读取批次进度与目录，仪表盘共享各领域的统计条件。统一任务入口把列表、当前 Run 投影、详情、进度和历史记录交给各自的查询模块。[后台查询入口](../../core/storage/admin_repository.py) · [统一任务入口](../../core/storage/operations/store.py)

销售业务通过 [SalesWork](../../core/storage/sales/work_unit.py) 组合条目、店铺、来源与持久任务，业务层只持有命名能力。逐项操作仍使用保存点；异常只回滚当前项，外层失败回滚整批。执行写入仍先检查原 Run 围栏。Sub2API 的[上传与巡检工作单元](../../core/storage/sub2api_work.py)、[账号导入](../../core/storage/sub2api_import.py)和 [C2A 定向受理](../../core/storage/c2a_work.py)保留各自锁序、同事务回读与提交后派发。旧补传元数据回调参数仅作兼容，新业务调用传递上传或失败意图，由存储层执行元数据写入。

跨表写入由存储层当前领域工作单元持有事务，内部仓储按已有顺序加锁、读写并复用同一连接。账号批量入队在同一次提交中完成阶段占用、批次和 Task/Run 写入，新增任务提交后才唤醒 worker。[账号批量受理](../../core/accounts/bulk_submission.py) · [账号受理仓储](../../core/storage/accounts/bulk_submission.py)

批次控制行按操作加锁。认领使用 `FOR KEY SHARE NOWAIT`，物化和投影使用 `FOR NO KEY UPDATE`，不同目标可以并行。暂停、取消和停止仍先取 `FOR UPDATE`，同一目标的投影和认领仍互斥。认领遇到控制行或目标行锁忙时，在原准入保存点内回滚，保留排队并登记 `not_claimable`，不占用许可或推进公平游标。[批量认领](../../core/storage/operations/bulk_runtime.py) · [多连接回归](../../tests/operations/test_bulk_claim_locks.py)

受管认领在同一事务内复用已锁定的账号与 Task 快照，Run 条件更新直接返回领取结果及已有 Task UUID。Control 归属读取、Target 的轮次控制与更早链检查分别合并，锁序仍为 Control、Target、账号、Task、Run；关联轮次表的锁等待也保守回滚并重排。正常 Run、Task、开工事件、目标版本及投影待办通过 ORM DML CTE 的 `RETURNING` 逐级依赖写入，同语句不重读旧 Run 状态；后继事实缺失时由原保存点完整回滚。租约占用仍在 Run 锁后的新快照中判断。历史异常状态沿用完整链投影，已归属但缺失 Control 的损坏数据仍拒绝领取。[存储私有认领上下文](../../core/storage/operations/managed_claim.py) · [认领依赖写入](../../core/storage/operations/managed_claim_writes.py) · [真实数据库与查询次数回归](../../tests/operations/test_managed_claim_fast.py)

普通新候选的集合准入由 `managed_admission` 持有原事务，`managed_admission_writes` 在同一保存点依次写入 Run、Task、Event、Target、Outbox、Permit、Scope 并删除 Request。普通全新同批输入内部最多六十四项，实际数量受原容量约束且不等待凑组，逐候选模拟容量和公平；完整返回及组末新证明成立后才提交。最多八项的兼容组遇到可证明的账号竞争时先回滚集合保存点再逐项处理；宽组不适用须确认整个外事务回滚，再由应用层按原序以最多八项重试，未知提交结果保持完整原票据，不拆组重领。必需写入缺失则回滚外事务。正常套餐终态的 `settlement_terminal_write` 复用 `submit_intent` 的原锁序与事务，合并 Run、Task、Event、Resource 与精确 Lease 写入，回执摘要和其他结算义务仍由原入口持有。两者均使用映射表达式，不引入文本 SQL、连接池或隐式提交。[集合准入回归](../../tests/operations/test_managed_admission_set_write.py) · [终态回归](../../tests/operations/test_managed_terminal_write.py)

批量投影在同一事务中读取变更证据、写入目标增量并更新轮次和批次汇总。批量重跑先读取候选并锁定需要收口的父任务，再通过原保存点创建 Run。注册补密码交接维护子任务投影，注册收口按当前账号事实核对父 Job、Run 和批次，沿用结算事务。[批量投影](../../core/storage/operations/bulk_projection.py) · [轮次与批次汇总](../../core/storage/operations/bulk_projection_summary.py) · [批量重跑](../../core/storage/operations/bulk_retry_tasks.py) · [重跑候选](../../core/storage/operations/bulk_retry_candidates.py) · [补密码交接](../../core/storage/operations/registration_completion.py) · [注册收口](../../core/storage/operations/registration_followup.py)

注册派发初筛按原顺序读取身份、容量、驱动与兼容字段，自动重试扫描只读取判断所需的字段。选中后仍复核当前完整 Job。准入在原 advisory 锁内用一次聚合核对占用与执行身份，拒绝时写入最终阻塞原因。认领用条件更新同时清除阻塞原因并返回 Job，认领、许可和对应待办共享原事务。普通结果把完成进度、终态和转换待办一次提交，提交后再同步投影。需要独立保存的注册 Run 结果与诊断继续走各自的收口入口。[派发读取](../../core/storage/registration/dispatch_reads.py) · [原子写回](../../tests/registration/test_registration_atomic_writes.py)

执行许可仓储入口保留原连接配置、锁和进程状态。首次初始化成功后，同一进程和数据库、许可 schema 的热调用不再查询表是否存在；同名表重建须先停止相关任务，显式调用 `schema.reset_operation_ready()` 后重新初始化，不能依赖运行时自动发现在线 DDL。准入按冻结域领取许可，心跳和释放按同一执行身份处理，状态查询继续识别历史 scope。[许可入口](../../core/storage/operations/permits.py) · [准入](../../core/storage/operations/permit_admission.py) · [续租与释放](../../core/storage/operations/permit_release.py) · [状态读取](../../core/storage/operations/permit_reads.py)

Run 在开工前回队期间保留原 `started_at` 和批次链的启动事实。下一次许可认领仅在同域、同 Run 的原许可起点匹配 `unstarted_rollback` 回执且之后没有业务延期时重置 `started_at`，避免将未开工等待计入终态耗时。已开工的业务延期、缺少证据的历史数据与原回执保持原样。[认领计时](../../core/storage/operations/runtime_claim.py) · [回队回归](../../tests/operations/test_unstarted_run_timing.py)

任务协调器持有一份原执行责任注册簿和共享锁。准入在仓储的认领事务中复核范围，事务提交后才登记本地责任。回执与资源交接使用原执行身份，域扫描与线程启停复用协调器的状态与排空预算。[结算入口](../../core/operations/settlement.py) · [准入](../../core/operations/settlement_admission.py) · [回执与对账](../../core/operations/settlement_transitions.py) · [启停](../../core/operations/settlement_lifecycle.py)

账号筛选的字段、允许值和标签由一份元数据声明。`core/accounts/query.py` 规范化请求，领域 SQL 编译范围。列表、状态轮询、分面和批量固定名单复用账号查询规则。[字段声明](../../contracts/account_filters.py) · [查询契约](../../core/accounts/query.py) · [SQL 条件](../../core/storage/accounts/query.py) · [列表与状态读取](../../core/storage/admin_repository.py)

### 注册与历史账号事件投影

注册进度、注册事实及旧账号事件按 `source_system` 和 `source_id` 保持幂等。同键重复输入按第一次出现的顺序分配事件 ID，最后一份内容生效。没有可靠时间的注册阶段重放保留已有时间。先分块读出已存事件，仅对差异与缺项执行集合写入。更正按来源键排序，新事件保留输入顺序，第二块出错时由同一外层事务回滚整组。[事件批写](../../core/storage/operations/projection_event_writer.py) · [进度事件](../../core/storage/operations/projection_registration_run.py) · [旧账号事件](../../core/storage/operations/projection_account_events.py)

新 Job 与其 Attempt、Run 关联在同一来源事务中建立，受理失败整体回滚。Job 进度在短事务内锁后读取、合并并写回，来源更新与 `registration_projection_pending` 待办一并提交。待办递增 ID 标识本次变更，按来源保存最小脱敏阶段转换，换线或历史截断后仍能补回事件。注册事实在实际写入 `registration_events` 时登记其主键，检查点晚于进度写入也有独立投递。已关联 Job 的 Run 状态或原因摘要实际变化时，也在 Run 事务中核对归属并登记 Job 待办。账号会话和历史账号任务在相同业务域的源事务开始前完成待办结构准备，写入时同事务记录来源 ID，重放读取当前事实，不保存会话凭据。独立投影 schema 沿用原有同步，不消费业务域待办。[源端写入](../../core/storage/registration/job_source_writes.py) · [检查点](../../core/storage/registration/checkpoints.py) · [待办仓储](../../core/storage/registration/projection_pending.py)

来源提交后按变更和执行归属选择投影事务。提交前非阻塞复核 Job、匹配账号和适用的注册原因 Run，来源改变则回滚重试。只确认本次读到的待办 ID。[同步编排](../../core/storage/operations/projection_registration_sync.py) · [来源复核](../../tests/operations/test_registration_sync_source_fence.py)

1. 同代、同线路、同目标的活动阶段按 Task、Run 非阻塞加锁，只更新有差异的进度与事件。仅检查点推进且身份与投影仍匹配时也可使用此路径。[阶段投影](../../core/storage/operations/projection_progress.py)
2. 同库、批次元数据稳定、已有来源 Run 和当前执行映射的任务按 Attempt、Task、Run 依次非阻塞加锁。终态也能在此事务更新。合并真实差异后写入目标，阶段待办和历史步骤一并查重。事务内追加一条 `operation_projection_requests`，只含身份、来源版本和时间，不申请 Queue 或 Batch 写锁。未合并的请求在批次列表中仍显示延迟。[同批判定](../../core/storage/operations/projection_registration_stable.py) · [并发和回滚](../../tests/operations/test_registration_stable_sync.py)
3. 需要重新定位时先退出局部事务。初建、跨批、历史补录、原生 Run、补密码交接及元数据修复按批次 ID 升序锁住旧、新队列再读来源。子任务重放保留已建批次的类型和标题。显式重放根任务仍能更正来源信息，迁移不会批量改写历史业务行。

事实重放先集合检查来源、执行身份、关联账号、目标状态和独立 Job 待办。匹配的已锁来源只补差异事件；未绑定、锁冲突、历史格式不明或字段变化的来源退出当前事务后再单独同步。版本仍有效才允许提交补写。随后按原事实主键核对历史 Run 并确认对应待办。[集合检查](../../core/storage/operations/projection_fact_targets.py) · [重放回归](../../tests/operations/test_fact_replay_fast.py)

注册事实增量依据 `registration_events.id` 定位。批次核对从直接 Job、仅有历史 Run 和根 Attempt 三路取得候选，再按原批次归属规则过滤。映射优先采用同 Attempt 的注册 Task，Run 必须与事件的来源 Job 对应。已知 Job 尚未映射时可以先展示没有 Run 的事件，具备稳定映射后才确认。没有来源 Job 的历史事实允许不关联 Run。全量核对与增量投影都先按事实主键升序锁定来源，再读取映射并按原事件时间、ID 顺序写入，防止旧映射把已补齐的 Run 覆盖为空。来源待办承担新事实的增量投递，首次历史核对把尚未稳定映射且未入队的旧事实补入待办，随后才记录 `registration_facts_reconciled_v3`，之后正常 Job 更新复用增量路径。显式批次核对仍保留历史入口，读取接口不触发回放。[事实投影](../../core/storage/operations/projection_events.py) · [消费编排](../../core/storage/operations/projection.py)

现有投影 Worker 每轮分别消费一批来源待办和一个批次队列。来源先在短事务内按可用时间与 ID 有界领取，提交释放领取锁后再实际投影，目的写入提交前复核事实待办领取权，确认和失败退避按 ID、代次及有效租约匹配。失败从 5 秒起指数退避，最长 900 秒，崩溃后可重领并幂等重放。正常同步与补偿均保留来源事实，未确认请求可跨启动继续处理。[来源消费](../../core/storage/operations/projection_replay.py) · [补偿回归](../../tests/operations/test_registration_live_projection.py)

领取批次前，消费者跳过繁忙的 Queue 和 Batch，每笔事务合并同批最多 500 条请求，取最早请求时间与最大有效来源版本。更新队列与删除本组确切 ID 同事务完成。领取前先提交合并结果。中断、晚提交的小 ID、并发追加都可由后续轮次继续处理。显式全量核对不会被增量请求降级。[请求合并](../../core/storage/operations/projection_requests.py) · [消费与可见性](../../tests/operations/test_projection_requests.py)

批次队列以 `batch_id` 合并请求。入队和结算先锁 Queue，再锁 Batch。默认入队时间、租约起点、结算和退避统一使用数据库时钟，显式传入的请求时间仍保留。领取次数 `attempts` 同时标识代次，结算须匹配当前行、批次、运行状态、Worker 和代次。重领后迟到的成功或失败都无权清除新请求。连续失败数单独控制 5 至 900 秒退避，同内容重放保留退避，只有超过该批次 `source_version` 高水位的来源版本可以提前唤醒失败队列。`requested_at` 记录未处理的最早请求时间，`dirty_requested_at` 记录运行期间下一轮的起点。到期或过期领取跳过锁行，按可执行时间轮转。批次创建时间仅凭更早的有效来源更正，重复汇总不得改变完成时间，重新进入活动态时清空完成时间。[批次队列](../../core/storage/operations/projection_queue.py) · [汇总](../../core/storage/operations/projection_batches.py)

`registration_projection_pending.id` 按分配顺序递增，事务提交顺序可以不同。较低 ID 的新来源如果晚于高水位提交，会保留失败批次已有退避，批次摘要因此可能等待最长 900 秒。对应 Task、Run 仍按正常同步即时更新，来源待办继续持久保留。高水位按批次保存一个值，避免为每个来源无限增加版本账目。

注册事实 v3、操作任务 v8 和基础行表 v13 均由各域原入口显式迁移。已有任务 v7 只补汇总请求与索引，并核验队列唯一键。已有注册 v2 只补待办与索引，保留既有事实，不重复旧 checkpoint 回填。回退前保留源表、新增列和全部未确认待办，先用仍支持待办消费的兼容版本排空并核账，再切换到无法消费待办的旧版本。不得通过删除待办或直接回退整份 ORM 迁移处理积压，具体停启顺序沿用[部署与运维](../deployment/operations.md)。

### 优惠查询投影

`account_promotion_offers` 将账号优惠投影为可查询行，数据库触发器在源账号更新时同步。套餐、折扣、期限需要在同一优惠行上匹配。列表筛选不必逐条解析账号历史 JSON。[投影与迁移](../../core/storage/accounts/promotion_offers.py) · [匹配条件](../../core/storage/accounts/query.py)

历史成功结果可能包含转成 JSONB 时无法表示的转义字符。快照存在性此时记为 `unknown`，原始文本及已记录的优惠证据保留。基础行表 v11 在已有 schema 替换生成列函数。[生成列函数](../../core/storage/record_schema/account_functions.py)

### 统一任务诊断

诊断保存在对应 Run。日常列表和详情读取落库快照，区分已有规范诊断和旧记录。显式更正与撤销单独记录修订和清单。查询历史 Run 时按它自身的标识读取。归一化入口按运行身份核对证据，再按既有顺序裁决主因并生成响应。[运行身份](../../core/operations/diagnostics/normalization_identity.py) · [证据](../../core/operations/diagnostics/normalization_evidence.py) · [主因裁决](../../core/operations/diagnostics/normalization_arbitration.py) · [读取状态](../../core/storage/operations/diagnostic_reads.py) · [修订与清单表](../../core/storage/operations/diagnostic_schema.py) · [诊断归一与证据](../../core/operations/diagnostics/normalize.py)

### 任务中心历史归档

批量管理表初始化事务创建或替换删除保护和归属校验函数。删除 Task 和 Run 时分别按 `operation_batch_run_links.task_id`、`run_id` 检查实时引用，再关联目标轮次和控制表。批次未开始清理时仍拒绝删除受管资料。外部阻塞引用或已进入清理的批次允许解除关联。两条外键级联置空先后不定，原任务和执行均已删除且快照一致时才一并清空实时引用，保留快照。触发器和索引随批量管理结构初始化生效。[保护函数](../../core/storage/operations/bulk_schema_guards.py) · [隔离回归](../../tests/operations/test_retention_delete_guard.py)

历史仓储先扫描可归档的任务和空批次，排除有未合并请求的目标，再按有界分段读取快照。跨任务归属按事件主键、Run 和批次项分支双向检查，删除前分别按 Task、Run 探测残留。依赖和许可表只在最终资格复核前以 NOWAIT 加锁，整任务确有依赖待删时直接取得 SHARE ROW EXCLUSIVE，避免两个共享锁互相等待升级。归档回读校验通过后，用独立短事务重新核对行版本、运行和资源状态，并在同一事务清理通过复核的记录。[候选扫描](../../core/storage/operations/history_candidates.py) · [分段查询](../../core/storage/operations/history_sections.py) · [归档与清理事务](../../core/storage/operations/history.py)

## 运行配置与启动配置

启动参数清单在 `config/runtime.py`。数据库连接、实例的配置加密主密钥等从启动环境取得。数据库配置启用后，`runtime_config_values` 保存密文，`runtime_config_meta` 保存启用状态和版本，`runtime_config_history` 保存变更历史。进程配置观察器按版本应用变更。[配置门面](../../config/runtime.py) · [加密与事务](../../core/storage/runtime_config.py) · [配置观察](../../core/runtime/config_observer.py)

启动文件的路径、写锁和加载状态由 `env_loader.py` 持有，物理写入使用同目录临时文件替换。配置字段、默认值与范围由 schema 的声明模块提供，解析保留历史别名和来源优先级。有效配置通过原 schema 入口发布快照，保存和观察流程读取同一份已发布状态。[启动加载](../../config/env_loader.py) · [文件读写](../../config/env_file.py) · [配置声明](../../config/schema_data/) · [快照发布](../../config/schema.py)

## 操作、表与事务拥有者

下表按可独立验证的操作定位实现。读写类型中的“锁读”会参与写事务，不能用只读会话替代。ORM 是普通实体路径；同一入口中的专用 SQL 逐项见下一节，不按目录推断全部覆盖。测试列是应复用的关联回归，不是本次执行回执。

| 领域与操作 | 表、读写及实现 | 事务拥有者与关联回归 |
| --- | --- | --- |
| 共享行表 CRUD、乐观修改、冲突不覆盖、集合修改/删除 | 25 张 `record_tables` 行表；ORM `record_entities`、`record_commands`；提升列和 `data` 原子合并 | `records.transaction()` 或原存储调用方事务；[行表映射](../../tests/storage/test_orm_record_rows.py)、[并发](../../tests/storage/test_storage_concurrent_writes.py)、[次数](../../tests/storage/test_query_efficiency.py) |
| 设备快照读取、查重、不可变保存 | `account_device_snapshots`、账号锁；ORM `device_snapshots` 与共享 `AccountIdentity` 映射，显式 schema 初始化仍归原仓储 | `accounts.device_snapshots` 独立事务或原外层事务/保存点；[快照映射](../../tests/storage/test_orm_device_snapshots.py)、[原快照](../../tests/storage/test_device_snapshots.py)、[期限](../../tests/storage/test_settlement_deadline.py) |
| 账号列表/计数、集合素材、版本守卫、生命周期写回 | `registered_accounts`；`accounts.listing_entities`、`entities` 及共享行表 ORM；复杂分面另列 | 账号仓储连接或受理工作单元；[账号映射](../../tests/storage/test_orm_account_entities.py)、[列表预算](../../tests/accounts/test_account_read_performance.py) |
| 私有设备/会话、认证身份/上下文/审计、恢复与导入资料 | `account_device_profiles`、`account_protocol_sessions/identities`、`account_auth_run_contexts`、`account_auth_context_access_audits`、`account_password_recoveries`、`account_manual_import_materials`；ORM 读写 | 各仓储原事务；恢复沿 Run→Attempt→账号→lease 锁序；同上账号映射测试，密文只在授权领域解封 |
| 账号批量入队、换绑、查活受理 | 账号、Task/Run、批次和阶段占用；`accounts.bulk_submission`、`email_change_submission`、`liveness_submission` 的有限能力 | 受理工作单元一次提交，成功后通知；[账号批量](../../tests/accounts/test_account_bulk_submission.py)、[换绑](../../tests/accounts/test_email_change_bulk_submission.py) |
| 邮箱库存/分配/配置、事实队列、供应商订单 | 五类 `email_pool_*`、`email_address_allocations`、`email_inbox_profiles`、`email_service_sync`、`email_usage_reports`、`mail_provider_orders`、`remail_order_intents` 等；五池可用量和汇总分别用一条集合查询，地址查找保留原池优先级，同一意图重复领取按差异修复关联 | 邮箱仓储或 generation/import/usage/service 工作单元；地址互斥先于事件锁；[邮箱映射](../../tests/storage/test_orm_email_entities.py) |
| Codex 凭证读取、版本修改、计数、页内查询、批量受理/取消 | `codex_credentials`、回调回执、账号及 Task/Run；共享行表和 `codex` ORM；有序集合变更另列 | `codex.bulk_submission`/取消 scope 与 marker 仓储；[映射](../../tests/storage/test_orm_codex_entities.py)、[受理](../../tests/codex/test_codex_bulk_submission.py) |
| 代理库存、关联、候选领取、列表/分面及精确释放 | `proxy_pool_resources`、`proxy_leases`；ORM 同一快照区分已锁、忙碌和缺失锚点，按锚点集合取子租约期限，批量预留返回独立令牌 | 原 pool/lease 事务，独占租约在端点或出口锁内预查冲突并保留部分唯一索引；列表和计数共用可重复读快照；[代理映射](../../tests/storage/test_orm_proxy_entities.py) · [批量租约](../../tests/proxy/test_proxy_batch_storage.py) |
| 注册 Attempt/Run/Event、checkpoint、恢复、常规候选 | `registration_attempts/runs/events`、Job、Account；完整事实映射或基础映射，常规读写走 ORM | 注册独立入口、受理事务或结算已有连接；[事实映射](../../tests/storage/test_orm_registration.py) |
| 注册 Job 创建/状态/进度/恢复/删除 | `registration_jobs`、批次邮箱、关联 Task/Run；共享行表及领域 ORM，批量删除/停止/重试另列 | `jobs_repository` 各原事务，状态投影共享连接；[作业状态](../../tests/storage/test_job_public_status.py)、[来源](../../tests/storage/test_pending_registration_provenance.py) |
| 注册兼容投影、队列、补密码交接与父子收口 | Task/Run/Event、Attempt、`operation_projection_queue`、`operation_projection_requests`、Batch；普通读写 ORM，来源聚合另列 | 原投影分段事务，queue→batch 锁序；结算已有事务；[投影映射](../../tests/storage/test_orm_registration_projection.py) |
| 历史账号任务、事件、批次；任务详情/进度/历史、恢复 | `account_action_tasks/events/batches`、Task/Run/Event；`legacy_task_*`、`task_details`、`run_*_reads`、`recovery*` ORM | 各原仓储连接或外层连接；[任务实体](../../tests/storage/test_orm_operation_entities.py)、[恢复回执](../../tests/storage/test_orm_recovery_receipt.py) |
| 诊断审计与修订普通 CRUD | Run、修订、清单；`diagnostic_work`、`diagnostic_revisions` 等 ORM；JSON 证据投影与修订 CAS 另列 | `DiagnosticWork` 及各原诊断事务；同上任务实体测试与[修订回归](../../tests/storage/test_diagnostic_revisions.py) |
| Task/Run 提交、领取后写入、进度/事件、资源、租约、依赖、取消/终态/重跑 | `operation_tasks/runs/events/resources`、`account_operation_leases`、`operation_task_dependencies`、Batch/Item；`runtime_*` 普通操作 ORM | 原运行事务/领域工作单元；Run→Task、代际和执行围栏不变；[运行实体](../../tests/storage/test_orm_operation_runtime.py) |
| 许可、作用域、等待请求、公平游标 | `operation_execution_permits`、scope/request/cursor；`permit_admission/reads/release` 的 ORM 锁读、CAS 和集合操作 | 原准入保存点、释放互斥和捕获 permit 域；[许可映射](../../tests/storage/test_orm_execution_permits.py) |
| 结算票据、回执、处置、handoff、清理队列、资源确认 | `operation_settlement_*` 等六张结算表及资源/Run/permit；`settlement_*` 普通持久化 ORM | 已捕获结算域的原事务，专用单快照证明另列；[期限](../../tests/storage/test_settlement_deadline.py)、[结算回归](../../tests/operations/test_settlement_store.py)；部分场景需显式启用条件测试 |
| 固定名单、管理批次/轮次、命令/回执、执行归属、控制/投影/报告 | 11 张批量管理表，映射见 `operation_bulk_models`；`bulk_*` 普通查询/修改 ORM，物化与重跑集合事务另列 | `bulk_*_work` 有限工作单元或原冻结/投影/块事务；逐项失败回滚保存点；[批量映射](../../tests/storage/test_orm_bulk.py)、[共享提交](../../tests/operations/test_bulk_submission_shared.py) |
| Team auth/probe、工作区、成员、邀请、请求/项目、出站写入与执行回执 | `team_*` 实体、关联账号和 Task/Run；`team_entities`、`domain_entities` 映射；容量/领取/复杂同步另列 | `TeamWorkUnit` 或各原事务；独立 operation schema 沿原来源翻译；[Team 映射](../../tests/storage/test_orm_team.py)、[仓储](../../tests/teams/test_storage_repository.py) |
| 销售来源/店铺/商品/条目/事件、冻结/确认/释放/校正 | `sales_sources/shops/products/items/item_events`；`domain_entities` 映射和 `sales` 仓储 ORM | `SalesWork`/`sales_scope`；逐项保存点和整批外层回滚；[销售映射](../../tests/storage/test_orm_sales.py) |
| C2A/Sub2API 上传、确认、远端关联、巡检/修复 | `sub2api_sync_jobs`、`sub2api_deleted_targets`、`sub2api_monitor_repairs`、`c2a_monitor_repairs`、账号/Codex/Task/Run；入口为 `sub2api_work/import`、`c2a_work`，普通队列/确认/关联/ownership/passive/monitor 读写经 `orm/integration_entities.py`、`domain_entities` 等映射 | 上传/巡检有限工作单元或原确认事务，500 行分块和整波回滚；[分块](../../tests/integrations/test_sub2api_monitor_storage_chunks.py)、[确认](../../tests/integrations/test_sub2api_confirmation_store.py)、[C2A 受理](../../tests/integrations/test_c2a_monitor_submission.py) |
| 运行配置读写、Worker 代际/心跳、调度周期、兼容集合 | `runtime_config_meta/values/history`、`runtime_workers`、`app_collections`；`runtime_config`、`runtime_workers`、`scheduler_state` 和 ORM 映射 | 原配置双互斥事务、Worker 原连接、任务调度锁；[根实体](../../tests/storage/test_orm_runtime_entities.py)、[只读会话](../../tests/storage/test_orm_read_sessions.py) |

### 热路径 SQL 预算

以下是关联映射用例约束的热路径次数，保留原操作的粒度与提交边界。不要将 ORM 首次方言探测算成逐项业务读取，也不能跳过加密、锁或事实检查来满足次数。

| 操作 | 固定预算与对应约束 |
| --- | --- |
| 共享行表单行读取/插入/条件修改/集合修改或删除 | 各 1 条；空 ID 集合删除为 0；[行表映射](../../tests/storage/test_orm_record_rows.py) |
| 设备档案首次保存 / 读取 / 触碰使用时间 / 首次保存副档 | 初始化后 2 / 1 / 3 / 3 条。原实体组合约束保持 8 条。[实体映射](../../tests/storage/test_orm_account_entities.py) · [档案保护](../../tests/storage/test_device_profile_protection.py) |
| 旧账号资料回填 / 已有完整档案 | 5 / 2 条。[回填测试](../../tests/storage/test_device_profile_backfill.py) |
| 旧式换绑成功 / 同邮箱拒写 | 已初始化、含原邮箱池记录且无派生地址的测试场景为 25 / 2 条，均只用一条连接。[事务回归](../../tests/accounts/test_email_change_device_storage.py) · [回执归属](../../tests/accounts/test_email_change_commit_guard.py) |
| 新设备快照 / 重复保存 / 读取 | 3 / 2 / 1 条，包含账号锁与查重；[快照映射](../../tests/storage/test_orm_device_snapshots.py) |
| 注册 create_attempt / 无 Job 的 start_run / 单次 get/list/events | 2 / 4 / 1 条；[事实映射](../../tests/storage/test_orm_registration.py) |
| 注册进度、注册事实与历史账号事件的差异写入 | 每 1,000 个不同来源键读取一次已有事件。重放未变事件写入 0 次，每 1,000 个差异或新键写入 1 次。该预算仅计事件表。[进度](../../tests/operations/test_registration_progress_incremental.py) · [事实](../../tests/operations/test_registration_projection_batching.py) · [旧账号](../../tests/operations/test_account_projection_incremental.py) |
| 无账号运行任务创建 / 4 目标集合创建 / 重复集合提交 | 5 / 5 / 1 条；[运行映射](../../tests/storage/test_orm_operation_runtime.py) |
| 名单创建 / 管理批次创建 / 变更命令创建 | 3 / 8 / 3 条；[批量映射](../../tests/storage/test_orm_bulk.py) |
| Worker begin_generation / heartbeat / read_worker | 1 / 1 / 2 条，read 包含原目录探测；[根实体](../../tests/storage/test_orm_runtime_entities.py) |
| Team probe create / update / get；auth 上下文写入 | 2 / 2 / 1；auth 写 2 条含 Team 读取；[Team 映射](../../tests/storage/test_orm_team.py) |
| 销售来源 upsert/get、店铺 CRUD；商品替换 N 项 | 单次各 1 条；商品替换为店铺检查 1 + N 次 upsert + 状态更新 1 + 列表 1，无逐项回查；[销售映射](../../tests/storage/test_orm_sales.py) |
| C2A repair 整批保存/list/exists；Sub2API repair 保存 | C2A 各 1 条；Sub2API 原锁读 + upsert 为 2；巡检 repair 集合读取后每 500 行一条 upsert，501 边界和第二块失败整波回滚保持；[分块约束](../../tests/integrations/test_sub2api_monitor_storage_chunks.py) |

## 专用 SQL 与验证

保留原因须对应具体操作的原子性、数据库能力或已验证的读模型，不能仅因存在 `FOR UPDATE`、JSONB 或集合写就判为专用。普通锁读、JSONB 部分更新和集合 DML 已有映射实现。以下入口的 SQL 仍只在数据层；调整时应同时核对表、事务拥有者、历史输入和 SQL 预算。

可执行登记见 [special_sql_operations.json](../../tools/ci/storage_access/special_sql_operations.json)。每一项绑定路径、限定函数、AST 调用位置、调用指纹与拥有函数及其静态 SQL 依赖指纹，并保存表/关系表达式、事务拥有者、理由和回归。门禁扫描 `core/storage/` 的 `conn/cur.execute`、别名执行、`executemany`、ORM `text/literal_column`，并沿 SQL 参数追踪导入函数、局部代理和继承方法的转发调用。代理执行点与每个专用调用方分别登记，新调用不能借原代理批准放行。具有静态来源证明的映射表达式保留合法，新增 ORM 适配器只有全部静态调用方都可证明传入映射表达式时才免于文本执行登记。固定 PostgreSQL 片段和少量连接/ORM 适配器按明确类别逐调用登记，不能因此将文件内新普通读写放行。新增、修改、复制调用或改变已登记函数/SQL 常量均须重新审阅；不自动生成历史宽限。严格入口和受信任入口共用本检查，后者读取可信检查器同版本的登记，待检工作树修改登记不能自行放行。

| 入口/操作与表 | 专用理由、事务拥有者 | 关联回归 |
| --- | --- | --- |
| `record_rows.locked_claims.claim_next_row`；所选行表 | 排序候选 CTE、`FOR UPDATE SKIP LOCKED`、修改和 RETURNING 同句确定竞争胜者；原行表事务 | [行表映射](../../tests/storage/test_orm_record_rows.py)、[并发](../../tests/storage/test_storage_concurrent_writes.py) |
| `accounts.listing/status_listing` 密码共享分页；账号 | MATERIALIZED 基集同句给精确总数和页，空页仍有摘要；原查询事务 | [深页](../../tests/storage/test_account_deep_page.py)、[账号预算](../../tests/accounts/test_account_read_performance.py) |
| `accounts.listing_facets/query_summary`；账号、优惠、历史注册 | 自排除分面、优惠 LATERAL/UNION 与单次基集计划；原查询连接 | [状态查询](../../tests/storage/test_admin_account_status_queries.py)、[次数](../../tests/storage/test_query_efficiency.py) |
| `accounts.registration_proxy_backfill`；账号、Job | 窄页预限额、两类最新候选 LATERAL/UNION 决胜，保留期限内条件回填；回填仓储事务 | [账号映射](../../tests/storage/test_orm_account_entities.py)及调用方回填回归 |
| `codex.bulk_mutations._mutate_many`、`codex.listing` 全局统计 | 凭证有序 MATERIALIZED 锁定后同句变更；GROUPING SETS 保留历史连接计数与固定预算；各原批量/读取事务 | [Codex 映射](../../tests/storage/test_orm_codex_entities.py)、[统计](../../tests/storage/test_codex_statistics.py) |
| `email.ownership_queries`、`email.listing` 使用状态分支 | 账号/原始地址/历史成功与可选旧表归属 CTE；计数和分页前统一筛选；原邮箱读取事务 | [邮箱映射](../../tests/storage/test_orm_email_entities.py)、[邮箱列表](../../tests/storage/test_admin_inventory_queries.py) |
| `accounts.manual_import._normalized_emails` | PostgreSQL `unnest/lower/btrim` 输入集合归一，采用数据库大小写规则；原导入事务 | [手动导入](../../tests/storage/test_manual_import.py) |
| `operations.task_listing/task_read_*`；Task/Run 等 | MATERIALIZED 当前 Run、LATERAL 窗口与多维分面共享精确基集；原任务只读范围 | [任务只读](../../tests/operations/test_task_center_readonly.py)、[公开查询](../../tests/storage/test_task_query_public.py) |
| `operations.common_run_sql`、`orm.operation_compatibility` 派生列 | 历史来源状态、时间文本/时区、completion overlay 与安全 bigint 转换；由消费仓储原查询事务拥有 | [任务实体](../../tests/storage/test_orm_operation_entities.py) |
| `operations.history_candidates/history_sections/history`；历史任务及附属表 | xmin+诊断修订快照、字节预算、证据绑定、有界游标及 NOWAIT 复核；原快照读取和最终短删除事务 | [任务实体](../../tests/storage/test_orm_operation_entities.py)、[历史归档](../../tests/operations/test_task_center_log_archive.py) |
| `operations.cancellation.cancel_runs_many`；Run/Task/lease/event | previous MATERIALIZED 与多 DML CTE 同句保留原状态和跨块 winner；原取消事务 | [集合取消](../../tests/operations/test_task_center_cancel_collection.py)、[分块](../../tests/operations/test_cancellation_chunk_bounds.py) |
| `operations.plan_preflight`；候选来源、队列、Run | 同句候选资格、远端未知与窗口统计；原冻结/准入事务 | [准入策略](../../tests/bulk/test_plan_check_preflight_policy.py)、[并发](../../tests/bulk/test_plan_check_preflight_concurrency.py) |
| `operations.diagnostic_*`、`diagnostics`、`observations`、`completion_diagnostics`、`terminal_errors` | 可选旧 schema、JSON 证据指纹、修订 CAS、清单展开与有限证据投影；各诊断/运行原事务，普通审计 CRUD 已映射 | [诊断修订](../../tests/storage/test_diagnostic_revisions.py)、[任务实体](../../tests/storage/test_orm_operation_entities.py) |
| `bulk_retry._deleted_addresses` 与 `bulk_retry_legacy.prepare` 的缺失 Attempt 物化 | 重跑历史聚合已映射，保留跨邮箱池墓碑 UNION，以及双 root 历史身份防重与唯一约束竞争同句插入；原读取/集合受理事务 | [注册映射](../../tests/storage/test_orm_registration.py)、[重跑](../../tests/registration/test_registration_retry_bulk.py) |
| `operations.task_details` 的 Attempt 详情 | `SELECT *` 保留基础/完整注册 schema 不同字段形状，不强选旧库缺列或丢弃新字段；原详情读取事务 | [任务实体](../../tests/storage/test_orm_operation_entities.py)、[注册投影](../../tests/storage/test_orm_registration_projection.py) |
| `operations.runtime_dispatch` 派发与领取候选 | 单 CTE 双层排名依持久公平游标排序；有序 SKIP LOCKED 候选后状态写入已映射；原领取事务 | [运行映射](../../tests/storage/test_orm_operation_runtime.py) |
| `operations.settlement_write_fences` 原目标锁、`settlement_account_scope.account_tails_isolated` | 跨域 owned_root/child/continuation 锁。捕获结算域或借用认领原事务及一次期限保存点，用 JSON 集合输入在同一快照逐票据核对许可、账号、资源、回执及清理作业。池线路另核对 `proxy_leases` 中原执行的独立子租约。按输入顺序返回布尔结果，单项兼容入口复用集合核验。只读取证，不授予释放权限。同回执正常阻塞清理使用 `settlement_receipt_cleanup` 的 ORM 事务，保持许可、Task、清理行及资源锁序，不新增专用 SQL | [期限](../../tests/storage/test_settlement_deadline.py) · [代理归属](../../tests/operations/test_settlement_route_proof.py) · [账号隔离](../../tests/operations/test_settlement_account_isolation.py) · [集合核验与查询次数](../../tests/operations/test_settlement_account_batch.py) · [正常清理与回滚](../../tests/operations/test_settlement_receipt_cleanup.py) |
| `operations.bulk_*` 冻结/目标物化、投影、重跑和结果读模型 | 原多 DML CTE、记录集块写、历史 LATERAL/JSONB 结果筛选、锁与一次快照；所属冻结/块/重跑工作单元，不拆逐项事务 | [批量映射](../../tests/storage/test_orm_bulk.py)、[共享提交](../../tests/operations/test_bulk_submission_shared.py)及 bulk 领域回归 |
| `registration.bulk_submission/bulk_retry*`、`retry_followup_*`、`batch_stop*`、`job_deletion` | Job/Attempt/Task/Run 的有序集合锁、建单、停止/删除、历史身份补齐及阶段 CAS；所属受理/停止/删除原事务 | [事实映射](../../tests/storage/test_orm_registration.py)、[注册投影](../../tests/storage/test_orm_registration_projection.py)及注册批量回归 |
| `registration.account_retry_sources/job_retry_accounts/progress_reads/listing/batch_listing/analytics/completed_account_tasks` | 索引分支 UNION、历史 JSON 对象/字符串、窄证据 LATERAL、候选批次 CTE 及 DISTINCT ON 选取当前尝试、按有数据日统计。沿用各自的读取事务 | [注册批次](../../tests/storage/test_admin_job_queries.py)、[注册进度](../../tests/operations/test_job_progress.py)、[注册来源](../../tests/storage/test_pending_registration_provenance.py)、[日统计](../../tests/storage/test_registration_daily_analytics.py) |
| `registration.fact_backfill` | 历史 checkpoint 集合修复、缺列探测与显式回填核验；原迁移事务。Run 恢复的时间/许可围栏、诊断 JSON 写回已用映射表达式 | [事实映射](../../tests/storage/test_orm_registration.py)、[更正](../../tests/storage/test_registration_diagnostic_correction.py) |
| `operations.projection_*`、`registration_completion/followup` | queue→batch 锁序与脏标记、历史逻辑根聚合、不可逆 Attempt upsert、事件归属、当前代 CAS 与跨域收口；原投影分段或结算事务 | [投影映射](../../tests/storage/test_orm_registration_projection.py)及原投影/补全回归 |
| `operations.projection_events._project_registration_fact_events` 与 `_registration_event_candidates`，注册 Job、Run、Attempt、事实事件 | 对账事务通过 `to_regclass` 探测历史表，使用 CTE、UNION 按三路来源去重并按事实主键升序加锁，再核对缺失及跨批次归属 | [批次范围与旧来源](../../tests/operations/test_registration_projection_batching.py) |
| `operations.projection_events._registration_event_mapping`，Task 和 Run | 在增量或对账事务中，按 Attempt 集合用 PostgreSQL `DISTINCT ON` 取优先注册任务，按来源 Job 定位历史 Run | [迟到映射、跨块回滚](../../tests/operations/test_registration_projection_batching.py) |
| `registration.batch_stop.request_stops`、`registration.bulk_retry_commands._insert_facts`，Queue 和 Batch | 停止与重跑各自的集合事务用有序 upsert 和写入 CTE 同句返回最早等待时间并更新批次，保留运行中收到的新请求 | [停止](../../tests/registration/test_registration_batch_stop.py) · [重跑](../../tests/registration/test_registration_retry_bulk.py) |
| `operations.bulk_retry_registration._enqueue_projections`，Queue 和 Batch | 补密码交接事务先用 `jsonb_to_recordset` 排序后按批次合并请求，再用 `unnest` 升序获取事务级 advisory 锁，批次状态用映射更新 | [重试](../../tests/operations/test_registration_retry_bulk_actions.py) · [锁序](../../tests/operations/test_projection_transaction_locks.py) |
| `operations.schema._ensure_operation_schema` 与 `schema_execution_tables.create`，任务迁移版本和批次投影队列 | 任务初始化事务保留 v7 升级记录并登记 v8，建表或补列记录来源版本、连续失败次数与运行期间下一轮最早请求时间，保留原有诊断 v5、v6 迁移检查 | [诊断迁移](../../tests/storage/test_diagnostic_revisions.py) · [领取与重试](../../tests/operations/test_projection_queue_ownership.py) |
| `operations.projection_requests_schema.create` 与 `schema_batch_indexes` | 任务 v8 事务建立请求表、Task 外键及请求索引，创建并核验 Task 的 Attempt 索引与批次项的 Run 索引。核对系统目录、约束及依赖，只有冗余索引与有效唯一约束精确等价时才在非等待表锁内重验并删除 | [升级与回滚](../../tests/storage/test_batch_schema_upgrade.py) · [请求消费](../../tests/operations/test_projection_requests.py) |
| `records.ensure_record_schema` 与 `record_schema.indexes.ensure_batch_email_indexes` | 基础行表 v13 迁移事务登记版本，在注册 Job 和批次邮箱领取表创建并核验按批次及小写邮箱的表达式索引，保留原唯一键与两处历史排重 | [索引对照](../../tests/storage/test_batch_schema_upgrade.py) · [库存领取](../../tests/email/test_local_email_inventory.py) |
| `registration.pending_schema.install/mark_applied` 与 `fact_schema._ensure_registration_schema`，注册待办、事实索引和迁移版本 | 原注册初始化事务持有 schema 锁后显式建立待办、到期和来源索引、非空 Job/Run 部分索引并登记 v3。已有 v2 仅做增量升级 | [待办迁移、回滚与领取](../../tests/registration/test_registration_projection_pending.py) · [即时与补偿](../../tests/operations/test_registration_live_projection.py) |
| `operations.projection_registration_sync._cause_source`，PostgreSQL 关系目录 | 完整同步事务通过 `to_regclass` 探测旧独立投影域的原因 Run 表，缺表沿用原投影。原因读取及提交前非阻塞围栏均为 ORM 表达式 | [原因来源变化](../../tests/operations/test_registration_sync_source_fence.py) |
| `teams.preview/reads/account_relationships`、`outbox_queue`、`joins` 的已登记操作 | 容量 MATERIALIZED/LATERAL 身份去重、单句队列领取与递归父链锁；Team 原工作单元。普通候选、执行投影、同步快照与缺项释放均已映射 | [Team 映射](../../tests/storage/test_orm_team.py)、[只读](../../tests/teams/test_storage_reads.py)、[仓储](../../tests/teams/test_storage_repository.py) |
| `sub2api_job_execution.requeue_generation`、`sub2api_monitor_admission.enqueue_due_many` 三条原子 CTE、关联/诊断读模型与 C2A 的 session/advisory 锁 | generation 单句重排、Job 有序 SKIP LOCKED 后同句更新，以及诊断和最新 Run LATERAL 投影；原上传/确认/巡检事务。普通 NOWAIT/SHARE 锁读、取消/恢复集合更新与素材读取已映射 | [分块与回滚](../../tests/integrations/test_sub2api_monitor_storage_chunks.py)、[确认](../../tests/integrations/test_sub2api_confirmation_store.py)、[C2A 受理](../../tests/integrations/test_c2a_monitor_submission.py) |
| `accounts.credential_schema.ensure_schema`、`credentials._credential_write/current_reference`；账号 Token 生命周期 | 凭据代次触发器、事务局部写许可、观察序列属于 PostgreSQL 约束/会话/序列能力；原账号仓储事务。`credential_guard.raw_credential_row` 的普通锁读已使用实体映射，不能纳入触发器豁免 | [凭据模块](../../core/storage/accounts/credentials.py)、[凭据约束](../../core/storage/accounts/credential_schema.py)、[账号映射](../../tests/storage/test_orm_account_entities.py) |
| `runtime_config._lock/_metadata_table_exists`、`runtime_config_schema.ensure_tables`；配置元数据/值/历史 | schema 目录探针、显式初始化及 advisory 串行化；原配置写入/迁移事务，值与历史普通读写经 ORM，读取不补表 | [配置映射](../../core/storage/orm/runtime_config.py)、[配置初始化](../../core/storage/runtime_config_schema.py) |
| `record_rows.transactions._sync_identity_cursor`；导入行表及其序列 | 表锁内按 `max(id)`、真实序列与 `last_value/is_called` 只前移序列；原导入事务，普通行 CRUD 不归此项 | [行表映射](../../tests/storage/test_orm_record_rows.py)、[序列同步](../../core/storage/record_rows/transactions.py) |
| `instance_lock`、事务级 advisory、SAVEPOINT、SET LOCAL/TRANSACTION、目录探针 | 实例锁只验证原专用后端，失联不重新获取；超时、隔离、JIT 与锁归原事务；实体读写不能归入此项 | [期限](../../tests/storage/test_settlement_deadline.py)、[连接等待](../../tests/storage/test_postgres_wait_diagnostics.py)、[原后端所有权](../../tests/runtime/test_owner_connection.py) |
| `orm.record_statements.trusted_clause` 与固定 PG 表达式片段 | 主体 SELECT/INSERT/UPDATE/DELETE 使用映射；仅内部复杂历史 JSON/NOT EXISTS/只读 CTE 条件及排序保留参数绑定，词法门槛拒绝顶层主体、写入子句、多语句和注释。普通单列条件、ANY、默认排序走表达式；xmin、interval 与复合类型片段逐项登记 | [片段契约](../../tests/storage/test_orm_record_fragments.py)、[表达式](../../tests/storage/test_orm_record_expressions.py) |
| `record_schema`、各领域 `schema*`、迁移与维护 | DDL、触发器、索引、序列/catalog 与显式迁移；原迁移/运维入口，禁止 ORM 自动 DDL | [初始化顺序](../../tests/storage/test_schema_split_import_order.py)、[迁移及部署边界](../../tests/tools/test_deploy_storage_boundary.py) |

## 工具、CI 与测试数据归属

迁移、备份、部署探针和基准工具只编排命令及业务参数；数据库实现分别归 `core/storage/migrations/`、`maintenance/`、`benchmarks/`。部署探针必须兼容尚无新模块的旧 checkout，从受控载荷提供探针，在现役解释器与服务启动域读取，不能借目标 checkout 的新环境证明旧进程已空闲。备份目标固定性、超时和角色身份核对失败时仍失败闭合。[部署维护](../../core/storage/maintenance/deployment_probe.py) · [连接目标核验](../../core/storage/maintenance/connection_target_probe.py) · [部署边界测试](../../tests/tools/test_deploy_storage_boundary.py) · [备份测试](../../tests/tools/test_backup_oracle.py)

真实测试建数、连接、SQL、并发锁、失败注入与独立数据库断言只归 `tests/storage_support/`。普通测试持有固定领域参数和有限场景能力，继续编排动作并保留独立 SQL 取证，不能用被测仓储自证替代全部数据库断言，也不能把整个测试主体搬入支撑层。生产代码禁止导入支撑层；隔离启动器只调用已核验的 `isolated_probe.probe_database`。原生本地交付数据库归 `native_delivery`、`native_webui` 和 Rust 专用 store；不作为 PostgreSQL 业务库回退。[隔离支撑](../../tests/storage_support/isolation.py) · [隔离探针](../../tests/storage_support/isolated_probe.py) · [原生交付存储](../../core/storage/native_delivery.py) · [原生离线读取](../../core/storage/native_webui.py)

所有变更包含纯文档均先执行严格零命中边界检查，公开 API 目录按实际定义及有限返回能力维护；算法与目录变更独立复核。CI 从可信 Git 版本取检查器，不能用本次变更自行削弱检查。静态结果、隔离集成回归、条件进程/native 用例、部署健康和真实第三方流程分别验收，不互相替代。标准命令、安全测试库、`test_` schema 与按影响选测只维护于[发布与验证](../development/release-verification.md#存储边界检查)，检查器能力边界见[存储边界契约](../../tools/ci/storage_access/README.md)。

## 迁移与回滚

- 基础表按 schema 记录迁移版本，注册事实、任务与 Team 表使用各自的迁移入口。注册事实启动迁移取得锁后重新读取已提交的目录和版本，避免并发首次访问重复执行 DDL。现有大表的诊断索引另有显式建立、核验命令。[基础行表](../../core/storage/records.py) · [注册事实](../../core/storage/registration/fact_schema.py) · [任务表](../../core/storage/operations/schema.py) · [诊断索引](../../tools/migrations/migrate_operation_diagnostic_indexes.py)
- 任务表初始化在原迁移事务中依次建立主体表与执行附属表，再建立索引和读取投影。就绪检查与迁移版本仍由原初始化入口管理。[初始化](../../core/storage/operations/schema.py) · [主体表](../../core/storage/operations/schema_task_tables.py) · [执行附属表](../../core/storage/operations/schema_execution_tables.py) · [索引与投影](../../core/storage/operations/schema_indexes.py)
- 从历史集合导入行表时，使用专用迁移工具的预览、应用和逐条核验模式。兼容导出器从数据库重读并生成外部需要的文件，改动导出文件不会写回数据库。[集合迁移](../../tools/migrations/migrate_collections_to_tables.py) · [兼容导出](../../core/storage/compat_export.py)
- 运行配置迁移先预览，再备份原启动配置、加密写入并读回核对。恢复同一实例需要配套的数据库备份、启动配置与原加密主密钥。[配置迁移](../../tools/migrations/migrate_runtime_config.py) · [备份与恢复](../deployment/operations.md)
