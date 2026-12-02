# 统一任务诊断实施计划

> 执行代理：实施时使用 superpowers:subagent-driven-development 或 superpowers:executing-plans，按独立任务完成实现、验证和 review。用户已确认按计划全部实施；复选框随独立评审及验证结果更新。

**目标：** 让 41 个任务类型的步骤、原因、执行事实、页面及筛选使用同一份规范诊断（含合入 main 的 `password_reset_required`）。

**架构：** Run 新增独立 diagnostic JSONB；领域适配器在既有边界提供证据；纯函数统一规范化；列表、详情、进度和筛选共用读取。旧业务控制字段保持原义，历史规范化与更正单独执行。

**技术栈：** Python 现有任务/存储模块、PostgreSQL JSONB、Flask、Vue 3/TypeScript、unittest/pytest/Vitest；不新增第三方依赖。

**设计依据：** [统一任务诊断实施设计](../specs/2026-12-02-task-diagnostics-design.md)。执行前同时阅读设计、当前 AGENTS.md 及受影响源码。

## 全局约束

- 不为常规开发或验收专门构造 50 万级任务数据，不执行这类大规模造数基准，也不将其作为交付门槛。优先使用现有数据和与改动直接相关的回归测试；只有用户明确要求时才开展大规模造数或压测。

- 不允许执行 rm -r 或 rm -rf；保留其他会话及用户修改。
- 注册步骤、参数、顺序、页面操作、分支、超时、重试和状态流转受保护。
- 旧 status、错误正文、cause_code、next_actions、远端回执、结算及重跑资格保持原义；诊断不生成新门禁。
- 存储改动使用独立工作区和独立非生产数据库/schema；不得 public schema 或绕过生产保护。
- 文案和新注释使用中文。敏感原文留在已有私有证据位置，规范诊断保留排障必要结构化字段与引用。
- review 后按当次授权提交、推送、部署；本轮文档不是发布授权。涉及 UI 时本地 build、提交产物、部署后真实浏览器验收。
- 每个任务先写能反映真实矛盾的失败用例，再实现和验证；每个可独立验收任务单独 review。不要把“所有旧测试通过”当作失真已修正。

## 执行顺序与并行边界

```text
P01 → P02 → P03 → P04 → P05 → P06（共同基础完成）
                              ↓
                         P07 → P08（2A试点）
                              ↓
                   P09 / P10 / P11 / P13 可分域并行
                              ↓
                         P12（父子聚合）

P14（页面与筛选）在P06后开发，按已接入类型验收
P15（历史规范化）在P06后做只读准备，规范化写入依赖对应类型规则
P14全范围上线须经过P15覆盖核验 → P16历史更正 → P17最终验收
```

共同诊断、schema、query_service 由单一任务串行改动，领域代理不能各自复制目录或扩展另一个诊断模型。其他组需要新原因时提交到同一 catalog 再接入。

## P01：建立原因目录和规范契约

**文件：** 新增 core/operations/diagnostics/{contracts,catalog,__init__}.py；新增 tests/operations/test_diagnostic_contracts.py、test_diagnostic_catalog.py；现有 core/operations/error_labels.py 仅作为迁移输入，不先重写。

**接口：** 定义设计中的 TaskDiagnostic、Issue、Location、ActionFact、CauseRef；`get_reason(reason_code)` 返回 ReasonDefinition；`validate_observation(observation)` 只校验/复制受控结构，不接数据库。catalog 导出 DIAGNOSTIC_ADAPTERS（仅诊断适配登记表，不是执行器注册表），逐批登记类型与诊断适配函数。

- [x] 建立旧原因映射清单，区分明确细因、泛码、控制原因、诊断缺口；登记 twofa_prior_activation_unconfirmed。
- [x] 添加测试并确认在未实现模块时失败：

```python
def test_known_reason_has_stable_category_and_label():
    reason = get_reason('internal.storage')
    assert reason.category == 'local_runtime'
    assert reason.short_label == '数据存储异常'

def test_diagnostic_does_not_define_execution_policy():
    assert {'retryability', 'next_action', 'can_retry'}.isdisjoint(TaskDiagnostic.__annotations__)
```

