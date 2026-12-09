# 存储架构

PostgreSQL 是账号、任务、邮箱、代理、凭据和运行配置的事实来源。正常业务使用行级表及数据库事务；文件仅承载明确的导入、导出或恢复辅助职责。

## 现在的结构

```
core/storage/postgres.py   连接、schema、app_collections（调度状态、兼容集合和
                         迁移期旧数据）
core/storage/records.py     全部正常业务行级表：可行级 UPDATE、可跨进程原子抢占、可跨表事务
core/storage/compat_export.py    兼容文件的去抖导出器（后台，不在写入主路径上）
core/storage/db_legacy.py  薄兼容重导出门面、快照测试接缝及通用 API/域名邮箱兼容导出注册点
core/db.py               指向 storage.db_legacy 的旧模块兼容别名
core/storage/operations/legacy_task_store.py  历史账号操作任务的三张关系表（仅保留历史读取、旧单重试与只读迁移兼容）
core/account_task_store.py  指向 storage.operations.legacy_task_store 的旧模块兼容别名
core/storage/proxy/pool.py  代理库存与独占/共享子租约的 PostgreSQL 协调
core/proxy/supply.py      代理供应商后台补货、出口检测和固定供给参数适配
core/email/remail/order_coordinator.py  Remail 意图 CAS、原订单恢复和交付收口
```

账号（`core/storage/accounts/`）、注册任务（`core/storage/registration/jobs_repository.py`）、邮箱池（`core/storage/email/pool_repository.py`）和 Codex 凭证（`core/storage/codex/repository.py`）实现已全部下沉到对应领域仓储；其余领域仓储按 `core/storage/{accounts,registration,email,codex,operations,extract_link,proxy}/` 归组；根部保留连接、记录、兼容导出和运行配置等跨业务基础设施。原 `core.storage.accounts`、`core.storage.registration`、`core.storage.codex`、`core.storage.email.pool` 全模块名以同名包或门面模块保留并直接从领域仓储导出，不再通过 `db_legacy` 代理。统一任务存储入口是 `core.storage.operations.store`，`core.operation_task_store` 是它的模块级兼容别名。运行配置仓库位于 `core/storage/runtime_config.py`，由 `config/runtime.py` 继续延迟调用。

### 表

| 表 | 内容 |
|---|---|
| `registered_accounts` | 注册成功或手动导入的账号。手动导入的密码、2FA 密钥写入正常认证字段，并保存导入时间、来源和邮箱失效标记 |
| `account_manual_import_materials` | 按账号 ID 关联的加密原始导入资料。与账号凭据同事务写入，不随后续改密或密钥轮换更新；历史凭据补齐核对当前邮箱身份且仅填缺项。删除账号时级联删除资料 |
| `registration_jobs` | 注册/Codex 任务 |
| `registration_attempts` / `registration_runs` | 原始注册意图、检查点与每次执行实例；CLI 与 WebUI 都持久化恢复事实 |
| `registration_batch_email_claims` | 注册批次内邮箱领取历史；失败任务释放邮箱后仍保留去重记录 |
| `email_pool_outlook` | Outlook 邮箱池 |
| `email_pool_generic_api` | 通用 API 邮箱池 |
| `email_pool_domain` | 域名邮箱池 |
| `email_pool_icloud_hide` | iCloud Hide My Email 别名池 |
| `email_pool_butler` | Butler 手动导入的固定身份库存 |
| `local_email_claims` | 本地完整邮箱的稳定领取和永久去重记录 |
| `email_address_allocations` | 完整业务地址、母资源、固定收件版本、稳定领取归属和生命周期 |
| `email_inbox_profiles` | 实际收件箱的配置版本和凭据引用，不保存密钥副本 |
| `email_otp_requests` | 完整派生地址的认证租约、执行 fence、challenge 和候选消息事实，不保存验证码 |
| `codex_credentials` | Codex OAuth 凭证 |
| `codex_callback_receipts` | CPA/sub2 callback 提交回执；与可用 OAuth 凭证分开保存 |
| `sub2api_sync_jobs` | 凭证行引用、后端摘要、远端目标、代际、补传阶段和重试时间；不复制 Token |
| `sub2api_monitor_repairs` | 按后端与本地账号保存刷新、重授权、定向补传的接续阶段 |
| `c2a_monitor_repairs` | 按后端摘要、原 C2A 管理 ID 和本地账号保存 AT 摘要、刷新与定向同步任务引用、幂等提交键、修复阶段和重试时间 |
| `proxy_leases` | 1024Proxy endpoint、出口 IP、出口代次、所有权和隔离期的跨进程租约 |
| `proxy_pool_resources` | 独立代理库存的 profile、后台提取/检测状态、容量和生命周期事实；全局容量由数据库协调 |
| `remail_order_intents` | Remail 付费领取意图、供应商订单关联、CAS 提交状态、核验结果和私有恢复凭据 |
| `mail_provider_orders` | MailCode/Xigua 的历史领取身份、幂等购买键、原供应商订单、已购邮箱和私有取码游标 |
| `account_action_batches` / `_tasks` / `_events` | 账号操作任务（兼容模型） |
| `operation_selections` / `operation_selection_targets` | 查询快照、固定目标名单及预检；准备中的名单可在进程重启后继续 |
| `operation_batch_controls` / `operation_batch_rounds` | 批次控制版本、冻结设置、首轮和各重跑轮的范围与汇总 |
| `operation_batch_target_rounds` / `operation_batch_run_links` | 每账号每轮状态与精确归属的父、子及续接 Run |
| `operation_projection_outbox` / `operation_batch_control_commands` | 持久增量结果投影、控制回执与幂等恢复 |
| `extract_link_provider_jobs` | 按 Run 保存提链平台原单、付款材料和平台自带支付状态 |
| `extract_link_payment_orders` | 独立支付尝试、稳定幂等键、远端订单身份、支付状态和加密恢复请求 |
| `account_password_recoveries` | Roxy 原账号及手动改密的密文候选、执行归属和确认历史 |
| `account_protocol_sessions` | v3 刷新 AT 使用的加密登录 Cookie、设备画像和已验证身份，绑定账号及当前邮箱，默认保存 24 小时 |
| `account_device_profiles` | 刷新 AT、补密码和改密实际使用的加密设备画像，绑定账号及当前邮箱；不保存 Cookie，不随会话过期，换绑后不可复用 |
| `team_workspaces` / `team_members` | 已绑定工作区、管理版本、远端完整性、窄计数及成员事实 |
| `team_invitations` / `team_account_ownership` | 邀请与加入意图、单账号业务占用、独立于 Run 生命周期的席位预留 |
| `team_binding_probes` / `team_request_receipts` | 异步绑定证据、有效期和跨 Team 写接口的全局幂等回执 |
| `team_join_requests` / `team_join_request_items` | 固定名单及逐项受理、最近精确执行引用 |
| `team_outbox` / `team_execution_receipts` | 事务任务投递、消费租约及原管理身份的远端请求事实 |
| `team_auth_contexts` | 按本地账号与工作区独立保存的加密认证上下文 |
| `sales_sources` / `sales_shops` / `sales_products` | 销售账号来源、独立店铺及其商品快照；仅保存凭据环境变量名 |
| `sales_items` / `sales_item_events` | 来源账号与外部库存映射、销售事实、加密冻结材料、归档待办及变更事件 |
| `app_collections` | 调度状态、兼容集合、迁移期旧数据；不是正常账号/邮箱/Codex 列表的事实来源 |


