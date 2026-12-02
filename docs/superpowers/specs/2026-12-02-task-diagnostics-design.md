# 统一任务诊断实施设计

日期：2026-12-02。状态：代码实施与本地验收完成，发布及真实历史更正未执行。设计核对基线：`658e92c5`；实施基线：`e5a2b269`；最终整合主干：`7e5a6e65`。已有并行会话改动作为基线保留。

## 1. 目标与方案选择

本方案统一“在哪个动作停止、为什么停止、远端结果是否确定、依据是什么”的表达，覆盖当前 41 个任务模板（原设计 40 个，主干新增登录后重置密码后补齐为 41 个）。保留现有 Task/Run/Event、执行器、资源租约及结算框架。采取“新增规范诊断，逐域接入，统一读取，分批规范化历史记录”的渐进路径。

不选择继续堆叠文本关键词：无法修复生产端信息丢失及展示推断反写。也不选择重写全部状态机：现有证据只支持诊断链路重构，重写会扩大到注册、请求及恢复行为。

四批工作为：共同诊断契约；各任务生产端接入；统一页面与筛选；历史检查及更正。第二批分六组，第三批和第四批的只读准备可交错推进。每个小交付必须具备独立回归证据。

## 2. 已验证的问题与必须保留的行为

现有 `progress._failure()` 会在没有明确失败证据时选择最后一条非结束活动，包括网络成功事件；`finish_run()` 再将该推断写入 Run/Task。另有结构化码被正文覆盖、逐国字段错配、支付码未接入、父子任务丢原因、列表与详情取数不同、筛选与显示不同等问题。

已核对的控制消费者决定了本轮必须冻结的边界：

| 现有字段/入口 | 使用方式 | 本轮约束 |
|---|---|---|
| 注册原始 `error_message/error` | `registration.service._build_retry_info()` 匹配固定标记决定重跑资格 | 不用新中文摘要覆盖原文 |
| `summary.cause_code + outcome` | `bulk_retry_reconcile._ordinary_state()` 决定特定父任务收口 | 不回填新诊断原因到该旧字段 |
| Task `next_actions` | 页面及原生任务的可执行动作 | 保持原动作计算，不增加诊断门禁 |
| 认证 `StepResult.next_action` | 驱动决定下一认证动作 | 不与展示对象同名字段合并 |
| `remote_intent/remote_receipt/reconcile_required` | 原结算及恢复 | 不移动请求边界，不重解释旧回执 |
| 运行状态、checkpoint、租约与 fence | 调度及结算 | 原算法保留 |

`error_info.retryability/next_action` 是现有展示建议，已检查的重跑入口不据它们作门禁；真正使用的是其他对象中的字段。不得把新诊断变成新的重跑权威。

诊断变化允许新增观察事件、保存结构化证据和更正页面表达；不得改变请求参数、顺序、次数、超时、回退、自动重试、取消检查点、账号写入及邮箱释放。

## 3. 数据归属与处理路径

| 层 | 职责 | 不承担的职责 |
|---|---|---|
| 领域执行结果适配器 | 在原结果/异常边界给出具体原因、动作及事实 | 不为了诊断再请求远端 |
| 诊断规范化模块 | 校验证据关联、选定主原因、组织相关原因 | 不决定 success/failed、重跑或结算 |
| Run 存储 | 在原终态事务内保存规范诊断；校验版本及引用 | 不调用页面步骤图猜测事实 |
| 统一查询投影 | 当前 Run 选择、诊断读取、兼容输出 | 不在列表/详情分别分类 |
| 页面、筛选与报告 | 显示同一诊断，按同一字段查询 | 不从日志文本修正业务含义 |

`operation_runs.diagnostic` 是一次 Run 当前规范诊断的唯一权威。Task 不新增同样的 JSON；`result_summary/data` 不再复制规范诊断全文。事件保存证据，审计表保存修订历史，二者不是第二份当前诊断。

Task 读取沿用现有“有效活动 Run 优先，再按 run_no/id 最新”的选择规则，不能简单改为 last_run_id。详情中的每个 Run 使用自己的诊断，父任务引用具体子 Run。