- [x] 实现契约和唯一原因目录；前端短语从该目录生成，兼容别名不复制成第二份原因。
- [x] 运行 `.venv/bin/python -m unittest tests.operations.test_diagnostic_contracts tests.operations.test_diagnostic_catalog -v`；要求目录唯一、全部已接入原因有中文标签、未知码保留原码及诊断缺口。
- [x] review 范围与命名；提交单元建议：`feat: 定义统一任务诊断契约与原因目录`。

## P02：实现纯诊断规范化与旧数据适配

**文件：** 新增 diagnostics/{normalize,legacy,presentation}.py；新增 tests/operations/test_diagnostic_normalization.py、test_diagnostic_legacy.py；复用 test_task_errors.py 中的最小失真样例，不修改旧控制分类输出。

**接口：** `normalize_diagnostic(context, observation, evidence, legacy)` 均为仅关键字参数，返回设计中的 dict；`project_diagnostic` 产生 labels；`diagnostic_error_info` 只复制 legacy_policy 的恢复建议，不新计算策略。

- [x] 用合成数据复现成功网络事件误归因、MFA 跨类型阶段冲突、明确存储码被正文覆盖、空正文丢码、HTTP429短标签退化。
- [x] 固定代表性测试输入：

```python
def test_success_event_cannot_prove_failure():
    context = {'task_type': 'twofa_setup', 'task_id': '1', 'run_id': '2',
               'run_uuid': 'test-run', 'execution_id': 'test-exec', 'status': 'failed'}
    result = normalize_diagnostic(
        context=context, observation=None,
        evidence=[{'id': '3', 'run_id': '2', 'execution_id': 'test-exec',
                   'stage': 'network', 'event_type': 'stage.success',
                   'detail': {'step_state': 'success'}}],
        legacy={'error_message': '未记录具体原因', 'progress_stage': 'network'})
    assert result['primary']['location'] is None
    assert result['last_observed_stage'] == 'network'
    assert result['primary']['resolution'] == 'missing'
```

- [x] 实现“先关联再裁决”，旧 inferred 不覆盖直接证据；失败后恢复、跨 Run/request、两个冲突原因分别测试。输入 dict 不得被原地修改。
- [x] 测试同一结构化 internal.storage 加入 OpenAI 正文仍不变；MFA timeout 在不同类型下保留相同动作；目录生成的限流标签有明确映射。
- [x] 运行新增四个纯测试模块及现有 test_task_errors/test_task_error_labels；review 后形成独立提交。

## P03：为 Run 增加存储字段及终态写入

**文件：** 修改 core/storage/operations/schema.py、runtime.py；新增 core/storage/operations/diagnostics.py、tests/storage/test_operation_diagnostics.py。

**接口：** `write_terminal_diagnostic_cur(cur, run, observation, legacy)` 在原事务中完成引用核验、规范化和版本写入；不打开第二个连接。SQL 关系表名始终经现有 _common schema helper 生成。

- [x] 新增 diagnostic、diagnostic_revision、diagnostic_updated_at；schema 版本使用当前下一版本，保留旧迁移记录。
- [x] 在继承 PostgresTestCase 的测试里通过现有工厂创建 Run；断言未接入为 NULL、终态首次为 revision=1、相同结算重放不递增、事务回滚不留半份诊断。
- [x] 将写入接到现有 terminal 事务和 execution fence；先原终态 UPDATE RETURNING，再用实际状态/完成时间填 basis，全部同事务；保存原因时不覆盖旧 control 字段。
- [x] 加入持久化往返关键断言：

```python
assert stored['diagnostic']['primary']['reason_code'] == 'twofa_prior_activation_unconfirmed'
assert stored['diagnostic']['actions'][0]['submission'] == 'not_submitted'
for name in ('status', 'error_code', 'error_message'):
    assert stored[name] == baseline[name]
assert stored['result_summary']['cause_code'] == baseline['result_summary']['cause_code']
```

- [x] 使用隔离测试入口运行新增存储测试和 tests/operations/test_operation_runtime_store.py；确认未 skip；review schema 升级/旧版本兼容。

## P04：贯通 OperationResult、结算和观察通道

**文件：** core/operations/task_gateway.py、runtime.py；core/storage/operations/settlements.py；必要的终态意图序列化入口；新增 tests/operations/test_diagnostic_gateway.py；扩展 test_settlement_gateway.py、test_task_observation_store.py。

**接口：** OperationResult 新增末尾可选 diagnostic；构造器/finish 增仅关键字参数；terminal payload 独立携带诊断。`record_account_setup_observation` 只记录观察，不调用控制检查点。

