# 密码重置 OTP 现象调查报告

日期：2026-11-28

状态：调查证据已冻结，包含官方浏览器发码、原物理邮箱只读核验和一次原租约取码对照；取码会推进接码服务内部缓存和事件。本轮未提交验证码或密码，未完成注册、改密或重新登录，也未修改生产源码、配置或部署。调查目标是区分自然注册发码、物理收件、接码入库、密码重置状态和历史 Run 的可证事实。下文 `Z` 为 UTC，上海时间为 UTC+8。

## 结论

- 账号 `#8716` 的官方 headed Chrome 自然注册链路可复现：`2026-11-28 09:38:44.614Z` 的 `POST /api/accounts/passwordless/send-otp` 返回 HTTP 200，带 Sentinel 与 `auth_page`，页面进入 `email_otp_verification`。随后同一原物理收件箱在 `09:38:53Z` 收到邮件，发码到物理收件约 `8.386s`；pipeline 于 `09:39:03.484Z` 推进该消息，距发码约 `18.870s`。运行时同用户验证显示来源 Ed25519 签名、严格发件人策略、收件人和投递身份全部匹配，并生成 v2 message/code event。
- `#8716` 后续手动从自然注册页面导航到 `/log-in/password`，再进入忘记密码，`09:45:13.991Z` 的 `POST /api/accounts/password/send-otp` 返回 `400 invalid_auth_step`。这证明 GET 页面能渲染不等于认证状态已转换为可改密状态；该对照不能回写成历史 Run `539900` 的 HTTP 结果。
- 账号 `#8717` 的官方 headed Chrome 自然注册发码在 `09:48:39.930Z` 返回 HTTP 200，带 Sentinel 与 `auth_page`，页面进入 `email_otp_verification`；先观察约 `302.219s`，再扩展观察至 `10:00:13.240Z`（上海 `18:00:13.240`），累计约 `11m33.310s`，原物理 INBOX/Junk、原始缓存、v2 message 和 code event 均无对应新投递。Apple 管理接口的两个会话均为 `icloud_session_expired`，这不能证明 alias 永久失效。`#8717` 与本地未归档母账号 `1628` 的 family、地址和物理收件箱绑定一致。
- 历史 `539900` 的 Python 200 仅能证明现有解析路径把该次响应判作可接受；冻结证据表明原始响应体未保留，响应字段、服务端 challenge ID、实际邮件派发和物理投递均未验证。Rust 历史两次逻辑成功同样是基于源码控制流推断，wire 尝试次数和响应体未知。因此不能把 `539900` 写成已确认业务发码成功，也不能写成已确认未发码。
- 两个目标在官方浏览器中都处于 `passwordless_signup`；冻结注册证据均记录 `password_create_http_status=200` 的 source-linked 密码创建请求接受里程碑，但均未完成 email OTP 验证、完整 signup 和完整 session/AT。该 200 不能等同于完整账号可用或改密成功，它们当前仍不具备直接强制执行完整 strict reset 的前提。

## 证据链

### `#8716`：自然注册可达，收件链路已证

官方 headed Chrome 独立 context 在 `09:38:44.614Z` 访问 `passwordless/signup` 自然分支，`passwordless/send-otp` 返回 200，响应包含 `continue_url`、`method`、`page` 和 `oai-client-auth-session`，页面类型为 `email_otp_verification`。这只能证明自然注册发码请求被当前浏览器观察到并接受，不能单独证明服务端已创建可用于改密的 challenge。

物理只读 IMAP 观察到原收件箱在 `09:38:53Z` 收到对应邮件，随后 pipeline 在 `09:39:03.484Z` 推进该 UID。运行时同用户的 receipt 校验确认：

- 原始头部、OTP 摘要和收件证据摘要绑定一致；
- Ed25519 来源签名有效，`source_verified=true`；
- strict sender policy、完整收件人证据和投递 mailbox/UID/message identity 均匹配；
- 候选数量为 1。

随后在 `09:43:43–09:43:49Z` 独立调用原 lease 的 `/code`，得到 `matched`，于 `09:43:47.704Z` 创建 v2 message、`09:43:47.711Z` 创建 code event。它们与 `09:39:03.484Z` 的 pipeline 入库是不同步骤。这条链路足以证明本次自然注册邮件从物理收件到接码入库可达，不能补证历史密码重置 Run 的 challenge 或发码状态。