## 4. 规范数据契约

### 4.1 顶层及原因对象

使用 JSON 可序列化结构，Python 用 TypedDict/纯函数约束；本轮不增加第三方依赖。所有公开 bigint ID 使用字符串，符合现有 TaskId 契约。

| 字段 | 类型/枚举 | 含义 |
|---|---|---|
| schema_version | int，首版 1 | 结构版本 |
| catalog_version | int，首版 1 | 原因目录版本 |
| origin | structured / legacy_adapter / correction | 诊断来源 |
| scope | 对象 | task_type、task_id、run_id、run_uuid、execution_id、attempt_id；复用已有身份，缺失为 null |
| basis | 对象 | source_token、terminal_status、execution_id、completed_at、evidence_tokens；检测旧版本或原来源更新后的失效 |
| primary | Issue 或 null | 导致本次未完成的主原因；整体成功但子步骤失败时可为 null，原因进入 issues |
| last_success | Location 或 null | 明确成功步骤；不自动当作失败位置 |
| last_observed_stage | string 或 null | 仅有进度时保留，不能据此断言失败 |
| actions | ActionFact 列表 | 各个实际动作的提交、响应、业务确认及本地保存事实 |
| related_causes | CauseRef 列表 | 历史尝试、子任务、前序已恢复错误或后续清理失败 |
| issues | Issue 摘要列表 | 多步骤或多项的次要原因，不改变执行状态 |
| aggregate | 对象或 null | observed_outcome、计数、原因分组及原有明细引用 |

Issue 字段：

```text
kind: error | blocked | control | diagnostic_gap
category: 原因目录类别
reason_code: 保留现有稳定细因，新增细因须登记
resolution: identified | coarse | missing | conflict
component: openai_auth | proxy_pool | email_butler | postgres | ...（登记值）
location: Location | null
evidence: {source, exception_type?, http_status?, upstream_code?, transport_kind?, country?, refs[]}
```

Location 字段为 `step_id/stage/operation/request_id/route_attempt_no/evidence_ref`，无法证实的字段为 null。`step_id` 使用业务步骤模板，例如 set_twofa；`stage` 使用现有原始阶段，例如 twofa；`operation` 表示本次实际动作，例如 twofa_candidate_check。动作名称登记在领域适配目录，不允许用任意错误原文当动作名。

EvidenceRef 保存 `kind=event|run_result|request`、已有 ID/UUID、同次执行身份以及必要摘要。引用已归档证据时可以保留 UUID 和摘要，不强制 FK 阻断事件分段归档。没有真实事件时 `event_id=null`；不能为使界面完整而虚构事件。

ActionFact 分别表达：

```text
operation / request_id / evidence_ref
submission: not_submitted | submitted | unobserved
response: received | not_received | unobserved | not_applicable
business_result: confirmed_success | confirmed_failure | unconfirmed | not_applicable
local_result: saved | save_failed | not_attempted | unobserved | not_applicable
```

以上各轴不得互推：收到 HTTP 不一定确认业务结果；传输失败不证明未发送；准备意图不证明实际提交；未提交的新动作不继承旧动作的 unknown。

CauseRef 指定 `relation=historical|child|recovered|cleanup`、目标 task/run/execution、reason_code、resolution、证据引用；目标身份不知道就保持 null，不按邮箱猜关联。子原因与父步骤分别保留。

### 4.2 一级原因目录

类别固定为：configuration（配置与依赖）、resource（资源获取）、transport（网络传输）、authentication（身份与权限）、account_state（账号业务状态）、remote_service（远端服务）、workflow（流程与页面）、local_runtime（本地程序与存储）、diagnostics（诊断记录缺失）、control（取消/中断等控制原因）。

类别表示故障性质，component 表示发生在哪个服务，避免“邮箱错误”同时指邮件等待、网络故障、鉴权失败。控制原因与业务故障在页面分组分开。

ReasonDefinition 具有 `reason_code/category/short_label/summary_template/specificity/allowed_operations`。保留已有稳定码，只有原码缺失或原码无法区分时新增；不全局换命名。迁移中的旧别名只定义一次映射。新代码缺目录映射在测试中失败；生产记录保留原码、异常类型与证据，展示明确的诊断缺口，不因此终止任务。