- [x] 验证旧四位置参数、映射式返回、显式 context.finish 三类入口行为相同；序列化重放保留诊断及原业务回执。
- [x] 在 seal_intent 之前实现确定性、有限数值、深度 12、64 KiB 的专用 JSON 序列化；诊断不放进旧 summary 中供策略扫描。NaN、循环引用、非法类型降级成固定诊断缺口，业务字段不变；冻结后复用原 payload，不生成新时间/UUID。
- [x] 扩展 submit_intent→finish_run→actual_result 白名单→gateway._last_result 全链路，回执保存当次诊断快照和 revision，绕过通用深度 5 scrub 对该已校验对象的再次截断。测试终态→更正→原回执重放，仍返回原诊断及原业务快照。
- [x] 观察通道测试必须包含：

```python
checks_before = cancellation_check.call_count
record_account_setup_observation(task_id=0, stage='twofa', message='检查已有激活状态',
                                 diagnostic=observation)
assert cancellation_check.call_count == checks_before
assert remote_request.call_count == 0
assert finish.call_count == 0
assert run_after['heartbeat_at'] == run_before['heartbeat_at']
assert task_after['updated_at'] == task_before['updated_at']
assert log_stage_after == log_stage_before
```

- [x] 新 observation 走仅插入事件/日志的专门入口，不复用会更新心跳/当前阶段的普通 reporter；activity/current/failure 旧推断完全忽略此类事件。注入观察写失败，验证原结果、原异常类型与业务调用轨迹不变；原终态存储失败仍进入原结算恢复。运行直接相关 gateway/observation/settlement 测试并 review。

## P05：统一 Run 查询投影及缓存

**文件：** core/storage/operations/{store,common,projection,history}.py；core/operations/{query_service,progress,presentation}.py；contracts/task-center.openapi.json；新增 tests/operations/test_diagnostic_read_model.py；扩展相关归档测试。

**接口：** API 增 diagnostic/revision/state；`_apply_current_run_projection` 仅从已有当前 Run 选择结果投影。progress.failure 和 error_info 使用同一 project_diagnostic。

- [x] 增列表 Run 的规范诊断列及必要旧字段路径，避免读取整份私有 data；不改“活动优先”的当前 Run 选择。
- [x] 为注册兼容来源增加窄诊断更新入口，普通 UPSERT 不覆盖有效规范诊断；不调用全量 sync_registration_job 做诊断重刷。
- [x] 在开启证据有效性校验前交付主证据保留及 Run 诊断归档：部分归档暂留每 Run 最多 4 条主证据至 Task 最后一段，最终段与 Run 一起核验、归档和删除；Run diagnostic_revision 参与删除前校验。测试中间清理不使诊断失效，最后一段仍能完成清理。
- [x] 实现同一 diagnostic_basis_sql/diagnostic_validity_sql，窄读取有效源字段和至多 4 个主证据；source_token 由数据库内置 md5(jsonb_build_array(...)::text) 计算，不在 Python 复刻。每类适配器登记采用的事件输入投影，token 包含已采用的正文、错误码、关联身份等全部输入；新增仅修改事件正文就变 stale 的用例。stale 不命中确定原因筛选，分页/计数/分面和 API 使用同一判定。
- [x] 统一列表/详情/progress 中的主原因、阶段和版本，缓存键增加 diagnostic_revision/source basis/catalog version。测试来源 overlay 在尚未重刷 operation Run 时变化也能识别失效。
- [x] 验证当前 Run 场景：

```python
assert listing['diagnostic'] == detail_current['diagnostic']
assert progress['failure']['reason_code'] == listing['diagnostic']['primary']['reason_code']
assert selected_active['id'] != old_failed_run['id']
assert old_failed_run['diagnostic']['primary']['reason_code'] not in current_filter_hits
```

- [x] 运行新增 read-model、现有注册诊断/进度/API 测试；确认旧客户端字段仍可读，查询不写库，后端结构改动的前端类型同步生成并检查。

## P06：切断展示反写与控制兼容收口

**文件：** core/storage/operations/runtime.py、common.py；core/operations/progress.py；新增 tests/operations/test_diagnostic_behavior_compatibility.py。

**接口：** finish_run 的规范诊断仅从显式结果和经验证引用生成；旧控制兼容计算隔离，不再调用 build_progress_snapshot 来产生持久事实。

