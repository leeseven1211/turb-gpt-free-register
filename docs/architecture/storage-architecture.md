# 存储架构

PostgreSQL 保存本实例的业务事实。按下表定位写入仓储、读取投影和迁移入口。具体字段以链接中的表定义为准。

## 连接与启动保护

- `core/storage/postgres.py` 解析数据库和 schema，管理普通连接池和专用连接。`require_ready()` 在缺少连接配置或数据库不可用时终止启动，生产库 `turb_console` 默认受连接保护。[连接与保护](../../core/storage/postgres.py)
- Web 与 Worker 在同一实例共用数据库与 schema。用于开发和测试的隔离库与临时 schema 由[验证入口](../development/release-verification.md)约束，同一实例的运行目录和数据库身份见[部署与运维](../deployment/operations.md)。
- 账号、注册任务、邮箱池、凭证等基础行表由 `record_tables` 定义。读写和事务在 `record_rows`，版本由 `records.py` 调度。任务、Team、销售和运行配置另有领域表。旧 `core.db` 指向兼容门面，门面继续委托同一套仓储。[行表定义](../../core/storage/record_tables/) · [基础读写](../../core/storage/record_rows/) · [版本调度](../../core/storage/records.py) · [兼容门面](../../core/storage/db_legacy.py)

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

### Team 工作区与加入事实

`team_workspaces` 引用管理账号。成员、邀请、加入请求及逐项结果分别落表。写入口在同一事务中保存关联事实及待派发记录。列表从对应领域表读取，受理回执与成员事实分别查询。[表定义](../../core/storage/teams/schema.py) · [仓储入口](../../core/storage/teams/repository.py) · [工作区写入](../../core/storage/teams/workspace_writes.py) · [绑定探测](../../core/storage/teams/binding_probes.py) · [回执与待派发记录](../../core/storage/teams/request_outbox.py) · [认证上下文](../../core/storage/teams/auth_contexts.py) · [加入事务](../../core/storage/teams/joins.py)

Team 执行围栏对账号使用 `FOR NO KEY UPDATE`，继续阻止并发账号变更和删除，同时允许同步事务为邀请外键取得 `KEY SHARE`。其他来源的执行围栏沿用原锁定方式，不能用弱化账号互斥或增加远端重试处理锁冲突。

### Codex 凭证与回执

`codex_credentials` 保存凭证与刷新状态。`codex_callback_receipts` 保存外部回调的提交回执。确认回调和取得可用凭证有各自的记录。同步任务和远端账号关联由对应同步仓储维护。[表定义](../../core/storage/record_tables/runtime.py) · [凭证仓储](../../core/storage/codex/repository.py) · [同步关联](../../core/storage/sub2api_associations.py)

## 查询与投影

后台原有的 `admin_repository` 和 `PageRequest` 继续服务现有调用方。账号、注册、Codex 和邮箱列表由对应仓储读库，仪表盘共享各领域的统计条件。统一任务入口把列表、当前 Run 投影、详情、进度和历史记录交给各自的查询模块。[后台查询入口](../../core/storage/admin_repository.py) · [统一任务入口](../../core/storage/operations/store.py)

销售业务通过 [SalesWork](../../core/storage/sales/work_unit.py) 组合条目、店铺、来源与持久任务，业务层只持有命名能力。逐项操作仍使用保存点；异常只回滚当前项，外层失败回滚整批。执行写入仍先检查原 Run 围栏。Sub2API 的[上传与巡检工作单元](../../core/storage/sub2api_work.py)、[账号导入](../../core/storage/sub2api_import.py)和 [C2A 定向受理](../../core/storage/c2a_work.py)保留各自锁序、同事务回读与提交后派发。旧补传元数据回调参数仅作兼容，新业务调用传递上传或失败意图，由存储层执行元数据写入。

跨表写入由当前业务操作持有事务。仓储按已有顺序加锁、读写，并使用调用方传来的连接。账号批量入队在同一次提交中完成阶段占用、批次和 Task/Run 写入，新增任务提交后才唤醒 worker。[账号批量受理](../../core/accounts/bulk_submission.py) · [账号受理仓储](../../core/storage/accounts/bulk_submission.py)

批量投影在同一事务中读取变更证据、写入目标增量并更新轮次和批次汇总。批量重跑先读取候选并锁定需要收口的父任务，再通过原保存点创建 Run。注册补密码交接维护子任务投影，注册收口按当前账号事实核对父 Job、Run 和批次，沿用结算事务。[批量投影](../../core/storage/operations/bulk_projection.py) · [轮次与批次汇总](../../core/storage/operations/bulk_projection_summary.py) · [批量重跑](../../core/storage/operations/bulk_retry_tasks.py) · [重跑候选](../../core/storage/operations/bulk_retry_candidates.py) · [补密码交接](../../core/storage/operations/registration_completion.py) · [注册收口](../../core/storage/operations/registration_followup.py)

执行许可仓储入口保留原连接配置、锁和进程状态。准入按冻结域领取许可，心跳和释放按同一执行身份处理，状态查询继续识别历史 scope。[许可入口](../../core/storage/operations/permits.py) · [准入](../../core/storage/operations/permit_admission.py) · [续租与释放](../../core/storage/operations/permit_release.py) · [状态读取](../../core/storage/operations/permit_reads.py)

