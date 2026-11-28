# 当前构建的严格改密验收进展

2026 年 11 月 28 日，本机以 `24491ba7` 和 Rust 二进制 `b250d61d` 运行 Python、Rust 各一个新验收样本。本轮开始时本地 `main` 的文档提交为 `7b73f4a6`。两个样本均在邮箱验证码阶段失败，当前构建的注册设备快照已写入。P3 的严格改密、新密码认证、凭据写回和业务接口验收仍待完成。[发码判定修复及发布记录](2026-11-28-password-reset-send-contract-fix.md)

## 真实采集与样本状态

导入批次通过现有入口原样导入两个 iCloud `plus_alias` 资源。导入数量、资源与租约归属、两个独立地址以及本地绑定的只读校验均通过。

| 驱动 | 注册 Job / Run | 账号 / 本地邮箱资源 | 注册快照 | 注册终态 |
|---|---|---|---|---|
| Python `protocol_oss_2` | `18972` / `539975` | `#8718` / `2733` | `#4605` | `email_otp_no_mail` |
| Rust `sentinel_rs` | `18973` / `539996` | `#8719` / `2734` | `#4606` | `sentinel_rs_otp_timeout` |

截至 `11:40:07.778Z`，共 `7,800` 个账号和 `4,606` 行设备快照。不可变注册快照为 `4` 行、覆盖 `4` 个账号，`7,796` 个账号缺少注册快照。操作快照为 `4,602` 行、覆盖 `4,599` 个账号。两份新快照均可解密，账号与来源绑定校验通过，并保留原始画像、设备 ID、内核构建、HTTP 和 VM 观测。两份快照的 `observation_status` 均为 `partial`。完整 TLS 等价性仍待验证。Python `#4605` 已通过来源匹配检查，无缺失项或不匹配项。

Rust `#4606` 的数据库解密读回与独立复核均通过：原始画像、设备 ID、生成器版本和完整构建对象一致，33 项源码摘要逐项匹配当前发布，构建指纹为 `sha1:3def06cde31646e3b96ebe22ba19024efd193ae9`。HTTP 观测只覆盖实际生效的设备请求头；VM 的 `timezone_iana` 仍未观测。这些事实证明采集及来源绑定，不代表完整注册或严格改密已通过。

## 真实来源快照的本机重放

`11:59:48Z` 完成 Rust `#4606` 的固定二进制重放：35 个原始设备字段、设备 ID、完整构建、生成器和 emulation 均与来源相等，已观测 VM 字段无差异。来源两次 `auth.authorize_init` 的 22 项设备头观测一致；一次实际本机 HTTP 请求的 11 个设备头状态同时匹配来源和 native 派发观察。该次只向 loopback 发出一个 GET，返回 204，不带凭据，不执行 SDK challenge 或远端业务。

`12:00:42Z` 完成 Python `#4605` 的原 SDK VM 与本机传输重放：缓存 SDK 与来源一致，实际执行 requirements VM 后，环境与构建同时匹配来源的 requirements、solve 两份观测；28 项已知显式设备头经过 7 次真实 wreq 本机请求，来源、派发和接收结果均匹配。来源密文行摘要保持不变，外部请求为零，服务端 challenge solve 没有重放。

以上证据限定于实际观测到的 VM 字段和显式设备头。它们不证明认证主机上的完整 HTTP wire、完整 TLS 握手或真实改密成功。后续冷却详情修复会再次改变 Rust 构建指纹；`#4606` 继续绑定原 `b250d61d`，不得改写为新二进制的注册或验收证据。

## 邮箱验证与投递对照

下列时间均为 2026 年 11 月 28 日 UTC。官方浏览器在 `11:28:59.603Z` 用 `#8718` 的已保存密码提交 `/api/accounts/password/verify`，收到 HTTP 200，下一页仍为 `email_otp_verification`。当前证据到达邮箱验证步骤，完整注册和可用会话仍待确认。

旧样本 `#8716` 使用同一个最终收件箱。它沿官方页面流程在 `11:32:20.533Z` 请求发码，`11:32:30Z` 在 INBOX 查到与地址精确匹配的邮件，相隔约 `9.467` 秒。兼容收件记录于 `11:32:37.770Z` 入库，来源验证通过。

截至 `11:43:24.748Z`，两个新地址在最终邮箱的 INBOX、All Mail、Junk、Trash 中均无目标邮件，raw、兼容收件记录、v2 和验证码事件也均为零。此时距 `18974` 首次发码响应约 `478` 秒。两个新地址的远端派发、转发和实际投递结果仍未知。

## 受管续跑的发码观察