- [x] 在改动前保存合成业务对照样本，包含 request_unknown、密码页特殊父收口、注册固定错误文本及普通任务重跑。
- [x] 提取局部 legacy_terminal_error_fields(error, task_type, status, summary, stage_context)，保留有控制意义的旧输出并对样本做差分；不调用或复制整个步骤图。然后删除 terminal 对展示快照的依赖。派生旧码变化未证明无控制影响时不得切换对应样本路径；不以新 reason_code 或中文摘要回填旧控制字段。
- [x] 加入行为不变测试：

```python
assert with_diagnostic['next_actions'] == baseline['next_actions']
assert with_diagnostic['result_summary']['outcome'] == baseline['result_summary']['outcome']
assert retry_info_with_diagnostic == retry_info_baseline
assert parent_state_with_diagnostic == parent_state_baseline
assert business_calls_with_diagnostic == business_calls_baseline
```

- [x] 检查 storage runtime 不再导入 build_progress_snapshot；仅对新诊断，成功事件不能进入 failure 位置。旧错误原文/原因不能因重构被改写。
- [x] 对上述控制消费者运行聚焦测试；共同基础单独 review。P01–P06 均通过后才声称“第一批完成”。

## P07：2FA pending 及原生观察试点

**文件：** core/codex/retry_service.py；core/accounts/{setup_execution,operation_results}.py；tests/accounts/test_account_twofa_direct.py、test_account_action_twofa_route.py、test_account_setup_step_results.py；新增 test_twofa_diagnostic_contract.py。

- [x] 原 pending 分支增加 twofa_prior_activation_unconfirmed 诊断，定位 set_twofa/twofa/twofa_candidate_check；原 return、旧码、remote_receipt_state 全部保留。
- [x] 用四种候选/正式密钥组合验证本次提交事实；核心断言：

```python
assert result['mutation_submitted'] is False
assert result['remote_receipt_state'] == baseline['remote_receipt_state']
assert result['diagnostic']['actions'][0]['submission'] == 'not_submitted'
assert enroll.call_count == 0
assert browser.call_count == 0
```

- [x] 将原生 0 ID 丢失的观察绑定当前 Run，正 ID 保持原路径；新增观察不能改变取消检查次数；CLI 无上下文不新建任务。
- [x] 加入生产→序列化→存储→API 往返，断言 network 仍成功且失败位置不引用该成功事件。运行上述相关测试并 review。

## P08：2A 异常和多步骤完整接入

**文件：** core/codex/retry_service.py；core/accounts/operation_results.py、completion_execution.py；core/accounts/password_setup/{service,reset}.py；core/accounts/email_change/service.py；必要的已有注册后处理 catch。

- [x] 保留协议异常已有 code/operation/HTTP/异常类型；浏览器包装附安全诊断属性，原异常类型、字符串和回退规则不变。
- [x] 协议失败后浏览器成功标记 related_causes.recovered；双失败保留两条原因，最终主原因绑定实际终止动作。
- [x] 所有 setup 步骤统一汇集 step_diagnostics；unknown 提前返回前透传诊断，不移动原提前返回。
- [x] 换绑 OTP/verify 拒绝/verify 超时/本地写回失败、改密已确认但收尾失败分别加入用例；同时断言旧请求与账号更新轨迹相同。
- [x] 验证 password 命名的步骤不会被旧 scrub 丢掉：

```python
assert readback['diagnostic']['issues'][0]['location']['step_id'] == 'set_password'
assert after_calls == before_calls
assert after_result['status'] == before_result['status']
```

- [x] 运行 test_account_setup_step_results、test_email_change_reporting、test_password_reset_receipt、test_completion_execution_boundaries 和新契约测试；注册只检查外围适配，禁止新增 report_job_progress。

## P09：2B 查活、套餐和巡检

**文件：** core/accounts/liveness/service.py、plans/{errors,service,at_recovery}.py、inspection/service.py、deactivation/mail_scan.py；core/bulk_operations/results.py。

- [x] 先修逐国 code/error_code 无损映射，再接认证细因与内联消费者；登记单国、多国、自动刷新及后台入口。
- [x] 把原 country code/summary 映射为 issues 与证据，保持旧计数；加入测试：

```python
assert country_issue['reason_code'] == 'network_dns_failed'
assert country_issue['evidence']['country'] == 'US'
assert bulk_country_issue['reason_code'] == country_issue['reason_code']
assert inspection_result['status'] == baseline_inspection_status
```