首批必须覆盖：internal.storage、MFA 请求超时、HTTP 限流、twofa_prior_activation_unconfirmed、task_failure_diagnostics_missing、diagnostic_evidence_conflict。上游支付码通过 provider 限定映射，不能把不同平台相同字符串强行合并。

“诊断记录缺失”只能说明证据缺口，不能表示业务根因已查明。收口指标分别统计分类覆盖率和具体原因证实率，禁止用大量 fallback 提高表面覆盖率。

### 4.3 截图场景的目标载荷

以下为合成例，编号不指向实际账号或任务：

```json
{
  "schema_version": 1,
  "catalog_version": 1,
  "origin": "structured",
  "scope": {"task_type": "twofa_setup", "task_id": "101", "run_id": "201", "run_uuid": "synthetic-run", "execution_id": "synthetic-execution", "attempt_id": null},
  "basis": {"source_token": null, "terminal_status": "attention_required", "execution_id": "synthetic-execution", "completed_at": null, "evidence_tokens": []},
  "primary": {
    "kind": "blocked", "category": "account_state",
    "reason_code": "twofa_prior_activation_unconfirmed", "resolution": "identified", "component": "openai_auth",
    "location": {"step_id": "set_twofa", "stage": "twofa", "operation": "twofa_candidate_check", "request_id": null, "route_attempt_no": null, "evidence_ref": {"kind": "run_result", "run_id": "201"}},
    "evidence": {"source": "structured", "refs": [{"kind": "run_result", "run_id": "201"}]}
  },
  "last_success": null,
  "last_observed_stage": "network",
  "actions": [{"operation": "mfa_activate", "request_id": null, "submission": "not_submitted", "response": "not_applicable", "business_result": "not_applicable", "local_result": "not_attempted", "evidence_ref": {"kind": "run_result", "run_id": "201"}}],
  "related_causes": [{"relation": "historical", "task_id": null, "run_id": null, "reason_code": "twofa_prior_activation_unconfirmed", "resolution": "coarse", "evidence_ref": {"kind": "run_result", "run_id": "201"}}],
  "issues": [], "aggregate": null
}
```

存储已有网络成功事件时填入 last_success；示例不编造该事件 ID。这是持久化前的合成示例，存储必须使用实际终态行填入 source_token、completed_at 及证据版本后才标为 ready。旧业务结果仍可为 attention_required / account_action_request_unknown，新诊断只说明“因旧状态停止，本次未提交”，不宣称已确认旧激活的远端根因。

### 4.4 证据裁决规则

1. 先校验 Run/execution/request/尝试归属，再比较原因精度；无关联不能拼成一条确定诊断。
2. 有效且 basis 未变化的已存规范诊断直接读取，不在 API 重新分类。
3. 当前未恢复失败的结构化细因、明确失败请求优先；属于同一动作的具体原因可细化泛码。
4. 明确失败事件可证明位置；已恢复失败、成功事件、其他线路尝试、父子任务事件不能误接。
5. 旧具体 cause_code/error_code 可以兼容；未知/泛码不能仅因“结构化”而压过具体证据。
6. 文本只用于历史缺证据兼容，标记 legacy_adapter；不能覆盖明确结构化原因，也不将匹配结果伪装成直接证据。
7. 同级冲突保留两条证据并标记 conflict，不用“最后出现”决定原因。只有进度时 stage=null，保留 last_observed_stage。

## 5. 模块与接口

采用以下职责拆分，不把新规则继续塞入现有巨大 errors.py：

| 新模块 | 职责 |
|---|---|
| core/operations/diagnostics/contracts.py | TypedDict、枚举、版本与受控序列化 |
| core/operations/diagnostics/catalog.py | 原因定义、别名、动作归属及标签 |
| core/operations/diagnostics/normalize.py | 关联验证、证据裁决、主次原因归并 |
| core/operations/diagnostics/legacy.py | 旧字段/文本转换；显式版本化的兼容入口 |
| core/operations/diagnostics/presentation.py | 展示 labels、兼容 error_info；不含策略 |
| core/operations/diagnostics/__init__.py | 固定公开纯函数门面 |
| core/storage/operations/diagnostics.py | 持久化、证据读取、CAS、更正审计 |