同一浏览器随后手动导航到 `/log-in/password`，页面能够渲染密码页并进入忘记密码，但 `password/send-otp` 在 `09:45:13.991Z` 返回 `400 invalid_auth_step`。该结果说明自然注册分支、登录分支和密码重置分支的状态机不能靠页面 GET 互相替代。

### `#8717`：自然注册请求可达，收件未形成证据

`#8717` 在 `09:48:39.930Z` 的自然 `passwordless/send-otp` 返回 HTTP 200，带 Sentinel 与 `auth_page`，进入 `email_otp_verification`。截至 `09:53:42.149Z`，先完成约 `302.219s` 的观察；随后扩展至 `10:00:13.240Z`（上海 `18:00:13.240`），累计约 `11m33.310s`：

- 原物理 INBOX/Junk 没有目标完整地址或母 family 的新投递；
- 原始 mailbox cache、v2 message 和 code event 均为 0；
- 两个 Apple 管理会话读取 alias 均返回 `icloud_session_expired`。

`#8717` 的 parent binding 记录显示 target family、`icloud_parent`、legacy account 和 source/address/legacy 物理 mailbox 一致；本地母账号 `1628` 存在且未归档。冻结浏览器资料还记录了 `1628` 在 `09:54:37.867Z` 的自然 `passwordless/login` 发码请求返回 200；截至 `10:00:13.240Z`（335.373 秒），共享原物理 INBOX/Junk 和同母 family 的 raw cache 仍无新增目标记录。同期 v2 message 和 code event 为 `#8717` 原 lease 的计数，没有查询 `#1628` 的独立 lease。父子地址对照不支持把问题单独归为 `+tag` 不支持，也不能证明 alias 永久失效。

同一物理收件箱仍有其他 OpenAI 邮件，pipeline 也未显示全局停止。因此当前证据支持“`#8717` 本次目标投递未形成可读收件证据”，不支持“整个邮箱服务停止”或“Apple alias 已永久损坏”。

## 历史 Run 的判定边界

`sender-evidence-frozen-20261128T094233669205Z.json` 明确记录：

- Python `539900` 的 HTTP 200 是依据当前 200 contract 的控制流推断；原始响应未保留，响应字段未知，server challenge、email dispatch 和 physical delivery 未验证。
- Rust `539858` 的两次逻辑发码成功也是源码控制流推断；wire attempt count、原始响应字段、auth page 和 server challenge 均未知。
- Python/Rust 的 sender 逻辑可把空 JSON 或 error object 作为成功路径继续执行，因此“解析接受”不能替代“业务发码回执”。

因此 `539900` 当前应记录为：

`stage=wait_otp`、现有解析路径判接受、历史原响应未保留、业务发码未确认、未提交密码 mutation/action、未进入最终密码提交或新密码认证。

不能从历史 `butler_transport_timeout`、`password_reset_otp_mailbox_unavailable` 或最后一次 `retryable` 标签单独确认是接码传输、服务端抑制、状态机、worker 上下文还是其它原因。

## 注册续跑与 strict 边界

`registration-retry-boundary-frozen-20261128T095414375722Z.json` 记录：

- Python 注册续跑复用保存的候选，但每次运行生成新的 fingerprint、transport cookie jar 和当前设备；原注册 snapshot 只作为不可变证据，未作为 runtime input，因此不满足 strict 原设备重放。
- Rust 当前 managed resume 不支持同源 resume；带已有密码的 native 入口会回退 Python，不能宣称 Rust strict。
- 当前续跑可能重新进入注册密码分支或 profile create 分支，不能以“只补 OTP”作为执行保证。

`#8716` 原 Job `18967` 有源码关联的密码创建接受回调，按当时控制流推断 HTTP 200，原 Run 还记录过 `request_unknown` 文案。`#8717` 原 Job `18971` 有 native `user/register` 200 里程碑并进入两轮等码，没有显式 `request_unknown` 终态；第二次 resend 未核对 HTTP 状态。两账号均未完成 email OTP 验证、完整 signup 和完整会话。这些里程碑不等于完整账号可用；因此建议先完成自然 signup 的可用性验收，再讨论 strict reset。新设备或跨内核 fallback 不得在报告中标为同源 strict。

阶段识别还存在一个需单独修正的静态缺口：密码入口 helper 默认 `allow_standard_route=True`，在找不到 `/log-in/password` 链接时会直接 GET 标准密码路由。该行为说明当前阶段选择可能越过页面链接事实，但不能据此证明历史 `539900` 走过同一分支。

