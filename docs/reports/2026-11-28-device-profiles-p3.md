# 设备画像 P2/P3 阶段交付报告

日期：2026-11-28

状态：代码与本机受控证据已整理，本地 main 已包含并部署 `54d9dcee0efbe030b0af0e9e3da30e6f0ed12416`，Rust SHA256 为 `914d575e1c279aac6c7641d54e8706216e2604393dbbbe87edf0470f544a3e41`。真实账号严格改密及新密码登录业务验收仍未完成。下文早期提交、运行态及测试数字均为有时间边界的历史证据。

最新发布增量见[冷却详情与任务展示报告](2026-11-28-password-reset-cooldown-projection.md)：Python 直接范围 `321 passed/2,881 subtests`，另有 8 项独立数据库测试、8 个 subtests；Rust 完整离线 `145 passed`，Web/Worker `94808/94769`，新 release 和 pinned native 均完成运行态核验。当前 Rust 构建指纹为 `sha1:935561ba243eccc4a59478f23764dd784995e99c`，与旧 `#4599/#4606` 不匹配；历史来源 eligibility 和旧二进制重放不能当作新构建兼容证明。[前次发码判定修复](2026-11-28-password-reset-send-contract-fix.md)

前次发布 `24491ba7` 的两个真实注册样本均停在邮箱验证。Python 快照 `#4605` 与当前 Python 构建清单匹配。Rust 快照 `#4606` 及其本机重放证据归属前次二进制 `b250d61d`，当前二进制 `914d575e` 的严格业务验收需要对应构建的真实注册快照。[严格改密验收进展](2026-11-28-current-build-password-reset-acceptance.md)

最终部署构建又取得 Python `#4607` / 账号 `#8720`、Rust `#4608` / 账号 `#8721` 两份真实注册快照，分别绑定 Job `18976/18977`，完整来源与当前构建校验通过。两个注册均因未收到验证码失败。`13:18:41Z` 的真实来源 `#4608` 本机重放已验证原始设备、已知 VM 事实和 authorize 显式设备头，无差异；仅发出一次无凭据的 loopback GET，未执行远端认证、SDK challenge 或完整 TLS 握手。业务验收仍待完成。

`13:19:38Z` 的只读技术数据为：账号 `7,802`，注册快照 `6` 行 / `6` 个账号，缺注册快照 `7,796` 个账号；操作快照 `4,603` 行 / `4,599` 个账号，其中历史 `legacy_import` 为 `4,597` 行 / `4,597` 个账号。全部 `4,609` 行快照可解密。两新样本无 AT 和完整会话。原账号 `#8716` 的受管 Roxy 对照 Job `18978` 同样在邮箱验证码阶段失败，不计入严格业务成功。

## 交付范围

本轮已落地以下 P2/P3 能力：

- 独立 `account_device_snapshots` 快照表，注册快照不可变，设备载荷加密保存，摘要、账号和规范化邮箱绑定校验。
- Python 协议、Node VM、Roxy 和 Rust native 的设备事实采集与统一 envelope；采集失败只记录诊断，不改变注册步骤、重试、密码或邮箱租约。
- Rust JSONL/sidecar → Python bridge → PostgreSQL 的设备快照链路。真实 native probe 的结果可经 bridge 读回并保存，再从 PostgreSQL 读回原始设备字段、VM、HTTP 观测、构建信息、时间、device ID 和 emulation。
- Python 原注册内核的严格重放适配，以及 Rust 同源设备、VM、HTTP、Sentinel 和改密 bridge/reset 的受管接口。
- 改密入口的 `auto`、`strict`、`compatible` 路由，单账号 durable data 固化 `replay_mode`；严格路径绑定注册来源、原内核、构建、设备 ID、原始 fingerprint 和账号/邮箱来源。
- 部署工具的 native artifact 校验与本地重启保护已落实。早期本地发布包括小修版本 `cc280acd0c85dd47b1c4786bf0694cecaca8d6fb` 及其 Rust 二进制、后续诊断修订 `1068bad533bf2223a7d8c26051ebbd166ccb95bd`。真实业务验收仍待完成，Oracle 未部署。