- [x] 巡检 AT 成功而套餐失败保留原 success，issues 展示套餐原因；未发现停用邮件不当扫描失败。
- [x] 运行 tests/accounts/test_plan_failure_causes.py、tests/bulk/test_result_presentation.py、tests/operations/test_plan_failure_read_projection.py、tests/accounts/test_account_inspection.py、test_deactivation_mail_reporting.py；逐入口 review，不改恢复/重试条件。

## P10：2C Codex 与同步

**文件：** core/codex/{operation_service,token_refresh_service,oauth,retry_service}.py、core/codex/roxy/oauth.py；core/integrations/{c2a,sub2api}/。

- [x] 先接已有结构化同步结果作为适配样板，再接 Token 刷新、OAuth、扫描修复关联。
- [x] 原 cause 白名单裁剪只从诊断侧修补，保留原结果控制字段；凭证保存/读回、远端上传分别进入 actions。
- [x] 覆盖 durable 与同步 refresh_credential、旧补跑、自动/手动上传、定时扫描/补传。关键断言：

```python
assert credential_result['business_result'] == 'confirmed_success'
assert upload_issue['location']['stage'] == 'sub2api_sync'
assert authorization_result['status'] == baseline_authorization_status
assert scan_diagnostic['related_causes'][0]['run_id'] == repair_run_id
```

- [x] 运行 codex_operation_semantics、codex_token_refresh_durable、codex_oauth_sub2api、c2a_manual_sync、sub2api_manual_upload、sub2api_jobs 及两类 monitor 的相关测试；review 上传失败不改变授权成功判定。

## P11：2D 提链支付与销售

**文件：** core/extract_link/{independent_payment,service,contracts}.py、core/payments/xxsyun.py、core/sales/{service,runtime,adapters,history}.py、core/operations/stages.py。

- [x] 首先将 provider 限定的 failure_code 映射到稳定原因；测试 MATERIAL_UNSUPPORTED、INVALID_AT、LINK_EXPIRED。
- [x] 按四平台、三模式、native/XXSYUN 补模板和既有边界观察，不新增支付或查询调用；校验直接终态与延期恢复。
- [x] 销售保留写失败和回读失败两个原因，只在明确 HTTP 来源时填 HTTP status；SalesError.status 不能一律当 HTTP。
- [x] 验证：

```python
assert payment_diagnostic['primary']['resolution'] == 'identified'
assert payment_success['business_result'] == 'confirmed_success'
assert plus_verification['business_result'] == 'unconfirmed'
assert len([sales_diagnostic['primary'], *sales_diagnostic['related_causes']]) == 2
assert request_calls_after == request_calls_before
```

- [x] 运行 independent_payment_integration、extract_link_reporting、extract_link_provider_http_errors、extract_workbench_error_details、sales_service、sales_error_catalog 的相关用例；分支付和销售两个提交 review。

## P12：2E 父子、Team 与批量

**文件：** core/teams/execution.py 及叶子适配器；core/accounts/{completion_execution,completion_dependencies}.py；core/operations/{bulk_mutation_worker,bulk_terminate_command,contracts}.py；相关依赖投影。

- [x] 先叶子，再 Team 父任务，再补全续接，最后批量顶层摘要；同一父 Run 只接受实际关联的子 Run。
- [x] 保留子诊断完整引用和成功/失败/等待计数；未知原因不能压成父任务泛化失败。
- [x] 批量摘要按目录原因分组，保留明细入口和受控异常类型，不把全部 item 复制进 Run JSON。
- [x] 只改变诊断成果字段，不改原 partial_success 或依赖状态：

```python
assert diagnostic['aggregate']['observed_outcome'] == 'all_failed'
assert result['status'] == baseline_status
assert diagnostic['related_causes'][0]['run_id'] == actual_child_run_id
assert summary['failed_count'] == sum(group['count'] for group in summary['reason_groups'])
```

- [x] 运行 teams execution_diagnostics/execution_stages、operations team_child_progress/bulk_mutation_worker/bulk_terminate_command、accounts completion_continuation；对重跑产生新子 Run 的场景单独验收。

## P13：2F 注册外围与维护

**文件：** core/registration/{service,standalone,failure_diagnostics}.py；既有 Roxy/proto2/Rust 结果适配；core/storage/operations/projection.py；core/maintenance/sentinel.py。