### Team 工作区与加入事实

`core/storage/teams/` 保存领域事实，`core/teams/` 协调本地受理与现有任务网关。绑定或固定加入请求与 outbox 在同一事务提交；消费按准确租约确认，重投复用稳定任务身份。后台认证使用 `openai_interactive`，账号忙时协调父任务等待，再创建持有该账号身份的子任务；不改变其他账号任务的排队语义。

`team_account_ownership.account_id` 唯一约束防止两个本地 Team 并发受理同一账号。管理绑定、已确认成员、有效邀请和未决意图共同参与资格检查；历史多个 Team 的成员事实保留，不能拿唯一占用覆盖它们。远端只有邮箱的记录仅在规范邮箱唯一匹配时关联本地账号，已有账号关联不随远端显示邮箱变化而换人。归档不解除占用。

外部邮箱邀请复用 `team_join_requests`、目标任务与母号邀请子任务。`team_invitations.invite_only` 持久区分仅发送邀请与自动加入；执行与重跑同时保留该模式，后来按邮箱关联本地账号也不能改变原任务为自动接受。外部目标允许 `account_id=null`，不创建账号记录或认证上下文。远端邀请确认足以完成“发送邀请”任务，成员关系仍为未确认；同步取得同工作区、同规范邮箱的成员正证据后，将原邀请收口为 `accepted/joined`。外部待接受邀请和成员继续按邮箱去重统计容量。

人数上限与席位占用在工作区事务围栏内核对。成员、有效邀请及已预留意图按目标身份取并集；`purchased_seats=0` 是零上限，`null` 才允许明确的本地上限降级。成员或邀请名单不完整时占用及余量返回 `null`。失败、取消、未知回执和 Worker 租约结束不会自动清除业务占用；同 Team 重跑继续使用原意图与原位。

完整同步缺项使用持久的连续缺项证据：第一次完整名单缺项保留原事实，连续两次完整缺项才将成员标为 `left`，或将仍待接受的邀请标为 `unconfirmed`；没有明确证据不伪造已撤回或已过期。只有成员与邀请都完整、目标不再有已确认关系或有效邀请、原执行已终态时，系统才清除席位及未决占用；仍作为管理账号的绑定继续保留。同步失败和不完整名单不累计完整缺项证据，已接受的历史事实不改写。

列表读取物化计数、窄执行列及活跃状态部分索引。分页、total 与 facets 使用同一范围和快照；本地预检不初始化表、不解密账号材料、不写入名单或占位。成员与邀请保存 `last_task_id/last_run_id`，任务中心由 `operation_tasks.team_id` 精确过滤父子任务。

管理配置 revision 与远端请求回执分开控制。更换母号后，旧请求按原身份、工作区和执行围栏保存，不能覆盖新管理配置或较新的快照。成员加入事实先保存，认证上下文随后按 `(account_id,team_id)` 加密保存；后一步失败不能把已加入回退为未加入，也不覆盖原个人会话缓存。

### 销售映射与外部交付

销售仓储位于 `core/sales/store.py`。账号身份按 `(source_id, account_id)` 唯一，商品和库存外部引用包含店铺作用域。交付材料指纹跨店铺排他，防止同一材料从不同账号来源重复上架；公开投影不返回指纹或加密材料。

提交新上架时，在事务中冻结原店铺、商品和加密交付材料，并保存统一任务引用。重跑先回读原商品库存，只重新导入未确认的固定材料。外部库存确认与 `archive_pending` 在同一事务保存，归档由账号所属来源执行并回读。归档失败不撤销已确认的销售状态，启动及周期生产者会排队恢复冻结意图和归档待办。

历史同步核对全部启用来源的完整材料，唯一匹配后只建立映射，不隐式补归档。已售事实不会被旧库存快照降级；退款记录独立事实，不自动回库。销售任务只保存引用且不占用本地账号 ID 租约。一个中心数据库执行各店铺任务，`owner_id` 必须匹配当前执行端；不同部署独立数据库之间不提供双活协调。

### 公开结果与远端回执

执行器保存的原始状态、远端 intent、回执、注册 Attempt 和恢复检查点独立保留。公开任务 API 通过 `core/operations/presentation.py` 将历史 `attention_required`、`request_unknown` 等终态投影为失败；只有持久化 `requested_status=partial_success` 才保留部分成功。该投影不修改注册步骤、执行状态流转、重试能力、邮箱租约或原始业务结果。

列表 SQL 的状态条件、分页计数、facet 和详情使用同一公开口径。错误分类优先读取同次执行的具体 HTTP、邮箱、MFA、回调、Session 或存储证据；没有保存细项时明确标记对应阶段的诊断记录缺失，不据此推断账号停用或密码错误。批量平台历史汇总在读取时合并失败计数，按错误分类筛选时批量读取原 Run 证据，确保展示原因与重跑名单一致；正在排队或执行的请求保持等待语义。

手动终止后的许可清理可能晚于终态写入。若原 Worker 在交接完成前退出，启动和周期恢复会核对原执行票据、Run 身份及已有终态事件，补记独立回收证明，保留原 Task/Run 结果。只有确认原进程退出、原账号租约失效或已删除、物理资源已释放后，才释放执行许可和账号名额；尚未完成的资源清理继续保留许可并等待后续恢复。列表软删除只隐藏任务，不跳过这项恢复。

### 注册任务后台投影

持久投影队列的实际处理分为四个独立事务：Run 终态与诊断、Task 跟随最新 Run、
注册事实事件映射、批次汇总。前一段提交并释放写锁后，才执行后一段，避免同步写入与
后台修复在批次、Task 和 Run 之间形成反向等待。Run 的终态与对应诊断仍在同一事务提交；
Task 更新同时核对最新 Run 引用，不能用等待行锁前读到的旧终态覆盖新重跑。

四段全部成功后才确认队列完成。任一段失败保留持久重试，已提交段可幂等重放；
处理期间新事件仍通过 `dirty` 标记触发下一轮，进程中断沿用过期领取恢复。
这些阶段只维护任务中心投影，不改写原注册事实或触发注册请求。