核心函数签名：

```python
def normalize_diagnostic(*, context: Mapping, observation: Mapping | None,
                         evidence: Sequence[Mapping], legacy: Mapping) -> dict: ...
def project_diagnostic(diagnostic: Mapping, *, catalog_version: int) -> dict: ...
def diagnostic_error_info(diagnostic: Mapping, *, legacy_policy: Mapping) -> dict: ...

# 只在已有数据库事务中调用；不是第二套提交事务。
def write_terminal_diagnostic_cur(cur, *, run: Mapping,
                                 observation: Mapping | None, legacy: Mapping) -> dict: ...
def apply_diagnostic_correction_cur(cur, *, proposal: Mapping, change_key: str) -> dict: ...
def diagnostic_basis_sql(*, run_alias: str, source_alias: str | None) -> str: ...
def diagnostic_validity_sql(*, run_alias: str, source_alias: str | None) -> str: ...
```

context 必含 scope 和原终态；evidence 是经过存储归属校验的记录；legacy 仅含明确列出的错误/阶段/相关摘要白名单，不传整份账号或配置。纯函数不得导入 storage、webui 或调用网络。签名中的省略号仅表示接口，不是已存在实现。

### 5.1 结果和事件传递

OperationResult 在原四个位置参数后新增可选 `diagnostic` 字段；构造器增加仅关键字 `diagnostic=`。原调用保持兼容。字典结果在顶层使用 diagnostic，`as_dict/_coerce_operation_result/finish` 必须透传。

diagnostic 作为 terminal transition 的独立 payload 字段进入现有结算意图，不合并入供控制逻辑扫描的 result_summary。seal_intent 前使用专用确定性序列化：只接受 JSON 基本类型、有限数值、最大嵌套 12 层、规范载荷最大 64 KiB；循环引用、NaN、非法类型转为固定的诊断缺口，保留原业务字段。此限制只限制诊断摘要，完整证据仍由已有日志/明细承载。首次冻结后重试复用同一个 payload，不重建观察、时间、UUID 或证据。

terminal 存储先按原规则 UPDATE ... RETURNING 得到实际终态行，再在同一 fence/事务中规范化并写 Run diagnostic；basis 必须取返回的实际状态、execution、completed_at，不取进入事务前的 running 行。结算回执保存经过专用序列化的原 diagnostic 快照及 revision；它是不可变历史回执，不是当前诊断权威。之后更正 Run diagnostic 不改变原回执。完整透传覆盖 settlements.submit_intent→finish_run→actual_result 白名单→OperationHandlerContext._last_result；不得经过通用深度 5 scrub 再截断诊断。正常重放返回原快照，不重新规范化或增加 revision。

legacy worker 暂时通过结果适配器携带 observation，投影到 operation Run 后规范化；不在原表引入第二份权威诊断。多步骤用列表 `step_diagnostics=[{step, diagnostic}]` 传递，避免 password 键被旧通用脱敏视为凭据而删除；终态归并后不重复持久化整份载荷。

新增观察入口 `record_account_setup_observation()`，仅在现有事件位置记录诊断；原 task_id>0 路径保留原行为，原生 task_id=0 绑定当前 Run。它不调用 report_stage 的额外取消检查，不调用 checkpoint、remote_request_*、finish。新增观察使用专门的“仅插入事件/日志”路径，不能直接复用 append_runtime_event 或普通 reporter：后者仍会改 heartbeat_at、task.updated_at 或日志当前阶段。新增观察不得改变这些字段；旧步骤图的 activity/current/failure 推断全部排除 diagnostic.observation。新诊断消费者可按明确引用读取它。

新增观察或载荷转换失败只记录具体诊断缺陷，不改变原业务返回/异常。原终态数据库事务失败仍按原结算处理，不能以“诊断不影响业务”为由吞掉终态写入失败。

