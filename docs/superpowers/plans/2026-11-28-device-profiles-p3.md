# 真实设备采集、严格重放与 Rust 改密实施计划

> 状态：代码、本地部署和技术证据已推进至 `54d9dcee0efbe030b0af0e9e3da30e6f0ed12416`，运行态与新 Rust artifact 均已核验。最新回归为 Python `321 passed/2,881 subtests`，另有 8 项独立数据库测试和 8 个 subtests；Rust `145 passed`。已补齐冷却原因、详情、公共/DB 投影和准确回执展示。最终构建的 Python/Rust 注册快照 `#4607/#4608` 已保存并通过来源校验，Rust `#4608` 本机设备、已知 VM 和显式设备头重放通过；两个注册样本均因未收到验证码失败。严格改密、新密码登录、凭据写回和业务核验仍待完成，完整目标仍 active。[本轮发布](../../reports/2026-11-28-password-reset-cooldown-projection.md)
> 执行方式：使用 superpowers:writing-plans 与 superpowers:subagent-driven-development，独立工作区并行实现，按接口整合、定向回归、独立审查后本地发布。

**目标：** 注册时采对设备事实、独立持久化原始快照，后续由来源内核重放并完成协议或 Rust 改密，提供配置、HTTP、VM、传输与真实任务证据。

**架构：** 保留 P1 的密码候选、执行租约和凭据收尾。新增独立加密设备快照仓储；注册采集只附加观察和结果输出，不改变注册请求序列。严格路径使用原始快照及原内核；历史缺失继续支持普通操作，但不得报告严格重放成功。

**技术栈：** Python 3.12、PostgreSQL、Python wreq 0.13、项目固定 Rust wreq/wreq-util、既有 QuickJS/Node 与 Rust VM、受管账号任务。

本计划依据《设备画像复用与协议改密方案》第 5–8 节。实现与本地发布已有记录，真实业务验收仍需补证。[设备画像复用与协议改密方案](../../architecture/device-profile-reuse.md)

## 全局约束

- 本轮只部署本地，不推送远端或部署 Oracle。
- 浏览器人工对照统一使用 Roxy 指纹浏览器；本轮 5 个普通 Chrome 会话已于上海 `20:41:43` 关闭并复查。
- 不执行 `rm -r` / `rm -rf`，保留其他任务修改与数据。
- 注册快照保存原值；缺失历史事实标为缺失，不按当前配置补造原注册画像。
- HTTP、VM 与传输观测分别说明采集方法和范围，不能用配置对象自比较证明实际一致。
- 注册采集失败记录具体诊断，不改变注册结果、请求、重试、超时或邮箱租约。
- 最终改密写请求只派发一次；候选持久化与派发许可仍由 Python 的既有检查点和租约控制。
- 不升级 Rust 传输依赖。本轮严格支持实际可用档位，Python 152 与 Rust 149 分别由来源内核运行。
- 账号秘密仅通过私有通道/仓储处理，技术报告与任务摘要不保存密码、OTP、Token 或 Cookie。
- 测试使用 `turb_test` 和项目隔离工具，开发代码不绕过生产库保护。

## 任务 1：独立设备快照仓储

**文件：** `core/storage/accounts/device_snapshots.py`、`tests/storage/test_device_snapshots.py`。

**接口：**

```python
save_snapshot(account_id, email, snapshot, *, conn=None) -> dict
load_registration_snapshot(account_id, email, *, registration_driver=None) -> dict | None
load_latest_operation_snapshot(account_id, email, *, profile_driver=None) -> dict | None
list_snapshot_metadata(account_id, email) -> list[dict]
```

- [x] 先验证注册快照不可覆盖、幂等、账号邮箱绑定、原值保留和凭据过滤的失败用例。
- [x] 实现加密表、唯一性与事务边界；注册快照不受 latest、刷新或回填覆盖。
- [x] 通过真实隔离 PostgreSQL 测试，包括竞争写入、回滚与密文交换反例。

## 任务 2：真实注册采集和技术来源

**文件：** `core/accounts/device_capture.py`、协议上游 runner/HTTP/JS 观察点、注册生命周期、Roxy 观察点。