## 证据

早期 Rust 完整离线套件 136 项通过。同期 Python、隔离 PostgreSQL 和本机协议链路另行验证，覆盖快照契约、来源绑定、严格重放条件、Rust bridge/reset、设备 Cookie、失败回收、入口路由和普通路径隔离。相关工作区审查记录位于以下文件。

- `.superpowers/sdd/2026-11-28-device-profiles-p3/capture-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/python-replay-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/rust-bridge-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/rust-reset-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/operation-entry-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/deploy-binary-report.md`

已明确的本机证据包括：

- Python/VM/Roxy 采集相关回归：采集报告记录 112 项组合回归通过，另有 Roxy 相关 73 tests、7 subtests 通过。
- Python 严格重放：最终相关套件 135 tests、33 subtests 通过。
- Python Rust bridge/reset：最终 bridge 相关 39 tests 通过，清理与注册 bridge 追加 17 tests 通过。
- Rust reset/device：报告记录 `cargo test --lib` 50/50 通过；Rust reset loopback 覆盖 400、429、401、503 和断连分类及单次请求边界。
- 既有 Rust 设备/改密子套件 `cargo test --offline` 为 136/136 通过；release 二进制 SHA256 为 `7bbc1794db6a44499299739c0f89d671005f02393558d8b3d14ef8a093cefd56`，33 项源码、锁文件及构建文件摘要与构建清单一致。
- 集成回归先发现并修复检查点只读探针行字段和普通 Roxy 隔离问题；冻结后的改密来源、P1 恢复、凭据仓储、受管入口和持久回执五组复验为 88 tests、5 subtests 通过。
- 冻结版本的补充回归为 197 项离线测试、337 个 subtests、49 项真实隔离 PostgreSQL 测试（2 个 subtests）和 47 项本地 main 合并 smoke 测试；这些是代码、存储和合并后的受控证据，不是远端业务成功。
- 本地发布记录：诊断修订 `1068bad533bf2223a7d8c26051ebbd166ccb95bd` 已在本地 main 并部署，使用上述未变更的 Rust 二进制；receipt 为 `logs/run/deploy/local/20261128-155844-456749/deployment.json`，release 为 `20261128-155844-456749-1068bad5`，数据库备份已完成，历史资料导入已完成 4,597 条 `legacy_import` 操作证据写入，未伪造注册快照。
- `1068bad5` 的历史发布回执记录 Web PID `15115`、Worker PID `15050`，8000 仅由 Web 监听，运行 release 与版本一致，`/healthz`、`/readyz`、`/login` 均通过，当时的 native pinned SHA 保持不变。运行态核验（上海 `2026-11-28 16:02:47`）记录 2,389 个 release 文件及锁完整，磁盘可用约 `39.758 GiB`，证据为 `runtime-checks-20261128T080247706204Z.json`。
- 2026-11-28 上海 `16:14:46` 的历史覆盖率记录总账号 `7,798`（含归档），registration `2` 行 / `2` 个账号、missing registration `7,796`。operation `4,602` 行 / `4,599` 个账号（`legacy_import=4,597` 行 / `4,597` 个账号，`password_reset=5` 行 / `2` 个账号）。总 snapshot `4,604` 行且全部可读，raw 可用账号 `4,599`，10 项交叉检查全为 true。证据为 `latest-coverage-final-post539900-20261128T081436Z-b2a8efd8-kind-breakdown.json` 及同前缀 dry-run 文件。
- 2026-11-28 上海 `15:18:49` 的历史检查中，`#4598/#4599` source eligibility 均通过：Python 9 项源码与 installed wreq 完整 manifest 相等，Rust 33 项源码 build fingerprint 相等，generator 均相等；source HTTP 仅为 observed、VM 为 eligible=true，`source_http_match`、`source_vm_match`、`full_tls` 均为 false。`source_bound` 不等于 strict full；Rust `timezone_iana` 仍 unobserved，Python HTTP native defaults 未观测。证据为 `latest-source-eligibility-20261128T071852Z-c6523c67.json`。
- 2026-11-28 上海 `16:46:02` 的本地资源清单记录，`outlook`、`generic_api`、`cloudflare_domain`、`icloud_hide`、`email_butler` 五个本地池的 `eligible_for_new_registration` 均为 `0`。该库存记录的范围限于当时的本地资格检查。证据为 `recent-registration-source-inventory-frozen-20261128T090526Z-3a842dd7.json`。
- 同日上海 `19:06:41` 的只读核对确认上游有 94 个可用资源。随后导入批次成功准备 2 个新验收样本所需的邮箱资源，失败及跳过均为 0，导入时尚未启动这两个样本的注册。证据为 `otp-investigation/parent-preflight-sanitized-20261128T110640Z.json` 与 `acceptance/24491-import-status.json`。
- 早期 P3 集成的控制器定向回归为 `167 passed`、`342 subtests`，另有 `27` 个非相关 WebUI 测试未选，独立审查无阻断。Roxy 既有 fixture 缺 P3 checkpoint lookup mock 的 RED 已在 `cc280acd` 上复现，仅修 fixture 隔离后转绿。public 与 DB nested whitelist 的 3 个阴性反例 RED/GREEN 均通过。该范围与早期分组回归有重叠。
- 缺快照门禁任务 `536318` / Run `539828` 返回 `registration_snapshot_missing` 和 strict unavailable，`mutation_submitted=false`、`action_dispatched=false`、`remote_receipt_state=not_submitted`，未发码、未发起重置。该证据验证了门禁和无副作用边界。
- `#8716/#8717` 终态后的 API readback 显示密码、AT 和原 registration digest 均未变化；两账号均无 AT 与新密码认证闭环，不能将只读回读写成改密成功。
- 本地真实验收补充：协议任务 `18967` 关联账号 `#8716`，注册快照 `#4598` 已可读回，但原任务停在等待邮箱验证码；重跑 `18970` 已终态为 `email_otp_no_mail`，不能写成注册或业务成功。Rust 原任务 `18968` 被旧 guard 阻断，流程未启动；重跑 `18969` 已终态失败，分类为 `sentinel_rs_email_source_unsupported`，根因是本地 `SENTINEL_PROTOCOL` 启动 flag 未开启，native 仍未启动。后续 Rust native 真实证据以任务 `18971`、Task `536321` / Run `539830` 为准。
- 两角色 plist 已备份，仅设置启动环境变量，不写入 `.env`；数据库 revision `122` 无同名键。两角色 effective 配置 probe 均为启用，这只是启动配置证据，不是 Rust native 或真实业务成功。
- Rust 真实采集任务 `536321` / Run `539830` 已进入 native 注册并经历两轮等码，最终为 `sentinel_rs_otp_timeout`；第二轮 resend 未核对 HTTP 状态。账号 `#8717` 的 registration snapshot `#4599` 已入库，emulation 为 Chrome146，manifest `sha1:3726df081af3617f04fc507cc987c72431f19357`，snapshot digest 为 `0ba64625ef6e200ecb990a2e836fc132835f7b8233e25ef09057ef522aa731a6`。这证明 P2 Python/Rust 真实采集均已入库，不证明邮箱验证或完整注册成功。
- 账号 `#8716` 的 metadata-only provenance 修复以原 Attempt `407641`、Job `18967`、registration Run `18955`、operation Task `536320` / Run `539732` 和 confirmed event `131994` 交叉核对，仅补 driver/source metadata；其余账号字段、密码、检查点、Run 和 snapshot 不变。隔离守卫和事务共 12 checks 通过，审计文件为 `repair-8716-provenance-apply-audit-private.json`。
- P3 严格 Rust 任务 `536445` / Run `539858` 已绑定 `source_bound` 和注册快照 `#4599`，最终为 `password_reset_otp_timeout`；`mutation_submitted=false`、`action_dispatched=false`、`remote_receipt_state=not_submitted`，账号密码和注册 digest 未变化，仅生成 operation snapshot `#4601`。严格 Python 原 Task `536447` 的 HeaderMap 接口错误已定位并修复；旧 retry Run `539870` 在 `password_reset` 以 `RequestError`、`outer=network_failure_diagnostics_missing` 失败，原细因无法回溯。随后 retry Run `539897` 在 preflight GET `https://auth.openai.com/api/accounts/authorize`（无 query）以原生 wreq `TimeoutError` / `source=TimedOut` 终态，三次预检均无 HTTP 状态，未进入 send-OTP，未派发密码。
- 手动 retry Run `539900` 已通过预检，现有解析路径判接受 reset OTP 发码响应，但历史原始响应未保留、业务发码未确认；随后在 `wait_otp` 阶段以 `butler_transport_timeout` / `password_reset_otp_mailbox_unavailable` 标签失败。`source_bound=4598`、`mutation_submitted=false`、`action_dispatched=false`、`remote_receipt_state=not_submitted`，未进入最终密码提交或新密码认证。常规 W20/T25、run 未记录的可裁剪 `bounded_timeout` 和最终一次 `retryable` 标签不足以确认底层根因，本次 wait_otp 失败的根因待定。诊断修订 `1068bad533bf2223a7d8c26051ebbd166ccb95bd` 已在本地 main 并部署：仅改密发码 `RequestError` 保留 `0600` 私有原文/栈，public 仅输出固定字段 `AUTH-PWD-RESET-012` / `failure_stage=email_otp`；native、upstream 和设备 manifest 不变。
- OTP 浏览器与收件调查已冻结：`#8716` 自然 `passwordless/signup` 的官方发码、物理邮件、pipeline 入库、Ed25519 来源签名和严格收件绑定均有证据；从该 signup context 手动导航到登录/忘记密码后收到 `400 invalid_auth_step`。`#8717` 自然发码返回 200，先观察约 302 秒，再扩展观察至 `10:00:13.240Z`（上海 `18:00:13.240`，累计约 11 分 33 秒），均没有物理 INBOX/Junk、raw cache、v2 或 code event 证据；其母账号 `1628` 在 `09:54:37.867Z` 的自然 login 发码也返回 200，至 `10:00:13.240Z`（335.373 秒）共享原箱和同母 family 缓存仍无对应新增记录。Apple 管理会话为 `icloud_session_expired`，该错误不等于 alias 永久失效。调查报告见 [密码重置 OTP 现象调查报告](2026-11-28-password-reset-otp-investigation.md)。
- 历史 `539900` 的 200 仅是现有解析路径判接受，原始 response body 未保留，server challenge、业务发码和物理投递均未确认；不能把历史 Run 写成已确认业务发码成功或已确认未发码。两个账号官方浏览器仍为 `passwordless_signup`；冻结注册证据均记录 `password_create_http_status=200` 的密码创建请求接受里程碑，但均未完成 email OTP 验证、完整 signup 和完整 session/AT；该 200 不等于完整账号可用，注册续跑也不满足同源 strict 前提。
- 账号 `#8716` Butler 截至上海 `2026-11-28 15:25:32` 的租约绑定权限均正常，两窗口仍为 `pending/no_code`；证据为 `acceptance/account-8716-run539870-butler-readonly-20261128T072532Z.json`。该只读结果不能证明物理邮箱没有邮件。
- 账号 `#8717` 的 Butler 三种 `since` 只读查询均为 pending/no_code；已排除本地时间窗口和去重过滤，证据只支持当前读取路径没有可用 code，不能断言物理邮箱没有任何邮件。证据文件为 `account-8717-butler-readonly-code-evidence.json`。
- 新只读 probe `acceptance/butler-longpoll-readonly-20261128T084603Z.json` 显示：账号 `#8716` 的 `me`、`lease`、`wait0`、`wait20` 均为 HTTP 200，长轮询耗时 `21.489s`，结果为 `pending/no_code`，`requested=effective25`，无 `budget`/`coop`；账号 `#8717` 的 `me`、`lease` 为 HTTP 200，短轮询耗时 `5.006s` 后为 `ConnectionError`，未进入长轮询。该 probe 只说明当前读取路径的观测结果，不能还原历史 Run `539900`，也不能证明物理邮箱没有邮件。
- 真实 native → bridge → PostgreSQL：隔离测试启动真实 `sentinel-rs device-probe --protocol`，读取 JSONL/sidecar，经 bridge 读回后写入隔离 PostgreSQL，再通过快照仓储读回并逐字段比较。该证据是本机链路证据，不是生产部署或真实账号业务证据。
- Python/Rust 本机 TLS 条件结构与 VM：受控 ClientHello 结构、动态/随机字段分类、显式 HTTP 设备头边界和实际 VM 观测均有测试与诊断工具覆盖。证据只支持条件结构和观测范围，不能推出完整 TLS 会话等价。