注册外围不得为诊断额外调用 report_job_progress，该函数会推进 checkpoint。只扩展已有结果/事件的诊断内容或调用无推进作用的观察接口。

## 6. 存储、版本与兼容

### 6.1 增量 schema

在 operation_runs 增加：

```sql
diagnostic JSONB NULL,
diagnostic_revision BIGINT NOT NULL DEFAULT 0,
diagnostic_updated_at TIMESTAMPTZ NULL
```

NULL 表示未规范化；有规范诊断但没有主错误使用 primary=null。空对象不表示“成功”。初次终态写入 revision=1，同一结算意图重放不重复递增；诊断更正时递增。

第三批为 primary.reason_code、primary.category、primary.location.step_id 增加三个窄 B-tree 表达式索引，附 task_id/run_no/id，条件 diagnostic IS NOT NULL；不默认建全 JSON GIN。索引由发布迁移单独建立并核验有效性，不能把并发索引创建塞进 schema 初始化事务。

schema 版本使用实施时当前版本的下一个版本，保留此前迁移标记。迁移先于功能读写部署，接口请求不能自行迁移。nullable 加列与数据规范化分离，禁止启动时扫描全部历史。

### 6.2 旧路径如何退场

分两个明确交付点，避免为了消除旧代码而改变业务：

- **兼容接入版本：** 增加规范诊断并作为新展示权威；旧 error_code/error_message/summary.cause_code/回执/状态仍由原路径生成，旧错误 failure_stage 可以存在，但新读模型不采信已证伪的推断。测试对比诊断接入前后的控制输出与调用轨迹。
- **共同基础收口版本：** 在上述快照保护下，分离旧控制结果计算和纯诊断计算；移除 finish_run 对 build_progress_snapshot 的反向依赖。保留原错误正文、生产端 cause_code、原终态/回执/动作，以及控制消费者核对的派生错误字段。新增局部 `legacy_terminal_error_fields(error, task_type, status, summary, stage_context)` 维持这些旧输出，stage_context 来自原已保存字段和明确限定的兼容上下文；它不能调用或复制完整步骤图。先对现有代表性终态样本做旧/新差分，派生码不一致且未证明无控制影响时该样本不切换。该函数只服务旧契约，不能覆盖新 diagnostic。规范诊断只读取直接引用的有限证据，不扫描所有事件猜最后失败。

共同基础的验收包含第二个交付点，不能只完成双写就声称架构收口。新 diagnostic 绝不回填注册错误正文或父任务使用的 cause_code；无证据的旧定位保留原始值用于审计，不再对外称为确定失败。

### 6.3 防止投影重刷覆盖

原生终态与诊断原子提交。兼容来源的普通 UPSERT 不覆盖有效 diagnostic；第一次从来源生成时使用 NULL/revision=0 条件。来源更新导致 basis 变化时，显式诊断更新路径核验新的来源摘要并递增版本，不能盲目以旧字符串覆盖较新证据。

basis.source_token 由数据库统一表达式生成：对 `jsonb_build_array` 中的来源身份、execution、有效状态/完成时间、错误码/有效原文、受控相关摘要和必要旧失败字段执行内置 md5。此 token 仅用于变化检测，不是安全认证；不依赖 pgcrypto，也不在 Python 复刻 PostgreSQL JSON 文本序列化。有效来源表达式复用当前 registration/account_action overlay，不能只比较可能尚未同步的 operation Run 列。原摘要只选诊断需要的字段，不散列凭据和全量 data。

同一个 `diagnostic_validity_sql` 供列表、详情、计数、分面和精确原因筛选使用：scope 与当前 Run/execution 一致，source_token 相等，选用的主证据 token 相等。主证据最多 4 个直接事件引用，按事件主键及 Run 归属关联，不扫描整段事件历史；事件 token 覆盖诊断实际采用的全部输入，包括 UUID、类型、阶段、关联身份、受控 detail，以及适配器采用的 message/error_code。每类适配器登记固定输入投影，规范化和有效性校验共用；仅更新采用的事件正文也必须令旧诊断失效。分段归档将这些主证据留到整个 Task 最后一个归档段，与 Run 一起核验后删除，不额外延长任务保留期。此保留能力必须在 P05 开启证据有效性校验前交付，不能延至历史更正阶段。正常查询不读取归档文件；旧程序提前删除证据则在新版本恢复后明确记 stale。子任务历史引用是捕获时的原因摘要及 revision，不要求等于子任务今天的最新原因。