- [x] 在协议画像合并到本地混合对象之前保留真实上游输入。
- [x] 分别记录实际发送边界的设备头、实际 VM 可读取事实及观测范围。
- [x] 记录源码、依赖、生成器与 VM 摘要；保留未知值。
- [x] Rust 注册结果、已有密码创建里程碑后的失败结果和 CLI/JSONL 均能回传真实设备快照；Python 账号 `#8716/#4598` 与 Rust native 账号 `#8717/#4599` 的真实采集均已入库。Rust 任务 `536321` / Run `539830` 进入 native 注册并经历两轮等码后为 `sentinel_rs_otp_timeout`，第二轮 resend 未核对 HTTP 状态。这证明采集入库，不证明邮箱验证或完整注册成功。
- [x] Roxy 保存真实绑定和实际观测值，接口未返回的字段不推测。
- [x] 采集/持久化错误不改变注册执行行为，补相关回归。

## 任务 3：Python 原内核重放

**文件：** `core/accounts/device_replay/`、`core/auth/protocol/session.py` 的可选适配。

- [x] 校验注册快照来源、原驱动、构建、设备和实际档位；错误返回具体缺失或差异。
- [x] 使用 Python wreq 与原上游 VM，隔离旧认证态，原始字段不归一。
- [x] 记录必要映射，不补发原本未发送的高熵头，不按 OS 猜测 GPU。
- [x] 预检、密码重置和后续候选认证保持来源内核，不回退到 curl 或其他驱动后声称严格成功。
- [x] 新可选参数不改变已有普通注册/刷新路径。
- [ ] 真实 Python 严格任务 `536447` 原 Run `539860` 的 HeaderMap 接口错误已定位并修复；旧 retry Run `539870` 的 `RequestError` 仍无法回溯原细因，新 retry `539897` 在 preflight 以原生 wreq `TimeoutError` 终态且未派发密码；手动 retry `539900` 已通过预检，现有解析路径将 reset OTP 发码响应判为接受，但历史原始响应未保留、业务发码未确认，随后在 `wait_otp` 阶段以 `butler_transport_timeout` / `password_reset_otp_mailbox_unavailable` 标签失败，`source_bound=4598`、`mutation_submitted=false`、`action_dispatched=false`、`remote_receipt_state=not_submitted`，未进入最终密码提交或新密码认证。常规 W20/T25、run 未记录的可裁剪 `bounded_timeout` 和最终一次 `retryable` 标签不足以确认底层根因。

## 任务 4：Rust 同源设备与 VM

**文件：** `native/sentinel-rs/src/device.rs`、fingerprint/env/vm/http/refresh、构建清单。

- [x] 原始 `DeviceFingerprint` 可序列化与直接输入，严格模式不按种子重新生成。
- [x] 在一个设备上下文中固定 device_id、HTTP/TLS、UA/语言与 Sentinel/VM。
- [x] VM 参数与原注册的实际观测对应；生成输入和 VM 事实分别保存。
- [x] 编译清单能够追溯源码、锁文件和二进制；不以 Cargo 包版本代替构建身份。
- [x] 严格模式不接受未知档位，不静默回退；提供最终写请求单次发送。

## 任务 5：Rust 改密与 Python 围栏桥接

**文件：** Rust `flow/password_reset.rs`、CLI/protocol，Python `reset_bridge.py`。

- [x] Rust 执行原生预检、认证页面上下文、发码、验码与最终重置。
- [x] OTP 由 Python 原邮箱服务提供，发码前记录时间锚点。
- [x] `password_commit` 请求由 Python 持久化候选后才回复。
- [x] `password_dispatch` 请求由 Python 重新核验租约、持久化 started 后才授权。
- [x] 派发后无明确回执保持 unknown；重跑沿用候选，确认后只补收尾。
- [ ] Rust 严格任务 `536445` / Run `539858` 已绑定 `source_bound`、使用注册快照 `#4599`，最终分类为 `password_reset_otp_timeout`；`mutation_submitted=false`、`action_dispatched=false`、`remote_receipt_state=not_submitted`，账号密码和注册 digest 未变化，仅生成 operation snapshot `#4601`。仍需后续真实改密、新密码认证、凭据写回与业务验证。

## 任务 6：受管入口和历史技术资料

**文件：** P1 reset 整合、现有账号操作入口、新诊断/迁移工具。