## 存储与来源边界

`account_device_snapshots` 独立于可变的 latest profile。注册快照按账号、邮箱和注册类型保持不可变；最近操作快照另行追加。密文解包时检查版本、账号、邮箱、digest、capture kind、registration driver 和 profile driver。快照内容移除密码、Token、Cookie、OTP、代理凭据和 React 私有数据。

历史 latest/JSON 资料只能作为 `legacy_import` 的操作证据。来源、构建、发送状态或真实运行环境未知时保留未知，不制造注册快照，不把历史回填标成可信注册来源。没有真实 application account ID 时，native 事实只保留在当前任务载荷或失败诊断中，不伪造持久化关联。

严格重放要求候选 source 一起绑定 device ID 和 raw fingerprint，禁止从两个来源拼接设备身份。严格模式拒绝缺失或冲突的注册快照、构建、档位、VM 事实和设备 Cookie；`auto` 与 `compatible` 保留各自的普通路径边界。内核档位必须是当前来源内核已安装且支持的档位，不能静默换内核或用版本字符串替代构建证据。

Rust 严格路径对 `oai-did` 做缺失、冲突、重复、域和响应后的边界检查。DID 校验只证明设备标识约束得到执行，不证明完整 VM、HTTP 或 TLS 等价。

## HTTP、Wreq、VM 与 TLS 结论