任务协调器持有一份原执行责任注册簿和共享锁。准入在仓储的认领事务中复核范围，事务提交后才登记本地责任。回执与资源交接使用原执行身份，域扫描与线程启停复用协调器的状态与排空预算。[结算入口](../../core/operations/settlement.py) · [准入](../../core/operations/settlement_admission.py) · [回执与对账](../../core/operations/settlement_transitions.py) · [启停](../../core/operations/settlement_lifecycle.py)

账号筛选的字段、允许值和标签由一份元数据声明。`core/accounts/query.py` 规范化请求，领域 SQL 编译范围。列表、状态轮询、分面和批量固定名单复用账号查询规则。[字段声明](../../contracts/account_filters.py) · [查询契约](../../core/accounts/query.py) · [SQL 条件](../../core/storage/accounts/query.py) · [列表与状态读取](../../core/storage/admin_repository.py)

### 优惠查询投影

`account_promotion_offers` 将账号优惠投影为可查询行，数据库触发器在源账号更新时同步。套餐、折扣、期限需要在同一优惠行上匹配。列表筛选不必逐条解析账号历史 JSON。[投影与迁移](../../core/storage/accounts/promotion_offers.py) · [匹配条件](../../core/storage/accounts/query.py)

历史成功结果可能包含转成 JSONB 时无法表示的转义字符。快照存在性此时记为 `unknown`，原始文本及已记录的优惠证据保留。基础行表 v11 在已有 schema 替换生成列函数。[生成列函数](../../core/storage/record_schema/account_functions.py)

### 统一任务诊断

诊断保存在对应 Run。日常列表和详情读取落库快照，区分已有规范诊断和旧记录。显式更正与撤销单独记录修订和清单。查询历史 Run 时按它自身的标识读取。归一化入口按运行身份核对证据，再按既有顺序裁决主因并生成响应。[运行身份](../../core/operations/diagnostics/normalization_identity.py) · [证据](../../core/operations/diagnostics/normalization_evidence.py) · [主因裁决](../../core/operations/diagnostics/normalization_arbitration.py) · [读取状态](../../core/storage/operations/diagnostic_reads.py) · [修订与清单表](../../core/storage/operations/diagnostic_schema.py) · [诊断归一与证据](../../core/operations/diagnostics/normalize.py)

### 任务中心历史归档

历史仓储先扫描可归档的任务和空批次，再按有界分段读取快照。归档回读校验通过后，用独立短事务重新核对行版本、运行和资源状态，并在同一事务清理通过复核的记录。[候选扫描](../../core/storage/operations/history_candidates.py) · [分段查询](../../core/storage/operations/history_sections.py) · [归档与清理事务](../../core/storage/operations/history.py)

## 运行配置与启动配置

启动参数清单在 `config/runtime.py`。数据库连接、实例的配置加密主密钥等从启动环境取得。数据库配置启用后，`runtime_config_values` 保存密文，`runtime_config_meta` 保存启用状态和版本，`runtime_config_history` 保存变更历史。进程配置观察器按版本应用变更。[配置门面](../../config/runtime.py) · [加密与事务](../../core/storage/runtime_config.py) · [配置观察](../../core/runtime/config_observer.py)

启动文件的路径、写锁和加载状态由 `env_loader.py` 持有，物理写入使用同目录临时文件替换。配置字段、默认值与范围由 schema 的声明模块提供，解析保留历史别名和来源优先级。有效配置通过原 schema 入口发布快照，保存和观察流程读取同一份已发布状态。[启动加载](../../config/env_loader.py) · [文件读写](../../config/env_file.py) · [配置声明](../../config/schema_data/) · [快照发布](../../config/schema.py)

## 迁移与回滚

- 基础表按 schema 记录迁移版本，注册事实、任务与 Team 表使用各自的迁移入口。注册事实启动迁移取得锁后重新读取已提交的目录和版本，避免并发首次访问重复执行 DDL。现有大表的诊断索引另有显式建立、核验命令。[基础行表](../../core/storage/records.py) · [注册事实](../../core/storage/registration/fact_schema.py) · [任务表](../../core/storage/operations/schema.py) · [诊断索引](../../tools/migrations/migrate_operation_diagnostic_indexes.py)
- 任务表初始化在原迁移事务中依次建立主体表与执行附属表，再建立索引和读取投影。就绪检查与迁移版本仍由原初始化入口管理。[初始化](../../core/storage/operations/schema.py) · [主体表](../../core/storage/operations/schema_task_tables.py) · [执行附属表](../../core/storage/operations/schema_execution_tables.py) · [索引与投影](../../core/storage/operations/schema_indexes.py)
- 从历史集合导入行表时，使用专用迁移工具的预览、应用和逐条核验模式。兼容导出器从数据库重读并生成外部需要的文件，改动导出文件不会写回数据库。[集合迁移](../../tools/migrations/migrate_collections_to_tables.py) · [兼容导出](../../core/storage/compat_export.py)
- 运行配置迁移先预览，再备份原启动配置、加密写入并读回核对。恢复同一实例需要配套的数据库备份、启动配置与原加密主密钥。[配置迁移](../../tools/migrations/migrate_runtime_config.py) · [备份与恢复](../deployment/operations.md)