任何不匹配在 SQL 中计为 stale，不能命中确定原因筛选；API直接使用SQL返回的状态，不能分页后另判。查询需要的 source/evidence token 都是窄投影，详情再按需读取完整证据。P14 用直接相关的查询和索引回归验证；按用户最新要求不开展 50 万级造数基准。

注册诊断更新使用专门窄入口，只更新 operation Run diagnostic；不能调用 sync_registration_job 作为“诊断重刷”，该入口会改状态和动作。已存在的专项诊断更正工具也不能直接放宽为任意改写原原因。

### 6.4 回滚

回滚程序不删除新列或审计表。旧版本新建 Run 留 diagnostic=NULL；旧程序本身不具备新诊断界面。恢复新版本读取时，如旧程序已改变对应来源或证据，统一 basis 校验显示 stale，提供原文但不继续显示过期的确定原因，再通过有记录的规范化更新恢复。

索引与新增列不影响旧程序显式列 UPDATE。要验证旧版 UPSERT/归档工具不会覆盖或丢失新列；不以“新增字段一般兼容”代替测试。

## 7. 统一 API、页面与筛选

OperationTask/OperationRun 增加 `diagnostic`、`diagnostic_revision`、`diagnostic_state=ready|legacy|stale`。API 从当前 Run 投影；failure_stage/error_info 为同一诊断的兼容展示别名，不另做分类。原始 error_message 保留，详情将其标为原始记录。

error_info 中历史策略建议只从旧策略结果复制，新的 project_diagnostic 不生成 retryability/next_action。前端动作仍从 next_actions 等原入口取得。

progress 构建步骤图保留现有过程事件，但 failure 摘要读取同一 diagnostic；新增观察不强行改 success 事件。缓存键增加 diagnostic_revision、basis 与目录版本，历史更正无需伪造执行事件来刷新缓存。

列表显示约定：

- 执行中显示当前步骤；未完成且有定位显示“停止于/失败于业务步骤 · 动作”；只有进度时显示“失败位置未记录”，详情显示最后观测进度。
- 结果单元格首先显示具体原因，其次显示一级类别和结果确认标记；“结果待确认”不能覆盖已知原因。
- 详情区展示位置、主原因、当前动作事实、历史/子任务关联和原始证据；先给中文摘要，技术细节展开查看。
- 例：步骤“2FA · 检查已有激活状态”；原因“历史激活未确认”；附注“本次未提交新配置”。

新增独立查询参数 `failure_step`、`reason_category`、`reason_code`、`diagnostic_state`；原 stage 参数保留原语义，页面筛选明确区分当前步骤和失败步骤。分页、计数及分面使用同一 SQL 当前 Run 选择与诊断字段。

查询必须先确定当前 Run 再判断原因；利用索引先找候选 Task 时，也必须重新按全部 Runs 选当前 Run并复核，避免旧失败命中新一轮成功任务。

关键词检索保留原文，并由原因目录把可见中文标签解析成有限 reason_code 集合参与 SQL 条件；不在 Python 分页后过滤，不在前端再猜分类。基础筛选按当前 Run 主原因；批量/父子多原因通过原因分组明细查看，不把“任意子项失败”伪装为主原因筛选。

旧记录未规范化期间，默认列表仍完整显示，diagnostic_state=legacy；可以只读兼容展示，但精确新原因筛选必须返回覆盖说明及未规范化数量。正式启用全范围原因筛选前，完成第四批的低风险规范化覆盖。不得静默遗漏旧记录并声称筛选完整。

## 8. 第二批领域接入矩阵