采集器只保存显式传给 native client 的设备相关头及发送状态；native 默认头仍为 `not_observed`。因此“显式构造对象相同”不能写成“wire 头相同”。Python Wreq 和 Rust Wreq 的本机证据分别记录条件结构、显式请求范围和 VM 事实。

Rust redirect 使用显式无自动重试/受控策略；当前证据可覆盖最终显式响应边界，不能据此声称每个 redirect hop 都执行了逐跳 DID、设备头或 TLS 校验。动态 random、GREASE、keyshare 和其他随机字段与稳定项分开比较，不能宣称 ClientHello 结构相同即完整 TLS 相同。

SDK challenge 的真实目标挑战、完整 TLS/HTTP wire、跨内核等价和服务器冷却行为尚未完成真实业务验收。离线 VM、loopback、模拟响应和本机 probe 不能替代这些验收。

失败任务也可能写入 `challenge_executed` 或 `collector_snapshot_executed`。这些标签只证明原挑战实例的来源 VM 可读环境被采到，不能单独证明 SDK challenge 程序执行成功、挑战通过、完整 TLS 等价或业务请求成功。

## 未完成事项

以下事项保持待验收：

- Python 与 Rust 分别对真实账号执行改密、新密码认证、AT/session/Cookie 完整写回和业务接口身份核验。
- 真实 SDK challenge、完整 TLS/HTTP wire 和跨内核等价证据。
- 真实账号冷却、错误分类、只读复验和失败恢复样本。
- 严格 Rust 任务 `536445` 已有 OTP 超时终态但尚未完成真实改密、新密码认证、凭据写回和业务验收；Python retry `539897` 已在预检阶段以原生 wreq `TimeoutError` 终态，`539900` 的发码响应被现有解析路径判接受后进入 `wait_otp`，随后以 `butler_transport_timeout` / `password_reset_otp_mailbox_unavailable` 标签失败。原始响应和业务发码未确认，底层根因待定，未到最终密码提交或新密码认证，完整改密验收仍待完成。

本地部署和终态已核验，后续需补充 Python/Rust 真实改密业务结果。当前总汇为私有运行目录中的 `delivery-evidence-summary.json`，其中 `strict_password_business_acceptance_complete=false`。远端推送和 Oracle 部署不在本轮范围内。