### 统一任务诊断

`operation_runs.diagnostic` 是一次执行诊断的唯一规范记录，附带 `diagnostic_revision` 和
`diagnostic_updated_at`。Task 不复制该对象；公开列表和默认详情按 `run_no/id` 选取最新 Run，
最新 Run 尚未完成时显示其当前进度，历史详情按指定 Run 读取。内部动作受理沿用自己的活动执行选择，不受展示规则影响。诊断由受控观察、同一执行的证据和兼容旧字段经纯函数归一生成，
与原终态在同一事务写入。缺省未提供观察的旧调用仍保留 NULL/0，不能伪装成已完成规范化。

原因的类别、具体码与位置分开。位置包含步骤、阶段和实际动作；动作的提交、响应、业务结果、
本地结果四轴互相独立。`primary` 只代表当前执行，其他问题放 `issues`，历史、子 Run、恢复和
清理原因有各自关系。子因引用真实 Task/Run 及采用的诊断修订，不凭父 Task 的最新子执行补猜。
原业务 `status`、`error_message`、`cause_code`、重跑和结算策略继续由既有执行服务拥有。

来源指纹和主证据指纹只在诊断写入、更正及显式维护时核对，覆盖登记的结构化诊断输入。
普通列表、详情、进度和结果关键词搜索直接读取已保存快照，不重算指纹、不遍历证据判断过期，也不在 GET 中生成诊断。
已有诊断返回 `ready`，NULL 对象返回 `legacy`。
结果经过正式写入口变化时同步维护诊断和修订；直接 SQL 修改来源不会在页面刷新时隐式重新分类，需通过正式更正维护快照。
主原因最多引用四个实际事件，分段归档优先处理其它事件；最终段包含这些主证据及诊断审计。

历史规范化和更正使用 `operation_diagnostic_revisions` 保存前后值、变化原因、规则、幂等键
和来源条件。完整预览清单由专用 manifest 表持久化，通用批量命令只引用清单编号和 Run 编号，
每块 100 个目标沿原事务执行。仓储同一事务比较 Run 身份、修订、来源及规则所需事件集合，
任何冲突都跳过。撤销也生成新修订，并要求当前版本恰好对应待撤销记录。原业务状态、事件和
冻结的结算回执不重写。清理前校验审计集合及 Run 版本，部分归档不删审计，最终归档核验通过后
才清理；旧版本仅删除 Run 时，审计外键 `SET NULL` 保留原执行 UUID 和快照。

任务最终清理归档在原 gzip 中追加 `run_logs`：正文以 256 KiB 源字节的 base64 分块流式保存，Run 末尾的 manifest 记录关联、可用性、大小、SHA-256 与文件身份版本。部分事件归档不重复打包日志。归档回读、数据库删除前及在线文件删除前分别核验；文件变化保留数据重试。不可读源也核对身份和类型，旧归档回执没有日志凭证时不删除在线日志。没有留存的历史正文不会被补造成空的完整日志。

既有库先显式执行 `tools/migrations/migrate_operation_diagnostics.py`（v5）和
`tools/migrations/migrate_operation_diagnostic_revisions.py`（v6）；默认只读预览，
`--apply` 应用、`--verify` 核验。三个窄表达式索引由
`tools/migrations/migrate_operation_diagnostic_indexes.py` 独立以 `CONCURRENTLY` 创建，
不从请求路径或 schema 初始化事务创建。正式发布工具在目标代码和服务环境下执行并核验这些步骤，
开发与测试仍使用独立库/schema，不能借迁移绕过生产保护。

详细字段与证据规则见[设计文档](../superpowers/specs/2026-12-02-task-diagnostics-design.md)，
真实入口与测试证据见[覆盖矩阵](task-diagnostics-coverage.md)。

### 批量任务

批量平台复用 `operation_batches/tasks/runs`，另用上面八张表记录名单、轮次、归属与投影。账号列表和新建批次使用同一 `AccountQuery` 谓词；名单在一个数据库快照内固定，后续账号变化不改变本批成员。创建批次不逐个创建 Run，后台按窗口集合提交，账号忙时保留等待与退避。

每个固定账号的当前结果指向最近已冻结轮次；首轮和旧轮仍可单独查看，迟到证据只能更新其所属轮次。组合补全的父、子和续接 Run 都按精确引用关联，其他批次碰巧执行的同账号任务不会被计入。结果变更在事实写回事务中进入 outbox，后台增量投影；投影异常保留最近结果及同步状态，并隔离异常批次。

请求幂等键、控制版本和领取 fence 均持久化。取消未开始和请求停止分别处理未物化、排队及已运行目标；清理策略保留仍由批量平台引用的 Task/Run。只读接口不建表、不展开任务、不修复投影。完整事务边界见[批量平台详细设计](../reports/2026-11-10-bulk-performance-audit/detailed-design.md)。

### 历史归档与注册表迁移

曾有两种后台维护阻塞业务的情况。归档先锁 Task，级联删除时又需要 Run，和先锁 Run 的任务恢复形成死锁。另一次归档在压缩期间一直持有 `registration_jobs` 的读锁，账户列表首次读取又申请改表，后续普通查询排在改表请求之后，占满了 Web 的四个请求线程。

注册表由 Web 在开始监听前、Worker 在恢复任务前准备。迁移版本与表结构在同一事务提交。注册和统一任务迁移使用同一把数据库锁协调共享的 `registration_attempts` 表。注册迁移最多等锁 2 秒，失败回滚后可以重试。已部署版本冷启动只读版本号。账户、注册任务及统一任务的列表和详情读取已部署的表，维护命令的预览和核验也只读。

归档先按完成时间和 ID 各取最多 32 个终态任务和批次，再对这一页核验保留条件，批次还必须为空。整页都需要保留时，下一页从本页最后一条记录之后开始。本轮用完扫描预算时，下次唤醒从已有位置继续。

每片最多写 1,000 条事件，每次从数据库最多读 128 行。事件片和读取页均以原始数据 4 MiB 为目标，超大的单条记录可以独占一片，最后一片还包含任务等元数据。每页行数据在交还数据库连接后才交给 Python 脱敏和压缩。文件完成回读校验并落盘后，归档才开启删除事务，按 Run → Task 顺序取锁，再核对记录版本、关联关系和保留条件。已有记录在此期间变更、出现活动执行或遇到锁竞争，都保留受影响数据，留给后续扫描。每个数据库阶段有 2 秒预算。

大任务可以跨多个 v1 gzip 文件。前面的文件只包含事件，通过 `task_id`、`run_id` 关联，在各自提交后删除已归档事件。最后一片才清理 Task、Run 及原生日志。确认回滚时只移除本次发布且文件身份仍匹配的归档，无法确认提交结果时保留文件。后台支付对账同样先锁 Run 再锁 Task，每轮最多扫描 64 条、共用 750 毫秒，单条最多 250 毫秒，锁忙留待下轮。指定账号的对账独立查询。