受管 Python 续跑 Job `18974`、Task `536612`、Run `540028` 沿用 `#8718` 和资源 `2733`，沿注册续跑路径执行。`11:35:26.524Z` 捕获到首次 `GET /api/accounts/email-otp/send` 返回 HTTP 200 JSON，页面类型为 `email_otp_verification`，续跳指向 `/email-verification` 并带有 `auth_page`，页面载荷和服务端会话均记录 `email_verification_mode=passwordless_login`。该次请求的 `OpenAI-Auth-Page`、Sentinel 和 Sentinel SO 请求头均缺席，响应没有 `error` 或 `errors` 字段。此 Run 随后自然终态为 `email_otp_no_mail`。本次观测覆盖注册续跑，不计入原设备严格重放。

`11:43:00Z` 的只读检查确认本批三个 Job 和三个 Run 均处于失败终态。`18974` 的调试状态为 `completed`，`hold_until` 为空，该时点的未释放执行许可和有效账号租约均为零，另有一条无关的团队任务排队。`11:45:28Z` 逐条读回本批三个代理租约，状态均为 `released`，且均有 `released_at`。

## 旧正控样本的续跑与浏览器结果

`12:15:23Z` 再次只读核验 `#8716/#4598`，来源、生成器和当前 Python 完整构建均匹配。随后通过正常 `18970/retry` 创建 Job `18975`，沿用原邮箱资源，关联 Task `536389` / Run `540068`。它使用新的设备和会话，最终为 `email_otp_no_mail`，不构成原设备注册完成的证据。`12:18:26Z` 的物理标准文件夹、raw、兼容收件、v2 和 code 只读检查均未查到本轮目标邮件。

独立浏览器的旧 OTP 页面在 `12:22:55.511Z` 重发时返回 409 `invalid_state`，随后沿页面“重试”重新开始。新的 `authorize/continue` 请求在 `12:25:09.014Z` 返回 200 `login_password`，请求中的邮箱与本地 `#8716` 精确匹配。保存的密码在 `12:25:46.245Z` 验证时返回 401 `invalid_username_or_password`；再沿页面提供的忘记密码入口，在 `12:26:30.482Z` 发码返回 400 `username_not_found`。没有提交 OTP 或新密码。

该结果说明认证端当前不识别这个重置用户名。不能把此前收到 signup 验证码、密码创建请求接受或进入 OTP 页面，视为完整远端账号已经可用；`#8716` 当前不能承担真实严格改密验收。浏览器结果不回写为历史 `539900` 的响应，也不能推断另三个样本有相同根因。

## 真实验收的前置条件

现有 Turb 客户端仅允许从 Email Butler 的 `icloud_hme` 来源领用，两个新资源所属的地址族均没有已验证投递证据。截至 `11:36:02Z`，剩余 `92` 个 iCloud 候选及其地址族也都没有此类证据。Oracle 现有授权范围为只读，其他 provider 仍被该客户端的授权配置拒绝。

可靠的后续验收需要可验证实际收件的邮箱资源。使用 Cloudflare 来源的验证方案仍待用户授权。取得可用资源后，分别用当前 Python、Rust 内核完成自然注册，确认账号可用并核对同源快照，再完成严格改密、新密码登录、凭据读回和业务身份核验。

## 本地证据

脱敏记录位于 `logs/run/diagnostics/device-profiles-p3-20261128/`。

- `acceptance/24491-import-verified-sanitized-20261128T111455912954Z.json` 与 `acceptance/24491-current-sample-bindings.json`
- `acceptance/24491-current-capture-coverage.json` 与两条注册 Job 终态记录
- `acceptance/24491-root-rust-source-match.json` 与 `otp-investigation/rust-registration-4606-persisted-source-verification.json`
- `acceptance/24491-otp-current-python-20261128-network-20261128T113022Z.json`、`acceptance/24491-otp-investigation-20261128-network-20261128T113305Z.json` 与 `acceptance/24491-mail-controls-sanitized-20261128T114323302689Z.json`
- `otp-investigation/job-18974-first-send-sanitized-20261128T113658Z.json` 与 `otp-investigation/job-18974-send-contract-sanitized-20261128T113751Z.json`
- `acceptance/24491-current-acceptance-batch-terminal.json` 与 `acceptance/24491-current-proxy-release.json`
- `acceptance/24491-candidate-proofs-sanitized-20261128T113602424776Z.json`
- `acceptance/24491-rust-4606-strict-loopback.json` 与 `otp-investigation/current-4605-loopback-replay-20261128T120041Z.json`
- `acceptance/24491-existing-8716-resume-preflight.json`、`acceptance/24491-existing-8716-resume-submission.json` 与 `acceptance/24491-existing-8716-resume-18975-log-private.json`
- `acceptance/privateacceptance/24491-retry18975-mail-sanitized-20261128T121825197204Z.json` 与 `acceptance/24491-browser-8716-fresh-login-reset-sanitized.json`
