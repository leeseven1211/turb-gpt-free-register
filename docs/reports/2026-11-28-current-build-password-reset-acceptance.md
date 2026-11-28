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

## 邮箱验证与投递对照

下列时间均为 2026 年 11 月 28 日 UTC。官方浏览器在 `11:28:59.603Z` 用 `#8718` 的已保存密码提交 `/api/accounts/password/verify`，收到 HTTP 200，下一页仍为 `email_otp_verification`。当前证据到达邮箱验证步骤，完整注册和可用会话仍待确认。

旧样本 `#8716` 使用同一个最终收件箱。它沿官方页面流程在 `11:32:20.533Z` 请求发码，`11:32:30Z` 在 INBOX 查到与地址精确匹配的邮件，相隔约 `9.467` 秒。兼容收件记录于 `11:32:37.770Z` 入库，来源验证通过。

截至 `11:43:24.748Z`，两个新地址在最终邮箱的 INBOX、All Mail、Junk、Trash 中均无目标邮件，raw、兼容收件记录、v2 和验证码事件也均为零。此时距 `18974` 首次发码响应约 `478` 秒。两个新地址的远端派发、转发和实际投递结果仍未知。

## 受管续跑的发码观察

受管 Python 续跑 Job `18974`、Task `536612`、Run `540028` 沿用 `#8718` 和资源 `2733`，沿注册续跑路径执行。`11:35:26.524Z` 捕获到首次 `GET /api/accounts/email-otp/send` 返回 HTTP 200 JSON，页面类型为 `email_otp_verification`，续跳指向 `/email-verification` 并带有 `auth_page`，页面载荷和服务端会话均记录 `email_verification_mode=passwordless_login`。该次请求的 `OpenAI-Auth-Page`、Sentinel 和 Sentinel SO 请求头均缺席，响应没有 `error` 或 `errors` 字段。此 Run 随后自然终态为 `email_otp_no_mail`。本次观测覆盖注册续跑，不计入原设备严格重放。

`11:43:00Z` 的只读检查确认本批三个 Job 和三个 Run 均处于失败终态。`18974` 的调试状态为 `completed`，`hold_until` 为空，该时点的未释放执行许可和有效账号租约均为零，另有一条无关的团队任务排队。`11:45:28Z` 逐条读回本批三个代理租约，状态均为 `released`，且均有 `released_at`。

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