### 独立支付订单

提链任务的 `payment_source` 在批次、任务及 Run 创建时冻结；历史记录缺字段时解释为 `native`。平台自带支付继续使用原提链状态；独立支付通过 `core/storage/extract_link/payments.py` 保存到 `extract_link_payment_orders`，跨 Run 保留稳定订单身份，不把每次重跑当成新付款。

支付提交前先在事务中保存提链材料所属节点、原请求体、幂等键和所用查询凭据，再调用远端。AT 与 API Key 等恢复数据以密文保存，复用运行配置主密钥；公开摘要不返回这些内容。远端订单身份、活动尝试和共享并发通过数据库约束及事务协调，写回同时核对当前任务执行围栏。回执丢失时重放原请求，取得订单 ID 后继续查询原单，服务重启与延期执行也沿用同一记录。

独立支付完成与本地 Plus 到账分别保存；独立套餐检查必须晚于本次订单提交阶段，不能使用任务最初创建后、但本次付款之前的旧检查结果确认到账。提链材料绑定具体远端节点，避免幻光父子单材料混用。

重复回执仅在账号、材料指纹、API 地址和支付来源一致时关联原订单；关联记录不重复占支付名额，也不能修改原订单归属。历史清理保留未结束支付、未完成套餐核验及仍被其他任务引用的原订单，已结束记录随任务一并归档，私有请求仍保留密文。

### 通用邮箱子地址

新库存采用手动导入；以下表结构同时保护历史母子身份、固定取码和恢复链路，不代表开启自动生成。当前操作规则见[邮箱资源与取码](../workflows/email-resources.md)。

母邮箱继续保存在原邮箱池中，`email_address_allocations` 保存完整子地址及其归属。历史 HME `forward_imap`、严格 `forward_butler` 和 Outlook 精确收件链路仍用于既有身份读取；Turb 的生成管理入口已经退出，子邮箱由 Butler 手动生成，不在这里维护默认每母额度或后缀策略。

历史预生成记录保留 `available/disabled`、稳定领取身份和 `generation_key`。`email_address_generation_requests` 保存原请求参数及零结果、部分结果，供历史身份核对与恢复，不代表当前开放生成入口。已有完整地址、累计生成历史与 owner 不能因为配置变更、删除展示记录或文档清理而丢失。

领取使用稳定 `acquisition_id`，通过事务级业务锁与行锁原子将合格库存从 `available` 改为 `reserved`，不在领取时同步上游、创建 profile 或生成后缀。地址与原 job、Attempt、批次领取记录使用同一个 PostgreSQL 连接提交；成功账号的 `email_address_id`、地址状态和账号引用也在账号写回事务内更新。失败、重启中断和结果不明保留原 root/Attempt 与地址，沿原身份重跑；全部状态均占用历史生成额度，已领取地址不回收给其他意图。注册容量统计仅计入母资源健康且固定 profile 有效的可领取库存。删除有子地址引用的母资源改为归档停用，检查与删除共用母记录锁。

`email_inbox_profiles` 固定实际收件身份、连接器、版本和 `credential_ref`。母资源首次成功派生后固定该版本，后续全局 Gmail 配置变化不会隐式切换同母子地址和母账号的恢复链路。Butler profile 固定 API 根地址和最终收件邮箱，API Key 使用版本化 `EMAIL_DERIVATION_BUTLER_SECRET_*` 引用保存在运行配置密文表；Gmail 应用密码同样使用版本化引用；Outlook 凭据沿用原母资源受保护字段。历史绑定和其凭据不能因关闭派生或保存新配置而删除。WebUI 配置回滚与 profile 密钥写入共享配置事务锁，数据库 advisory lock 防止跨进程覆盖。现有 IMAP profile 不会因全局模式改为 Butler 而改写；库存资格、恢复与取码均以固定 profile 为准。

`email_otp_requests` 对已入账的完整派生地址协调认证执行；不同子地址可并发，同地址的活跃执行受租约与递增 fence 保护。请求分别保留 challenge、发码代次、候选消息 ID、收件证据、cursor 和提交状态；取到候选仅记为 `offered`，不等于远端确认。超时可重新取得执行资格，旧 fence 不能覆盖新事实，未知提交保留原记录。邮件原文和裸验证码不进入子地址事实表；普通历史原地址仍沿原收件入口读取。

### 独立代理库存

`proxy_pool_resources` 是独立的 PostgreSQL 库存事实，容量按所有供应商 profile 全局计算。默认策略为：最少可用库存 2、最大容量 20、领取等待 60 秒、领取最低剩余寿命 300 秒、后台复检间隔 60 秒、空闲回收 300 秒、后台 worker 2 个。预热 profile 取默认注册国家、`PROXY_POOL_COUNTRIES` 额外国家，以及独立查套餐实际使用来源时的 `PLAN_CHECK_COUNTRIES` 并集；额外预热不改变注册国家或套餐业务国家。WebUI 启动时预热；CLI 在第一次领取时懒启动。凡启用代理的注册、账号功能和套餐查询任务只领取已经检测通过的库存，供应商提取、出口检测和补货都在后台执行。数据库不可用时直接失败，不降级为直连；显式配置的 `direct` 路线仍保持直连。worker 数量支持热加载，但 WebUI 展示的 worker 数只代表当前进程，库存容量和租约由 PostgreSQL 跨进程协调。快照按来源/地区返回 `ready`、使用中、`checking`、`rotation_wait`、故障等计数，并提供 `min_ready_total`；合计底数超过全池容量时只给容量提示，不虚构可用库存。

资源状态和任务租约分开保存。注册及认证任务创建独占 `pool_leased` 子租约；套餐查询只有在显式允许复用时才创建 `shared_leased` 子租约。正常释放进入 cooldown，冷却结束后可以重新领取；明确的线路传输故障在无活跃子租约且寿命足够时进入有界的 `rotation_wait`，由后台复检同一 endpoint，等待出口变化。轮换使用原资源的 `expires_at`，新 IP 通过国家、全局 IP 隔离和次数检查后才发布；复检或换代不会延长寿命。没有变化时继续等待，连续失败达到上限或剩余寿命不足时退役。容量缩减只退役 `ready`/`rotation_wait` 等无活跃子租约资源，不驱逐仍在使用的租约；有 profile 等待者时，维护任务可以回收其他 profile 的空闲资源。供应商 `time` 是固定粘性窗口，不代表一定更换会话或出口 IP，系统只把实际检测结果写入租约。