- [x] 同一纯适配函数接 worker/CLI/继续注册结果，保留 job/Run/Attempt 和驱动身份；不增加注册检查点调用。
- [x] 规范诊断写入 operation Run，普通同步不覆盖；明确的新来源用窄更新，不执行全量业务投影。
- [x] 用合成来源双次同步及新旧 Run 进行断言：

```python
assert diagnostic_after_second_sync == diagnostic_after_first_sync
assert current_task['diagnostic']['scope']['run_id'] == current_run_id
assert old_run_diagnostic['scope']['run_id'] == old_run_id
assert registration_checkpoint_calls_after == registration_checkpoint_calls_before
assert retry_info_after == retry_info_before
```

- [x] 维护预检及资源检查分别映射；运行 registration_current_diagnostics、registration_projection_batching、registration_diagnostic_correction、protocol_standalone、registration_service_postprocess_contract、sentinel_maintenance 相关用例。任何行为变化先从本提交拆出。

## P14：统一 API、页面、标签和筛选

**文件：** core/operations/{contracts,query_service,presentation}.py；core/storage/operations/store.py；contracts/task-center.openapi.json；frontend/src/api/tasks.ts、features/tasks/、shared/errorLabels.ts、生成类型及标签。

- [x] 增 failure_step/reason_category/reason_code/diagnostic_state；旧 stage 参数不改义；计数、分页、分面共用当前 Run 关系。
- [x] 添加三个窄表达式索引并检验查询计划；使用直接相关的隔离回归验证无过滤、阶段/原因过滤、分面及当前 Run 选择，不以逐行 Python 分类作为查询实现。按用户最新要求，取消 50 万数据造数与基准测试，不作为验收门槛。
- [x] 页面同时展示具体原因与确认事实；详情统一引用；完成对应测试后才删前端纠偏。
- [x] 端到端断言：

```typescript
expect(row.text()).toContain('历史激活未确认');
expect(row.text()).toContain('本次未提交新配置');
expect(row.text()).not.toContain('失败于 分配网络');
expect(filteredIds).toContain(targetId);
expect(detailReason).toEqual(listReason);
```

- [x] 执行 `npm --prefix frontend run generate:api`、`npm --prefix frontend run generate:labels`、受影响 tasks/shared 测试及 `npm --prefix frontend run build`。
- [x] 在真实浏览器完成六类固定只读示例，并在最终构建复核受影响页面与标签；验证网络成功与 2FA 停止位置分离、逐国多原因、支付与到账事实、父子原因、过期筛选和大编号注册。该验证不连接真实业务库。
- [ ] 在本地授权发布后真实浏览器验收截图等六类场景；未规范化旧记录有覆盖说明，不能静默遗漏。全范围原因筛选发布依赖 P15 覆盖核验。

## P15：历史只读清单与规范化物化

**文件：** 新增 core/operations/diagnostic_maintenance.py；core/storage/operations/diagnostics.py、schema.py、history.py；webui/routes/operations.py；现有 bulk_mutation 注册目录；新增 tests/storage/test_diagnostic_revisions.py、tests/operations/test_diagnostic_maintenance.py；扩展现有归档测试。

**接口：** preview 只读输出 manifest；apply 通过现有 bulk_mutation 的 task_diagnostic_correct 分块命令提交；仓储 `apply_diagnostic_correction_cur` 只改诊断和审计。

- [x] 建立 revisions 审计表、change_key 幂等及 source_token/主证据 token CAS；目标 Run 终态和版本不匹配时跳过。
- [x] 首次写入修订前，将审计加入 history._sections/_SECTIONS、Piece.expected/_check/commit 和归档读取；修订最大版本/数量参加删除前 CAS。归档中发生更正必须让删除校验失败；部分段不删审计，最终段完整归档并可完成清理；旧版清理导致 FK SET NULL 时保留 UUID 及快照。测试 archived_payload 中的 diagnostic_revisions 与原修订完全一致。
- [x] 只读列出三类候选：可确定规范化/更正、只能撤销误归因、证据缺失。NULL 诊断可以物化为明确缺口，不假装找出根因。
- [x] 固定执行和恢复测试：

```python
assert apply_once['revision'] == apply_again['revision']
assert audit_count == 1
assert concurrent_change_result['status'] == 'skipped_conflict'
assert business_state_after == business_state_before
assert remote_calls == []
```

