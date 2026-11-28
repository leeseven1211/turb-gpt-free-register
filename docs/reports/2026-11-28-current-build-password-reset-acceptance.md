# 当前构建的严格改密验收进展

2026 年 11 月 28 日，本机运行 `54d9dcee`，Rust 二进制 SHA256 为 `914d575e1c279aac6c7641d54e8706216e2604393dbbbe87edf0470f544a3e41`。本次又以最终部署的 Python、Rust 内核各尝试一个新的真实注册样本，两个样本均因未收到邮箱验证码结束。新的不可变注册设备快照已保存并核验，P3 的严格改密、新密码认证、凭据写回和业务接口验收仍待完成。[当前发布记录](2026-11-28-password-reset-cooldown-projection.md)

## 11 月 29 日收件复核（北京时间）

截至 00:06:11，共用最终邮箱有 6 条入站记录匹配 OpenAI 发件特征，最近一条在 00:05:55。00:10:56 复核同一批记录，其中 1 封解析出验证码，生成了 v2 收件记录和对应的验证码事件。该事件未匹配三个测试样本，汇总也未记录这封邮件所在的文件夹。

00:06:30 和 00:22:51 两次检查最终邮箱。两次均在收件箱读到 30 个邮件头，在“所有邮件”读到 32 个，两者有重叠。垃圾邮件和废纸篓当时均为空。`#8720`、`#8721` 的核查窗口从 11 月 28 日 21:01:20 开始，`#8716` 从 21:12:51 开始。三个样本在窗口内匹配的邮件头、原始入站、兼容收件、v2 收件和验证码事件均为 0。上游转发邮箱的文件夹不在扫描范围内。

从本地部署（11 月 28 日 20:42:06）到 11 月 29 日 00:55:56，按全部账号查询现行及旧版任务表，包含发布前创建、发布后启动、更新或结束的任务。`password_change` 和 `password_reset` 的任务、运行、终态记录和同任务 `completed_recheck` 均为 0。三个样本的最近发码请求都在邮箱修复前。修复后的按地址收件、Python 和 Rust 实际改密，以及用本次新密码重新登录均待验证。

11 月 29 日 00:57:06 按账号去重统计，本地 7,802 个账号中，6 个有 `registration` 快照，7,796 个缺少注册快照，覆盖率约 0.077%。最近会话和历史导入记录不计入该数。

同日，本地 Web 和 Worker 的运行版本均为 `54d9dcee`，`/healthz` 返回 200。00:19:39 的 `/readyz` 返回 503，数据库检查通过，Worker 心跳距检查仅 0.34 秒。17 个必需组件中，任务收尾 `settlement` 和历史清理 `task_retention` 返回 `component_error`。该状态能解释服务未就绪，现有记录未显示它与邮件投递有因果关系。

00:30:05 复查 Email Butler 已入库的邮件头和本地任务。从上次直接检查最终邮箱的 00:22:51 起，三个样本在远端邮件头索引中均无新增匹配，本地也无新任务。修复后的按地址投递仍缺一次带发码时间的新样本。

00:26:47 再次请求本地服务，`/healthz` 返回 200，`/readyz` 返回 503。历史清理日志在前一晚 23:55:59 记录了 6 个待重新核验的归档片段，当轮删除 0 条，调度器登记等待续扫。心跳将该状态统一显示为 `component_error`。另在 00:20:47 的任务收尾快照中，有 1 项清理扫描待核验，回调、资源释放、结算和许可释放四个阶段的计数均为 0。现有记录不能区分具体哪次底层操作导致扫描待核验。

## 最终部署构建的真实采集

本批通过既有 Email Butler 导入入口取得两个独立 iCloud 资源。导入回执、租约归属、本地邮箱池和收件绑定的全部只读校验通过；开始前本地可领库存为零，导入后可领资源恰好为本批两份。两次注册均经正常 `/api/jobs` 入口提交。

| 驱动 | Job / Task / Run | 账号 / 邮箱资源 / 注册快照 | 终态 |
|---|---|---|---|
| Python `protocol_oss_2` | `18976` / `536696` / `540113` | `#8720` / `2735` / `#4607` | `email_otp_no_mail` |
| Rust `sentinel_rs` | `18977` / `536713` / `540130` | `#8721` / `2736` / `#4608` | `sentinel_rs_otp_timeout` |

`13:13:06Z` 的独立只读核验确认，两份快照均可解密，摘要、账号、邮箱、设备 ID 和原注册来源绑定通过，第二个只读连接中的密文和摘要均保持不变。Python 的 9 项源码完整清单、已安装 wreq 和生成器版本与来源匹配；保留 40 个原始设备字段、7 条 HTTP 派发观测、91 项设备头状态，来源 requirements VM 可用。Rust 的完整 33 项源码清单与最终二进制匹配，指纹为 `sha1:935561ba243eccc4a59478f23764dd784995e99c`；保留 35 个原始字段、11 条 HTTP 派发观测、121 项设备头状态和原 VM 观测，`timezone_iana` 明确为未观测。两份快照状态仍为 `partial`，来源绑定不等于完整注册或严格业务验收通过。

`13:18:41Z` 完成当前二进制对真实来源 `#4608` 的本机重放。35 个原始字段、设备 ID、构建、生成器、档位和已知 VM 设备事实均与来源相等；来源两次 authorize 的 22 项设备头状态，与重放派发和本机接收的 11 项状态一致。仅执行一次无凭据的 `127.0.0.1` GET，返回 204，源快照密文和摘要未变。该 probe 的 VM 状态为 `configured_vm_not_challenge_execution`，没有重新执行来源 SDK challenge、认证站请求或完整 TLS 握手，也没有执行注册、发码或改密。