代理租约的 endpoint 所有权与出口 IP 隔离分别记录。`proxy_leases.endpoint_owner` 默认 `TRUE`，只允许当前出口代次持有 endpoint 唯一所有权；轮换后旧锚点改为 `endpoint_owner=false` 并保留 `recent`、原出口 IP、关联任务和到期时间，新增锚点继承原 endpoint 的 `expires_at`。endpoint 唯一索引使用 `endpoint_owner=true` 条件，出口 IP 的唯一约束、占用统计和复用次数仍跨 endpoint/profile/进程生效；迟到释放或迟到复检必须匹配原 token 与锚点，不能改写新代。旧索引迁移必须幂等执行，不能把改变谓词写进 `CREATE INDEX IF NOT EXISTS` 后就假定已有索引已更新。

代理池的 WebUI 入口是只读快照，返回脱敏状态、统计和生命周期信息，不承载领取/释放操作。完整供应商地址和凭据仍属于环境私密配置。旧 `PROXY_1024_MAX_ATTEMPTS`、`PROXY_1024_ROTATE_SESSION_TIME` 以及 batch/rotate 参数仅为诊断兼容保留，正常库存补货不按任务派生 `time`，也不按注册批次把 `num` 预取后分配。

本机浏览器中继的恢复资料保存在原 `proxy_leases.data.browser_relay`，只记录 Profile、监听端口、域名规则和开放状态；原代理地址沿用该租约已有的私有字段。服务重启后，有恢复资料的保留窗口重建原端口与原线路；端口冲突明确失败，不改用新端口或新租约。续跑的任务与 Run 可更新，线路流量仍归原租约；确认窗口关闭后才撤销对应恢复资格。此元数据不改变租约状态，也不进入普通租约列表。

### Remail 订单意图

付费邮箱领取不以 HTTP 返回值作为唯一事实。`remail_order_intents` 先记录 `prepared`，再由数据库 CAS 选出唯一执行者写入 `submitting`；只有该执行者可以发出付费 POST。POST 返回订单号后立即持久化 `order_created`，再在有限时间内 GET 原订单补齐凭证。异常退出或网络结果未知时保持 `submitting`/`request_unknown`，恢复流程只能查询同一 `acquisition_id` 对应的原订单，不能因为幂等请求头而自动重放未知 POST。

订单私有凭证写入 `private_json`，普通查询只返回显式安全字段白名单。只有订单号、供应商/项目/模式/库存策略匹配，且 durable 状态为 `delivered` 并已保存完整私有凭证时，协调器才向注册或换绑流程交付邮箱。`owner_kind`、`owner_id` 和稳定 `acquisition_id` 将 root 任务与 retry/resume 子任务绑定，缺少身份上下文时拒绝付费下单。核验接口只能恢复当前操作所属意图，并返回脱敏订单摘要。

### 其他邮箱订单与账号巡检

MailCode/Xigua 的原订单保存在 PostgreSQL，历史商品请求与幂等键一并保留。取码由 advisory lock 按 MailCode 邮箱或西瓜订单协调，锁使用独立连接池，先在池外按阶段预算排队。MailCode 原子保存取码游标与私有候选验证码，恢复时重新检查时间、有效期和取码请求身份。客户端内存缓存用于加快读取，重启时从 PostgreSQL 恢复。

账号巡检复用统一任务中心的 `operation_batches`、`operation_tasks`、`operation_runs` 和 `operation_batch_items`：父任务协调、每账号子任务走共享执行预算，清单保留最初 Run 关联用于历史读取；停止操作使用子任务当前活动 Run，单独取消子任务后同步收口父任务。AT 和套餐写回同时验证当前执行 fence 与账号邮箱/Token 快照，防止旧执行覆盖后续登录或换绑结果；套餐保存失败不覆盖已经确认的新 AT。巡检不新增 SQLite 或全量 JSON 集合。

### 字段策略：提升列 + JSONB

账号有 85 个字段且**高度稀疏**——`live_check_*` 只覆盖 11/240，`codex_agent_*` 只有
1 条——而且还在持续新增。全拆成列会让"加个功能"变成"写一次 migration"，正是
blob 方案当初被选中的原因。

所以只把进 `WHERE` / `ORDER BY` / 抢占条件的字段提升为真列，其余留在 `data jsonb`：

```sql
CREATE TABLE registered_accounts (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    email TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    archived BOOLEAN NOT NULL DEFAULT FALSE,
    deactivated BOOLEAN NOT NULL DEFAULT FALSE,   -- 派生列，见下
    plan_check_status TEXT,
    live_check_status TEXT,
    ...
    chatgpt_session JSONB,                     -- 完整 /api/auth/session，恢复用
    data JSONB NOT NULL DEFAULT '{}'::jsonb
);
```

加一个稀疏字段不需要改表，直接写进 `data` 即可。需要按它筛选时才提升为列。

账号筛选的纯字段、允许值及中文标签定义在 `contracts/account_filters.py`，
`core/accounts/query.py` 负责版本化请求规范化，`core/storage/accounts/query.py`
负责列表、分面和批量固定名单共用的 SQL。后台聚合仓储消费这些查询，不再作为领域
查询契约的反向依赖。新增固定枚举时同步生成浏览器元数据，前端构建会检查漂移。

密码的本地存在性与远端要求改密分别由 `account_has_password` 和
`account_password_change_required` 存储生成列表示；前者的 `has/none` 筛选直接使用
布尔列，不为本地状态计算历史错误。额度组合使用 `account_quota_value`，在账号写入时
规范化窗口及查询状态。版本 9 迁移为旧表补齐两列和索引，保留业务 JSON 与时间戳。
迁移增加存储生成列会重写旧表，应纳入正常发布的停机与排空安排。标准托管进程在
HTTP 监听前准备存储，账号列表 GET 受只读查询上下文保护；独立冷启动调用的 compact
状态读取仍可进入存储初始化入口，不能将其用作在线迁移触发方式。