- [x] API 明确返回批次、覆盖率、跳过数和预览对照，完成对应隔离库回归。
- [ ] 两端分别生成实际清单，在授权后执行低风险规范化，完成 P14 筛选覆盖验收。
- [x] 注入分块中断并通过原命令恢复，确认不重复修订；不新增后台 worker，不从开发脚本放行生产数据库。

## P16：有证据的历史更正与撤销

**文件：** core/storage/operations/diagnostics.py；维护应用服务；tests/storage/test_diagnostic_revisions.py。

- [x] 实现截图类规则：严格核对旧激活未确认的具体事实与本次未提交；不能只见 network 就归为 2FA。
- [x] 对成功事件误归因且无其他证据的历史记录，仅把规范失败位置置空并记录原值，不改业务状态或事件。
- [x] 撤销新增一条审计修订，要求当前 revision 正好是目标修订之后的版本；后续已修改则跳过。
- [x] 核验：

```python
assert original_events_after == original_events_before
assert undo_with_newer_revision['status'] == 'skipped_conflict'
assert corrected_run['diagnostic']['primary']['location'] is None  # 只有误归因、没有新定位证据
```

- [ ] 先样本更正，再分批推进；发布前 review 更正清单；执行后按原因筛选复核，不触发重跑。

## P17：覆盖、行为和发布验收收口

**文件：** 新增 tests/operations/test_diagnostic_type_coverage.py；更新 README、docs/architecture/storage-architecture.md；各域 acceptance 记录只放受控本地日志位置。

- [x] 维护类型与实际入口矩阵；41 类型逐项记录诊断入口及测试，标明两类历史模板和公共持久化、API、页面、查询覆盖边界。
- [x] 覆盖断言：

```python
assert set(DIAGNOSTIC_ADAPTERS) == set(TASK_TEMPLATES)
assert not missing_registered_reason_labels
assert not success_events_used_as_failure
assert all(case.control_output == case.baseline_control_output for case in behavior_cases)
```

- [ ] 核对已接入/legacy/stale/诊断缺口数量；区分结构覆盖和根因证实，不用 fallback 数量充当根因闭环。
- [ ] 对已授权环境执行部署前 review、活跃任务/资源检查、原工具预览与发布；前端产物本地构建；部署后核验双进程、SHA、工作目录、健康接口、日志和浏览器。
- [x] 输出每批修改、测试、提交及本地验收的独立证据；推送、部署和真实历史更正明确记录为未执行，不重复跑无关测试。

## 测试命令与环境准备

纯函数测试可直接用 `.venv/bin/python -m unittest`，不得导入生产配置或连接存储。存储与业务集成测试统一使用：

```bash
.venv/bin/python tools/test_isolated.py --schema test_task_diagnostics -- tests/storage/test_operation_diagnostics.py tests/operations/test_operation_runtime_store.py -q
```

该命令要求进程中已由项目隔离工具准备有效的非生产 DATABASE_URL；入口会校验且禁用 dotenv。未具备隔离库时先准备隔离环境，不能从生产 `.env` 复制 DSN 放行。每次按 Pxx 列出的直接相关文件替换测试参数。

前端示例：

```bash
npm --prefix frontend run test -- src/features/tasks src/shared/errorLabels.test.ts
npm --prefix frontend run build
```

## 当前实施与验收状态（2026-12-03）

P01–P17 的代码实现、分域独立评审与直接相关回归已完成，并整合主干 `7e5a6e65`。主干新增 `password_reset_required` 的五个前置原因已接入，覆盖矩阵共 41 型，其中两类为历史模板。P14 已完成本地构建、六例只读浏览器预览；P15–P16 的预览、物化、撤销与审计在隔离库验证，尚未操作真实历史记录。复选框中的部署、两端实际覆盖清单和历史写入保留未完成，不能把本地验收等同发布。交付边界与验证摘要见[实施记录](../../architecture/task-diagnostics-implementation.md)。

50 万级基准已按用户要求取消，主干已删除的 900 秒 crash harness 不再恢复为本轮门槛；保留直接受影响的 durable/结算回归。

## 完成定义

P01–P06 为第一批；P07–P13 为第二批；P14 为第三批；P15–P16 为第四批；P17 是跨批收口。代码交付和本地验收已完成；发布及真实历史数据操作按授权单独推进。任何实现任务不能替代设计中单列的行为方案。