- [x] 有可信注册快照时自动选来源内核；支持显式严格请求，缺条件明确返回不具备严格重放条件。
- [x] 历史无快照不新增普通操作与批量重跑禁令，结果区分普通成功和严格成功。
- [x] 历史 latest/JSON 资料仅按真实来源导入为历史操作证据，版本和发送事实未知即标未知。
- [x] 已完成一次历史资料应用：4,597 个账号写入 `legacy_import` 操作证据，3,199 个账号因没有可用 legacy profile 保持无操作快照，不伪造注册快照。
- [x] 核对 2026-11-28 上海 `16:14:46` 的历史覆盖率。总账号 `7,798`（含归档），registration `2` 行 / `2` 个账号、missing registration `7,796`。operation `4,602` 行 / `4,599` 个账号（`legacy_import=4,597` 行 / `4,597` 个账号，`password_reset=5` 行 / `2` 个账号）。总 snapshot `4,604` 行且全部可读，raw 可用账号 `4,599`，10 项交叉检查全为 true。证据为 `latest-coverage-final-post539900-20261128T081436Z-b2a8efd8-kind-breakdown.json` 及同前缀 dry-run 文件，明确区分行数、账号数、历史回填和真实注册采集。
- [x] 核对早期构建的 `#4598/#4599` source eligibility。Python 9 项源码与 installed wreq 完整 manifest 相等，Rust 33 项源码 build fingerprint 相等，generator 均相等。source HTTP 仅为 observed、VM 为 eligible=true，`source_http_match`、`source_vm_match`、`full_tls` 均为 false。`source_bound` 只证明绑定了来源。Rust `timezone_iana` 仍 unobserved，Python HTTP native defaults 未观测。证据为 `latest-source-eligibility-20261128T071852Z-c6523c67.json`，本地更新后 Rust 需使用当前构建采集的新快照。
- [x] 核对 2026-11-28 上海 `16:46:02` 的本地资源清单。`outlook`、`generic_api`、`cloudflare_domain`、`icloud_hide`、`email_butler` 五个本地池的 `eligible_for_new_registration` 均为 `0`。该库存记录的范围限于当时的本地资格检查。证据为 `logs/run/diagnostics/device-profiles-p3-20261128/recent-registration-source-inventory-frozen-20261128T090526Z-3a842dd7.json`。
- [x] 缺注册快照任务 `536318` / Run `539828` 返回 `registration_snapshot_missing`，strict unavailable，未提交 mutation/action，远端回执为 `not_submitted`，未发码或重置。
- [x] `#8716/#8717` 终态后的 API readback 显示密码、AT 和原 registration digest 均未变化；两账号均无 AT 与新密码认证闭环，不能将只读回读写成改密成功。
- [x] 提供账号级覆盖率、缺失字段与具体原因的脱敏技术报告，不能把回填称为真实注册采集。

## 任务 7：技术证据与完整验收

**文件：** `tools/diagnostics/device_replay_evidence.py`、相关测试与私有运行证据。

- [x] 受控 loopback 捕获同内核注册/重放的真实 ClientHello，保留原始摘要和结构差异。
- [x] 动态 random/GREASE/keyshare 等与稳定项分别比较，不宣称整个 TLS 会话逐字节等价。
- [x] Python/Rust 新采集快照可读回，刷新、改密及回填不覆盖注册原文。
- [x] 完成 OTP 浏览器与收件调查：`#8716` 自然 signup 的发码、物理收件、pipeline 入库和签名/收件绑定已证实；`#8717` 自然发码请求返回 200，先观察约 302 秒，再扩展观察至上海 `18:00:13`（累计约 11 分 33 秒），均没有目标收件、raw cache、v2 或 code event；两个样本仍是 `passwordless_signup`，冻结注册证据均记录 `password_create_http_status=200` 的密码创建请求接受里程碑，但均未完成 email OTP 验证、完整 signup 和完整 session/AT，该 200 不等于完整账号可用。详见 [OTP 调查报告](../../reports/2026-11-28-password-reset-otp-investigation.md)。
- [ ] 对 Python 与 Rust 分别执行真实改密、新密码认证、完整凭据写回和业务核验，记录全部结果与冷却。历史 Rust `536445/539858` 终态为 `password_reset_otp_timeout`，无变更提交。历史 Python `539900` 的当时解析路径判接受，原始响应和业务发码未确认，随后在 `wait_otp` 阶段失败且无变更提交。该失败根因待定，任务未进入最终密码提交或新密码认证。
- [ ] 验证完成后同任务只读重跑、缺失快照、错误来源/档位及失效执行反例。

## 任务 8：审查、本地部署与交付