| 子批 | 类型（数量） | 实施映射与交付 |
|---|---|---|
| 2A | twofa_retry、account_setup_retry、password_setup、password_change、password_reset_required、twofa_setup、twofa_change、email_change（8） | pending 2FA 增主原因及历史关联；保留本次未提交；修正 0 ID 观察丢失；完整透传协议/浏览器原因；所有 setup 步骤统一聚合；换绑和密码在原 catch/return 记录明确证据；登录后重置分别记录前置密码验证与新密码提交。 |
| 2B | live_check、token_refresh、plan_check、deactivation_mail、account_inspection、account_inspection_batch、account_inspection_item（7） | 认证 cause/diagnostics→primary/evidence；逐国 code/summary→issues；自动刷新→related_causes；巡检保留 AT 与套餐独立成果；修正批量 code/error_code 错配。 |
| 2C | codex_retry、codex_token_refresh、c2a_scan、c2a_session_reimport、sub2api_scan、sub2api_sync、sub2api_manual_upload（7） | 授权动作、回调、凭证写回/读回分开；扫描、修复提交和修复结果分开；替换只保存少数原因的诊断白名单为目录控制；远端已有确认事实沿用。 |
| 2D | extract_link、sales_sync（2） | failure_code 按 provider 映射；补 payment/plus/aftercare/remote_sync 模板和观察；支付与到账分开；销售首个写错误与后续回读错误同时保留。 |
| 2E | account_completion、team_probe、team_sync、team_reverify、team_join_request、team_join、team_invite、team_accept、team_member_roles、team_member_leave、team_outbox_drain、bulk_mutation、bulk_terminate、task_terminate_bulk（14） | 先叶子后父任务；child task/run 原因引用；unknown 提前返回前透传诊断；顶层聚合计数、原因组和分页明细引用，不复制海量 items。 |
| 2F | registration、registration_resume、sentinel_maintenance_check（3） | 原 job/RegistrationRun/Attempt 诊断适配到 operation Run；各驱动及 CLI 外围同口径；窄更新不改注册资格、检查点或执行行为；维护预检/资源检查分别归因。 |

必须覆盖：原生单项、批量、legacy worker、自动/定时触发、巡检内联、账号补全首次及依赖续接、CLI/standalone、各实际浏览器/协议驱动；提链各平台/三模式/native 与 XXSYUN；销售 list/sync/archive_only。

2A 试点保留原 pending 返回及原 remote_request_started，不擅自清候选密钥或增加激活探测。2B 巡检当前 AT 成功而套餐失败仍 success，首轮保留，issues 展示套餐失败。2E Team 全失败但旧状态 partial_success 的问题，用 aggregate.observed_outcome=all_failed 如实补充，不在诊断提交中改持久状态。

聚合摘要最多保留 20 个原因组、每组最多 5 个样本引用；完整逐项结果沿原明细分页获取。此限制只影响摘要，不丢失原始原因记录。41 类型的实际入口和公共“生产端→存储→API→标签/筛选”链路须有可追溯覆盖；两类旧模板仅保留历史消费入口。具体证据见[类型覆盖矩阵](../../architecture/task-diagnostics-coverage.md)，公共链路通过不等于每类均执行过真实业务或浏览器验收。

## 9. 历史规范化与更正

第四批分为 4A 只读清单、4B 规范化物化、4C 有证据更正。4A 在共同契约确定后即可运行；4B 是第三批全范围原因筛选上线的前置；4C 不能凭新文本规则重新猜全历史。

增加 `operation_diagnostic_revisions`：id、change_key 唯一、batch_key、run_id 可空 FK ON DELETE SET NULL、run_uuid/task_uuid 快照、from_revision/to_revision、before/after diagnostic、basis/evidence 指纹、修订理由、规则版本、created_at；约束 `(run_uuid,to_revision)` 唯一。原始错误、业务状态和事件不改。

规则分三类：有明确证据可更正；只撤销成功事件误归因，位置改 null；诊断不足，保留缺口。命中截图已知分支必须同时具备对应原因/原文和 mutation_submitted=false 等明确事实，不能仅凭 network 标签套用。