注册发码实现也与官方浏览器自然链路不同：冻结证据显示 Python 注册首发仍使用 `GET /api/accounts/email-otp/send`，其结果/兜底 `false` 未必阻止后续等码；本次官方浏览器自然首发是带 Sentinel 的 `POST /api/accounts/passwordless/send-otp`。Rust 注册重发只检查 transport `Result`，可能忽略非 200 HTTP 响应。这些是当前静态核验缺口和后续检查点，不能单独写成历史 `539900` 或本次注册无信的根因。

### 当前原线路诊断的限制

上海 `2026-11-28 18:15:37–18:15:39` 的一次诊断以已部署 `1068bad5` 读取 `#8716/#4598`：账号、原注册 Job、快照、构建和原代理绑定均通过，但原代理已 `released` 且过期，故在任何出站请求前返回 `original_registration_proxy_expired`。`requests=[]`、显式发码次数为 0，数据库事务只读，没有领取新代理或改写原任务。这只说明当前无法沿该原线路复现响应，不解释历史失败。

## 原因分类

| 类别 | 当前结论 |
|---|---|
| 已证原因/事实 | `#8716` 自然注册发码、物理收件、pipeline 入库和签名绑定成功；手动切换到登录/重置分支后收到 `invalid_auth_step`；`#8717` 自然发码请求返回 200 但观察窗口内没有收件证据 |
| 仍未分开的原因 | `#8717` 本轮邮件未进入已核对的原物理收件箱；尚不能区分 OpenAI 实际派发与 Apple 接收/转发。接码读取时序或 worker 上下文仅属于历史 `wait_otp` 的待核项，不能解释本轮原箱无投递 |
| 未证事实 | 历史 `539900` 原始 HTTP/body、服务端 challenge 是否创建、邮件是否派发、物理邮件是否到达、`wait_otp` 的底层根因 |

## 后续建议

以下是证据冻结时的建议。后续用户确认无需更新 Apple Cookie，已改为继续核对同一最终邮箱；All Mail/Trash 增量检查及有证据的改密代码修复见[后续报告](2026-11-28-password-reset-send-contract-fix.md)。历史响应仍不能补造。

1. 先保证两个账号完成自然注册并得到完整 session/AT，再把它们作为密码重置验收样本；不要对尚未完成 signup 的样本强制执行完整 strict reset。
2. 修正 Python/Rust `send-otp` 判定和诊断：保留 HTTP 状态、响应 body schema、challenge/page state 和可关联的服务端标识；空 JSON 或 error object 不应直接等同于业务发码成功。
3. 选择执行阶段时使用自然浏览器状态和实际 `auth_page`/challenge 事实。仅能 GET 到密码页不代表可以从 signup 分支切换到 reset。
4. 修正阶段识别 helper 的标准路由兜底，并让 Python/Rust 注册发码路径保留并校验实际 HTTP 状态；这些修正需与自然浏览器的 Sentinel/`auth_page` 事实对齐。
5. `#8717` 在再次向 source mailbox 发码前，先完成 Apple live 管理核验；`icloud_session_expired` 只代表管理会话不可读，不等于 alias 永久失效。
6. 不无条件重复发码。针对 `#8717` 的下一次对照，先确认该母 alias 的 live 管理状态，再做一次受控、可关联的发码验证。

## 证据索引

调查使用的脱敏/冻结资料位于本机 ignored 运行目录。root 执行的浏览器发码和 `/code` 验证可能推进内部 cache/code event；本文把这些动作作为观测事实单独标记，不将调查描述成全程无数据库写入。

- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/sender-evidence-frozen-20261128T094233669205Z.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/registration-retry-boundary-frozen-20261128T095414375722Z.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/browser-network-frozen-20261128T095959Z.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/physical-sanitized-20261128T094120Z.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/receipt-sanitized-20261128T094419Z.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/imap-sanitized-20261128T100009Z.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/upstream-sanitized-20261128T100012Z.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/protocol-send-diagnostic-result.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/8717-parent-binding-sanitized.json`
- `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/report.md`
- `output/playwright/otp-investigation-20261128/8716-official-reset-error.png`（仅本机截图，未纳入 Git）

原始邮箱、密码、OTP、Token、Cookie、完整地址和原始响应体均未写入本文。