- [x] 完成早期 P3 集成差异的独立审查，控制器定向回归为 `167 passed`、`342 subtests`，另有 `27` 个非相关 WebUI 测试未选。独立审查无阻断。Roxy 既有 fixture 缺 P3 checkpoint lookup mock 的 RED 已在 `cc280acd` 上复现，仅修 fixture 隔离后转绿。public 与 DB nested whitelist 的 3 个阴性反例 RED/GREEN 均通过。
- [x] 按影响完成数据库备份。
- [x] 已检查空间，上海 `16:02:47` 可用约 `39.758 GiB`。
- [x] 按真实启动配置 probe 两角色 effective `SENTINEL_PROTOCOL=true`；未写入 `.env`，数据库 revision `122` 无同名键。
- [x] 审查后通过统一部署入口本地发布诊断修订 `1068bad533bf2223a7d8c26051ebbd166ccb95bd`，release 为 `20261128-155844-456749-1068bad5`，receipt 为 `logs/run/deploy/local/20261128-155844-456749/deployment.json`，Rust pinned SHA256 仍为 `7bbc1794db6a44499299739c0f89d671005f02393558d8b3d14ef8a093cefd56`。
- [x] 核对 `1068bad5` 历史发布的 Web/Worker PID `15115/15050`、8000 仅由 Web 监听、运行 release 和 `/healthz`、`/readyz`、`/login` 健康检查。运行态核验上海 `16:02:47` 通过，2,389 个 release 文件及锁完整，磁盘可用约 `39.758 GiB`，证据为 `runtime-checks-20261128T080247706204Z.json`。
- [x] 已修复 send-otp 回执判定、可信重置页落点和 Rust 隐式重发。`24491ba7` 已在本地发布，Web/Worker 为 `70338/70306`，Rust SHA256 为 `b250d61d2ced19dc018d7e7f98fdc346fdf2b5cd6c97ebf6a429782c13dcdc89`。直接相关 Python `126 passed/271 subtests`，Rust 完整离线 `144 passed`。[发码判定修复报告](../../reports/2026-11-28-password-reset-send-contract-fix.md)
- [x] 核对前次 `24491ba7` 构建的真实采集增量。Python `#4605` 与 Rust `#4606` 均可读回，注册状态分别停在邮箱验证码阶段。已记录受管续跑的发码回执和实际收件对照。[当前构建的严格改密验收进展](../../reports/2026-11-28-current-build-password-reset-acceptance.md)
- [x] 最终 `54d9dcee` 构建的 Python `#4607` 与 Rust `#4608` 来源、完整构建、设备和密文稳定性校验通过；Rust `#4608` 对当前 `914d575e` 的一次真实 loopback 重放通过。实际注册仍分别为 `email_otp_no_mail` 和 `sentinel_rs_otp_timeout`，不计入真实改密成功。
- [ ] 补齐受管 API 的真实业务验收。先用当前内核取得完成自然注册、已确认可用的同源样本，再分内核验证严格改密、新密码认证、凭据写回和业务接口。历史 Python Run `539900` 停在 `wait_otp`，当时的业务发码未确认，未进入最终密码提交。
- [x] 统一 deploy 已等待 `18970` 原 OTP 窗口结束并排空后重启，补录最终 PID、监听端口和运行态；最终业务验收仍未完成。
- [x] 部署后任务终态已补录：`18969` 历史上分类为 `sentinel_rs_email_source_unsupported` 且 native 未启动，`18970` 终态为 `email_otp_no_mail`；Rust native 证据以 `18971` / `536321` / `539830` 为准。两角色 effective probe 为启用只证明配置解析，不能写成 native 或业务执行成功。
- [x] 早期诊断修订 `1068bad533bf2223a7d8c26051ebbd166ccb95bd` 已在本地 main 并部署。改密发码 `RequestError` 保留 `0600` 私有原文/栈，public 仅保留有限固定字段 `AUTH-PWD-RESET-012` / `failure_stage=email_otp`。当次 native、upstream 和设备 manifest 均未变化。本轮无远端推送和 Oracle 部署。

## 完成判断

所有任务均有实际实现及与要求相匹配的验收证据后才完成目标。未知历史注册事实可以保留未知，但必须有可查询的来源、缺失说明与普通/严格操作边界。只有离线结构验证、单一内核成功或 P1 旧证据均不足以宣布 P3 完成交付。