`13:19:38Z` 的全量只读覆盖率统计为：账号 `7,802`；注册快照 `6` 行、覆盖 `6` 个账号；缺少注册快照行的账号 `7,796`；操作快照 `4,603` 行、覆盖 `4,599` 个账号，其中 `legacy_import` 为 `4,597` 行、覆盖 `4,597` 个账号。共 `4,609` 行快照均可解密。两份新账号均有本地密码字段，均无 AT、完整 session 和可读未过期协议会话；这些是存储存在性检查，不能证明远端密码可用。

`13:12:58.914Z` 的数据库只读快照中，两个地址自 `13:01:20Z` 起的 raw、兼容收件、v2 和 code event 均为零。物理邮箱的完整只读头部检查于 `13:13:56.712Z` 结束，INBOX、All Mail、Junk 和 Trash 均未发现目标地址、母地址或同地址族邮件；source、地址、配置和管道绑定校验均通过。远端实际派发和转发环节仍缺直接证据，不能据此断言验证码已经发送或邮箱永久失效。

以下章节保留前次 `24491ba7` / `b250d61d` 的历史样本、重放和浏览器结果。[前次发布记录](2026-11-28-password-reset-send-contract-fix.md)

## 前次构建的真实采集与样本状态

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

最终部署构建的两份新增 iCloud 资源也已按正常入口尝试，仍未收到验证码，结果见文首。另通过原 `#8716` / Job `18975` 的正常重试入口，显式选择 `roxy`、关闭 debug，于 `13:12:51.150006Z` 创建 Job `18978` / Task `536389` / Run `540164`，用于同一已验证收件邮箱的指纹浏览器对照。该次也以 `external.email`、`email_otp` 阶段失败。它使用新设备和会话，不构成原注册设备严格重放。

本轮 Roxy 逐条网络记录显示，邮箱阶段的 `POST /api/accounts/passwordless/send-otp` 返回 200，随后页面进入 `/create-account/password`，密码提交对应 `password_create` 回执和 `POST /api/accounts/user/register` 返回 200，之后进入邮箱验证码页。没有 `/password/verify` 的证据，因此不能将日志中的 `resume_login` 名称或进入 OTP 页面解释为保存密码已经登录成功。数据库截至 `13:21:02.117Z` 的 raw、兼容收件、v2 和 code event 为零；物理邮箱检查于 `13:21:04.366Z` 结束，同样无目标、母地址或同地址族邮件。

浏览器清理日志记录 `13:19:15.619Z` 关闭、`13:19:16.520Z` 删除本轮环境；`13:27:09.907Z` 的 Roxy 连接列表返回成功且为空。环境删除后无法再按原 profile 做独立列表核验，清理结论范围为日志和当前连接状态。三个本轮任务的终态、许可和资源在 `13:27:02Z` 已只读核对：有效账号租约与未释放执行许可均为零，三个代理租约均已释放；该结论仅限本批任务，不代表全局队列为空。

可靠的后续验收仍需要完整注册且可验证实际收件的同源账号。Cloudflare 来源方案仍待既有授权问题回复，尚未修改策略。取得可用样本后，分别完成严格改密、新密码登录、凭据读回、业务身份核验和同任务只读复验。

`13:21:41Z` 的上游只读库存核查确认，当前授权虽允许 `primary` 和 `plus_alias`，可领 iCloud 资源实际为 primary `0`、plus_alias `90`。`4,266` 个 primary 中，`3,694` 个已有同服务活动租约、`56` 个被 `new_only` 历史使用条件排除，其余 `516` 个来源或生命周期不可用、或被现有条件过滤。Turb 正常导入预览仅支持 provider 和数量，不能指定 primary；本次未更改权限、租约和分配条件，也未继续随机领用剩余 plus 地址。

## 本地证据

脱敏记录位于 `logs/run/diagnostics/device-profiles-p3-20261128/`。

- `acceptance/54dfinal-import-verified-sanitized-20261128T130112872313Z.json`
- `acceptance/54dfinal-source-verification-readonly-20261128T131306311447Z.json`
- `acceptance/54dfinal-rust-4608-strict-loopback.json`
- `acceptance/54dfinal-coverage-readonly-20261128T131943018903Z.json`
- `acceptance/privateacceptance/54dfinal-mail-sanitized-20261128T131355988409Z.json`
- `acceptance/privateacceptance/54d-primary-hme-inventory-readonly-20261128T132140202390Z.json`
- `acceptance/privateacceptance/54droxycontrol-mail-sanitized-20261128T132102908065Z.json`
- `acceptance/privateacceptance/roxy18978-final-local-readonly-20261128T132709907518Z.json`
- `acceptance/privateacceptance/54dfinal-union-delayed-mail-sanitized-20261128T133313822561Z.json`、`acceptance/privateacceptance/54dfinal-union-delayed-mail-sanitized-20261128T160629695542Z.json`
- `acceptance/privateacceptance/54dfinal-union-delayed-mail-sanitized-20261128T162249728679Z.json`
- `acceptance/privateacceptance/mail-control-aggregate-20261128T161055Z.json`
- `acceptance/54dfinal-batch-terminal-readonly-20261128T132702428196Z.json`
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