使用现有 bulk_mutation 执行框架登记 `task_diagnostic_correct` 操作，不新增长期 worker。预览接口只读产生 manifest（Run 身份、版本、源指纹、原值、新值、证据、规则版本）；执行接口只接受有效 manifest 并重新核验，按每块至多 100 Run 提交。同一更正可幂等恢复；重启沿现有命令分块回执继续。

仓储仅锁目标 Run，不为诊断变更写 Task；比较 run_uuid、terminal 状态、execution、source_token、diagnostic_revision 和 manifest 前值，并重新核验主证据 token。冲突跳过并报告，不覆盖同时重跑或重刷的数据。新诊断更新与审计 INSERT 同事务；change_key 重复返回原回执。撤销也是新增修订，只有当前 revision 仍等于目标更正后的 revision 才能应用，不能覆盖后续人工/自动修订。

维护工具如需提供 CLI，只调用现役授权 API，不设置 TURB_ALLOW_PRODUCTION_DB=1 直连生产。两端分别预览、执行、核验。

归档将 Run diagnostic 和对应 revisions 一起保存并回读核验，再按现有流程删除；修改 history 的 _sections/_SECTIONS、Piece.expected、_check 和 commit 及读取版本。Run 的 diagnostic_revision、修订集合最大 revision/计数必须进入删除前校验；归档期间新增修订使本次删除 CAS 失败，不能遗漏或删除新修订。部分事件归档不删除诊断修订，并暂留每 Run 最多 4 条主证据；最后一段包含这些事件及全部 Run/诊断修订，不能因保留规则使清理永久循环。主证据保留及 Run 诊断归档随 P05 上线，审计归档及修订集合删除校验必须在 P15 首次写入修订前完成；P16 仅增加具体更正规则与撤销能力。旧版回滚清理通过 FK SET NULL 保留修订身份，重新升级后只清理已有确认归档的孤立修订，不直接级联丢弃证据。

## 10. 验证策略

纯函数测试：成功事件不当失败、旧进度不推根因、明确码不被正文覆盖、MFA 跨类型一致、HTTP 429 标签、冲突不拼接、已恢复/跨尝试证据不误用、目录全覆盖。

隔离存储测试：终态与诊断原子性、相同结算重放、fence 拒绝过期写入、当前 Run 选择、注册重刷保真、列表/详情/分面一致、版本 CAS、幂等、回滚后重升级、软删除及分段归档。全部继承 PostgresTestCase 并通过 tools/test_isolated.py 指向非生产库；不得 public schema，不增加项目 PostgreSQL。

行为对照测试：新增诊断前后原 status、error_code、error_message、summary.cause_code、next_actions、receipt/intent、账号写入、请求轨迹、fallback 次数、取消检查次数、租约释放一致；诊断观察失败不改变业务返回。注册 retry_info、普通重跑选择、父任务收口输出均保持一致。

页面验收：截图场景、注册列表/详情、逐国错误、支付成功未到账、父子多失败、大 bigint ID；操作按钮能力不变。测试针对每个小交付，schema/query 改动扩大到受影响契约、分页筛选和查询计划；不专门构造 50 万级任务数据，也不反复运行无关注册全流程。

## 11. 发布与实施边界

按共同基础、2A 试点、其余域、小范围 UI、历史规范化、全范围 UI 与历史更正逐次发布。每次记录已接入类型和 legacy/stale 数量，不能把“有统一结构”说成“全部根因已修复”。

存储实现使用隔离工作区/测试 schema；当前其他会话修改保留。合并前 review，按当次授权提交/推送/部署；前端本地 build 并提交产物，Oracle 不跑 npm。发布统一使用 tools/deploy.py，两端独立；先读活跃任务和资源，按现有排空顺序切换双进程；验证 SHA、PID、工作目录、端口、健康接口和启动日志。

下列变更独立于本方案实施项：移动真实远端 intent 边界、清除/恢复旧 2FA 候选、改变 unknown 结算、改变自动重试/换线/探测次数、改变 Team/巡检持久终态、改变父子续接条件、改变注册主流程。需要具体行为方案和相应授权，不能借诊断重构实施。

本方案已经用户确认实施；各阶段完成情况和验证证据随实施计划及最终验收记录更新。