Plus 优惠属于高频筛选字段，因此 `plus_promo_kind`、折扣比例、活动标识和展示元数据会
提升为 `registered_accounts` 真列；`account_promotion_value` 是 PostgreSQL 自动维护的
存储生成列，将折扣进一步区分为 `half_price` 与 `other_discount`。账号列表使用
`(archived, account_promotion_value, id)` 复合索引维持旧 Plus 分类。跨套餐和具体优惠组合
改由[优惠查询投影](#优惠查询投影)承担读取，历史 JSONB 仅在写入或幂等回填时解析，
不进入日常优惠筛选的全表查询热路径。

`registered_accounts.chatgpt_session` 是例外：它保存完整 `/api/auth/session` 响应，和
`access_token` 分开维护，供后续登录态恢复/续期使用；管理列表、兼容导出和普通账号读模型
均不返回该敏感字段。

独立多国家套餐查询在账号 `data` 中保存 `plan_check_countries`、`plan_check_country_results` 和
`plan_check_partial`，不新增全表迁移。`core/storage/accounts/plan_countries.py` 在同一短事务内先锁定并
校验当前 Run、执行实例和账号租约，再以账号行锁逐国合并检查点，阻止失去租约的旧执行
覆盖新结果；成功写入该国白名单结果及成功时间，失败保留该国上次成功结果。执行 Run 的
`data.plan_country_progress` 按国家保存 `wait_used`、等待切片开始/截止时间、`http_attempts`、
`pending`/`success`/`history`、重试时刻和原 Run 截止时间。首轮领取切片默认为 5 秒，单国累计等待
沿用入队时冻结的 60 秒预算；换线不重置该国 HTTP 尝试次数。初始化与每次进度更新都在执行
fence 校验下写回 Run 和账号投影；恢复先结算中断切片，已成功国家不会在同一 Run 内重查。
旧无 fence 的测试或兼容入口仍可工作，但不能借此访问生产库。公开列表和轮询均经过同一白名单
投影，不返回账号凭据、原始响应或完整代理地址。现有 Plus 优惠筛选字段由国家快照汇总更新，
各国的本次响应另外保存在任务事件中，后续查询不会覆盖旧 Run 证据。
注册查询不清空国家历史；国家列表留空后的独立查询使用原单次路径，页面不把历史国家
快照当作这次单次结果。多国家任务的 `plan_check_deadline_at` 按国家数和等待、请求预算
计算，轮询与恢复共用该期限。启动恢复在同一事务收口账号与未完成国家状态，已完成快照
和账号行数保持不变。

`registration_attempts.private_context` 保存协议注册的原密码及私有恢复上下文，仅内部恢复接口读取；普通 Attempt/Run、operation 读模型与事件投影不返回该列。公开检查点只暴露 `has_password` 和 `password_state` 等阶段信息，区分准备、开始提交和远端确认；写入必须匹配当前 Run/执行实例。CLI 按规范化邮箱绑定稳定 Attempt，不能接管已有 WebUI 意图或正在运行的实例。2FA 待确认密钥不会写成已启用的 `totp_secret`，核心账号和完整 session 在后处理前保存。

`account_password_recoveries` 独立保存 Roxy 原账号续跑及手动改密的私有恢复记录，不随任务历史清理级联删除。旧密码、唯一候选和账号密码版本摘要使用 `TURB_CONFIG_ENCRYPTION_KEY` 加密，普通账号、任务和事件投影不读取密文。检查点按 `prepared → started → unknown/confirmed` 推进；未完成候选按账号和邮箱唯一，重跑只在原执行结束后由真实的新执行接管。注册路径同时核验 OperationRun、RegistrationRun、Job 和 Attempt；手动路径核验当前操作执行及有效账号租约。候选登录明确确认后，在同一事务内校验密码版本、更新账号及同身份关联 Attempt 的当前密码，并保留密文历史与原有注册进度、Token 和套餐字段。缺少主密钥、归属不符或密码冲突均在提交新密码前失败。

**派生列** 由 `TableSpec.derived` 声明：`deactivated` 从 `account_status` 推导。
部分更新时，只有来源字段出现在本次改动里才重算，避免无关更新把它连带清零。

**永不入库的派生字段**（`_NEVER_PERSIST`）：`copy_line`、`account_copy_line`。
读路径由 `_decorate_account` 现算，兼容文件由导出时补上。在 `record_store._split`
这个唯一收口处拦掉，好过指望十几个调用点都记得。

### 优惠查询投影

`account_promotion_offers` 保存账号、国家与优惠组合的轻量关系投影。字段包含套餐、优惠类型、
资格、折扣比例、期限和历史标记；比例与期限使用 NUMERIC，未知值保留 NULL。
`offer_key` 由规范化套餐、类型、折扣与期限生成，不依赖活动标题或 campaign 标识。
主键 `(account_id, country, offer_key)` 保证同国同权益去重，
`(offer_key, account_id)` 索引支持优惠匹配与计数。归档状态仍关联账号表，删除账号通过
外键级联清理。没有国家证据时使用空国家，不借用注册国家。
`legacy_filter_values` 保存原始活动按旧规则生成的细分类，规范化组合合并时取并集，
让旧筛选继续保持原有范围，不因数字精度或期限单位归一化改变匹配。

投影随最终持久化账号事实在同一事务维护，覆盖正常保存、导入、通用记录写入和兼容入口。
只在顶层优惠及其历史 Plus 来源变化时重新抽取，逐国检查点不提前改变筛选生效时机。
失败和成功但缺少优惠字段时保留原成功事实，显式空数组才清空；none、unknown 和未查询
分别处理，不能以没有有效优惠行推断全部套餐无优惠。
账号查询的 `promotion=all_none` 复用 `account_snapshot_presence='none'`，列表、计数与批量
分面使用相同口径；旧 `promotion=none` 仍仅表示 Plus 无优惠。完整无优惠证据必须明确包含
Team、Plus、Go 的套餐与类型字段，缺字段归为 unknown。升级时更新判定函数，并仅重算
历史误标为 none 的生成列，不改变账号业务字段或更新时间。
`plus_offer_last_checked_at` 在成功结果明确带有优惠字段时更新，失败或缺字段时保留。
兼容触发器也会在旧确认依据被覆盖前将其保留到该字段；没有准确历史时间时写入 JSON null，
表示已确认但时间未知，区别于字段缺失。它区分明确的历史 `none` 与旧迁移默认值，
不参与注册步骤或任务调度；旧 v2 账号仍按已保存的成功证据回填。
兼容保存的 `plus_promo_duration_num_periods` 仍写原整数列，原始正小数另存
`plus_offer_duration_num_periods_exact`，供新组合键与标签使用。首次迁移仅从时间、单位和
提升整数均能核验的成功快照恢复该值；后续明确改写提升期限时使旧精确值失效。

列表、状态轮询、精确总数、分面与批量固定名单使用同一套投影谓词。套餐、折扣和期限必须
在同一行匹配，跨国家的同种优惠按账号去重。分面统计保留其他列、搜索、日期和归档条件，
忽略优惠列自身选择，并为已选零命中项保留可读标签。新组合使用
`offer_v1_` 前缀的稳定键，旧筛选值继续维持原有语义。

新增库和已有库通过显式版本迁移创建表、索引和维护逻辑，并使用同一规范化规则回填。
迁移完成后不在每次启动或列表请求中重扫账号 JSON。原优惠数组、逐国快照及任务事件仍作为
详情和历史证据保留，投影不承担历史任务存档。

## 关键机制

### 接缝：`_load_X` / `_save_X`

`db.py` 里六十多处调用方是"读全量 → 改 → 写全量"的形状。这对函数是天然接缝：
换掉它们底下的实现，调用方不必动。`_sync_table` 保留整表进出的形状，但落库时
只写签名变化的行（`_row_signature` 排除派生字段，免得它自己触发写入）。

只改一行的热路径不走接缝，直接用 `_patch_account` / `_patch_job`——读全表加逐行
比对签名，243 个账号约 210 ms，只改一行时没必要。

### 原子抢占

`_stage_claim_guard` 把"未被占用，或占用已超时"整条判据翻译成 SQL，配合
`UPDATE ... WHERE ... RETURNING`，由数据库保证互斥：

```sql
UPDATE registered_accounts SET live_check_status='queued', data = data || %s::jsonb
WHERE id = %s AND deactivated = FALSE
  AND (COALESCE(live_check_status,'') NOT IN ('queued','running')
       OR (live_check_status = 'queued' AND (... < %s)))
RETURNING id
```

`rowcount == 0` 即抢占失败。时间戳是 ISO 字符串，字典序即时间序。**缺失或损坏的
时间戳一律放行**——保留原实现"解析失败就放行"的语义，否则一行脏数据会让这个账号
永远无法再被领取。

### 跨表事务

`insert_account`、`import_registered_email_accounts`、
`recover_interrupted_registration_jobs` 三个操作同时改多张表。`_save_together`
把它们并进同一个 PG 事务——原先是两次独立落盘，中间失败会留下"账号已创建但邮箱
没标记 used"，那个邮箱之后会被再领一次、重复注册。

### 兼容导出

通用 API、域名邮箱的兼容产物由 `core/storage/compat_export.py` 在后台去抖生成。
账号、注册任务、Outlook、iCloud 邮箱池和 Codex 不生成自动快照，WebUI/API 直接查询 PostgreSQL：

- 导出器只接收"种类"名，到点自己从库里重读当前状态。合并因此天然正确——最后
  一次渲染写的一定是最新状态，也不必在内存里留几 MB 的快照。
- 渲染失败只记日志不重试。兼容文件不是事实来源，不能让它拖垮业务写入；持续
  失败时重试只会刷屏。
- 进程退出前 flush。`webui.sh stop` 发 SIGTERM，Python 默认直接终止进程，
  `finally` 和 `atexit` 都不执行，所以 `web.py` 把 SIGTERM 转成 `SystemExit`
  走正常退出路径。

内部环境变量（性能开关，不进 WebUI 配置页，与 `ACCOUNT_TASK_DB_SCHEMA` 同类）：

```dotenv
COMPAT_EXPORT_MODE=debounced|sync|off      # 默认 debounced
COMPAT_EXPORT_DEBOUNCE_SECONDS=5.0
```

### Codex 凭证与回执

Codex 的正常业务读写不依赖文件，也不把状态重复写入 `app_collections`。

| 表 | 正式列 | `data JSONB` |
|---|---|---|
| `codex_credentials` | `filename`（唯一）、`email`、`plan`、`account_id`、创建/更新时间、`archived`、`exported_count`、OAuth 状态与过期时间 | 完整 `content`、导出时间、sub2 上传次数/时间及同步错误、OAuth 刷新记录、归档时间等 |
| `codex_callback_receipts` | `filename`（唯一）、`email`、`source`（`cpa` / `sub2`）、创建/更新时间 | 完整回执 `content`，包括 callback、远端提交响应和提交时间 |

导出、sub2 上传计数在数据库端原子递增；凭证更新保留既有统计。callback 被接收仍只代表远端交接完成，回执不进入凭证列表，也不会把待确认授权改为成功。`CPA_SAVE_CALLBACK_RECEIPT` 继续控制是否保存回执，存储目标改为数据库。驱动返回的 `file_path` / `receipt_path` 保留原名称契约，仅用作逻辑标识，不保证磁盘文件存在。

主动下载从数据库即时生成 CPA 兼容 JSON，上传 sub2api 同样直接读取数据库。保存、刷新、归档、计数和删除不再生成或改写 `codex_accounts/`、`core/codex_accounts/`、`codex_导出状态.json`；删除数据库凭证也不删除历史文件。

历史文件通过独立迁移命令显式对账，不能在启动时扫描导入：

```bash
python tools/migrations/migrate_codex_files.py --source-root /绝对路径/turb-gpt-free-register --dry-run
python tools/migrations/migrate_codex_files.py --source-root /绝对路径/turb-gpt-free-register --apply
```

工具分别读取仓库根目录与 `core/` 下的历史凭证及对应状态文件。`--dry-run` 不创建表或写库，只报告数量及错误分类；`--apply` 仅补齐缺失记录，现存行的 Token、导出次数、归档状态和错误信息全部保留，重复执行新增为零。除文件名外，还按 `account_id`、无 ID 时按邮箱及套餐核对身份；更名前的旧副本计入 `existing_identity_credentials`，不会导入成第二条凭证。写入前取得与授权保存相同的身份锁并重新核对，避免并发授权造成重复。回执单独导入回执表；孤立状态只报告数量，不生成虚假凭证。同名缺失记录内容冲突、新记录身份重复或输入损坏时停止导入，防止部分迁移。文件不会被自动删除或移动，历史文件不替代 PostgreSQL 备份。

### 没有纯文件模式

`DATABASE_URL` 缺失或库连不上时，`postgres_store.require_ready()` 在入口直接终止
进程（`web.py` / `main.py` 各调一次）。**不再有"PG 读失败就回退兼容文件"的降级**——
静默降级会让两份副本悄悄分叉：读到旧文件、写回 PG，中间的变更就没了。

## 迁移与回滚

```bash
python tools/migrations/migrate_collections_to_tables.py --dry-run   # 只报告
python tools/migrations/migrate_collections_to_tables.py --apply     # 导入（幂等）
python tools/migrations/migrate_collections_to_tables.py --verify    # 逐字段对账
```

- 这是历史/一次性迁移工具：只从 `app_collections` 读取迁移期集合并写入行级表。
  根目录快照不再作为运行时或迁移回退来源。
- **id 原样保留**：现有 id 被 `codex_accounts/` 的文件名和
  `account_action_tasks.account_id` 引用，重排会打断这些引用。导入后
  `sync_identity` 把序列推到 `max(id)` 之后。
- 幂等：重复执行不会翻倍。
- 回滚：旧的 `app_collections` blob 仍在，可作为迁移审计落点；生产备份以 PostgreSQL 为准。

## 开发约定

1. **存储层改造在 worktree 里做**，线上目录常驻 `main`，重启不会加载改造中的代码。
2. **开发连独立数据库** `turb_dev`（生产数据的拷贝），不碰 `turb_console`。
3. **硬护栏**：`postgres_store.connect()` 拒绝连接 `turb_console`，挂在唯一的连接
   出口上，任何代码路径都绕不过。确需对生产库执行（正式迁移当天）要显式设
   `TURB_ALLOW_PRODUCTION_DB=1`。
4. **测试用一次性 schema**：继承 `tests.support_pg.PostgresTestCase`，每类一个
   `test_xxx_<uuid>` schema，每用例清空，结束即销毁。用 public schema 会被
   `_guard_production_schema()` 响亮拦下。
5. **启动恢复只允许改状态，绝不允许改变行数**——`tests/storage/test_db_storage_backend.py`
   的 `StartupRecoveryTests` 锁死了这条。

判断"哪些行被物理写入"用 `xmin`（PostgreSQL 记录最后写入该行的事务号），
不要用 `updated_at`：后者是秒级精度，同一秒内的写入看不出差别。

## 文件产物边界

仍保留文件形态、但不作为 Codex 凭证事实来源的兼容产物：

- Codex 主动下载的 JSON —— 从 PostgreSQL 按需生成的 CPA 兼容产物；历史
  `codex_accounts/*.json` 不再由运行时维护。
- `logs/run/sms_cancel_queue.json` —— 待取消的接码订单队列，带退避重试。这是**欠外部
  平台的动作**，崩溃后必须恢复，本质上和 `account_action_tasks` 同类。
- `logs/run/roxy_active_profiles.json` —— 孤儿浏览器环境登记表，崩溃恢复用。

**应当继续留在文件系统**的：`logs/`（WebUI、任务日志和运行时恢复状态，追加写 + 尾读）、sentinel 的子进程传参
临时文件、`.env`（装着 `DATABASE_URL` 本身，先有鸡先有蛋）、`logs/run/webui.pid`。


## 运行配置与启动配置

### 执行许可与配置一致性

`operation_execution_permits` 保存全局受管执行及 owner、execution ID、预约/执行/清理/调试状态，`operation_execution_permit_scopes` 保存对应全局、类型、批次与平台计数，`operation_execution_requests` 保存未准入请求与等待原因，`operation_execution_dispatch_cursor` 保存跨进程公平轮次。业务 task/run 继续由原表拥有，不另建第二份业务状态。

准入、容量检查、必要账号检查、Run 认领及许可创建在同一连接事务完成；取消与认领竞争同一状态，提交 worker 失败按 execution ID 回滚。配置保存先取得公共准入锁，再取得配置写锁，准入在锁内从运行配置表读取已提交的新键及 revision，不依赖进程缓存。配置提交成功后唤醒调度；通知丢失由 revision 轮询补位。

许可释放按 permit ID + execution ID 幂等裁决，任务字段先到终态不能提前释放清理中的许可。owner 心跳过期先待核验，结合主机与进程启动身份确认退出后回收；PID 重用或 TTL 单独不能证明可重跑。Run 恢复、提链续查与注册恢复使用同一 owner 判据，存活不明时保留许可并自动复查，数据库断连停止新准入。远端未知结果仍保留原回执，执行许可不替代邮箱、支付订单或账号事实。

`CONCURRENCY_POLICY_REVISION=1` 与完整新策略同事务保存，旧 `ACCOUNT_BATCH_WORKERS` 仅供预览，不无声推导历史全局。既有运行配置已激活但缺该标记时显示迁移待确认并保留 queued；新空库使用 schema 建议默认值。迁移预览为只读接口，具体配置与切换步骤见 [README 并发控制](../../README.md#全局与任务类型并发)。

运行配置使用独立的 `runtime_config_values`、`runtime_config_meta`、`runtime_config_history` 表。values 保存原始字符串的 Fernet 密文，meta 保存启用标志及递增版本，history 保存变更前后密文与操作来源。所有显式值都加密，包括代理地址、普通字段和不在可编辑 schema 中的历史密钥；数据库中不保存主密钥。默认值仍由 `config/schema.py` 定义，不复制一套数据库默认值。

`.env` 保留数据库连接与生产保护、WebUI 登录和 Session 密钥、`TURB_MAIL_CONSUMER_ID` 稳定身份，以及 `TURB_CONFIG_ENCRYPTION_KEY`。schema、连接池大小、本机 Node 路径和已存在的特殊隔离配置按需保留。启动脚本的 HOST/PORT 等从进程环境或 CLI 读取，不能仅写 `.env`。TASK_RUN_LOG_ROOT 必须在模块导入前由服务环境指定。

启动先加载外部配置，再解密数据库配置并缓存到内存，同时投影到进程环境以保持旧 getenv 读取契约。启用后数据库为运行配置的唯一持久化来源，旧文件中的运行字段不会覆盖数据库；主密钥丢失、解密失败或数据库不可用会明确失败。普通配置修改先校验整套候选，在同一数据库事务中写入及热加载；失败回滚数据库、环境、模块常量及已发布快照。只有成功保存才发布新快照，已入队任务仍使用原不可变快照。

历史邮箱 `credential_ref` 原样保留，`EMAIL_DERIVATION_IMAP_SECRET_*`、`EMAIL_DERIVATION_BUTLER_SECRET_*` 引用对应的密钥迁到同一密文配置表。读取与回执使用原引用，不能在迁移中换成当前全局 Key。配置页仅返回敏感项是否已配置，历史记录也不存明文。

### 显式迁移

```bash
python tools/migrations/migrate_runtime_config.py --source-root . --dry-run
python tools/migrations/migrate_runtime_config.py --source-root . --apply
```

升级前停止服务并备份 PostgreSQL。进程由 launchd、systemd 等托管时，先暂停自动拉起并确认监听关闭，迁移完成后恢复原托管，避免备份和对账期间后台 worker 继续写入。dry-run 只读统计，不建表、不生成主密钥、不改源文件。apply 持有文件锁及数据库事务锁，先以0600备份原文件并持久化主密钥，再将全部非启动字段原值加密写入，核对读回一致后启用数据库配置，提交成功才原子精简 `.env`。未知字段不静默丢弃，已有不同数据库值不被旧文件覆盖；冲突或失败保留原始资料，重复执行可完成中断后的精简。空值、列表和历史别名沿用原解析语义。

回滚必须成套保存并恢复数据库、精简后的 `.env`（含原主密钥和消费者身份）及原 `.env` 备份。数据库备份包含密文，主密钥不匹配时无法恢复配置。回退旧版代码前需停止服务并恢复旧 `.env`，不能仅回退代码后让旧配置无声生效。不要重新生成 `TURB_MAIL_CONSUMER_ID` 或更换主密钥。

### Butler v2 租约映射

`email_butler_lease_bindings` 按规范 API、稳定客户端和原租约保存完整地址映射，各代租约历史分别保留。`acquisition_refs` 与 `verified_acquisition_refs` 区分读取恢复与原操作的退租证据，不能把一个意图的释放权转给另一个。`credential_ref` 指向既有加密版本，不保存 Key 明文。导入时映射、库存和项进度共用事务；历史映射仅恢复原租约，不分配替代地址。
