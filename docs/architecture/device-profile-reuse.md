# 设备画像复用与协议改密方案（2026-11-27 修订）

> **P1 已完成。P2/P3 的采集、不可变快照、来源内核重放、Rust bridge/reset 和受管入口已实现并本地部署。** 本地运行修订为 `54d9dcee0efbe030b0af0e9e3da30e6f0ed12416`，Rust SHA256 为 `914d575e1c279aac6c7641d54e8706216e2604393dbbbe87edf0470f544a3e41`。Python 和 Rust 的真实严格改密、新密码重新登录及业务验收仍待完成。
> 本次发布的 Python 定向回归为 `321 passed/2,881 subtests`，另有 `8 passed/8 subtests` 独立数据库验证，Rust 完整离线测试为 `145 passed`。Web/Worker PID 为 `94808/94769`，已核验 release、native SHA、监听端口、健康、就绪和登录。旧 Rust 快照 `#4599/#4606` 与当前构建指纹不匹配，继续绑定各自的原构建。当前 Rust 构建的严格业务验收需要对应构建的真实注册快照。代码未推送远端，Oracle 未部署。[冷却修复与发布报告](../reports/2026-11-28-password-reset-cooldown-projection.md)
> 历史发布 `24491ba74b952f9d70f8951ac355f18401fe825c` 使用 Rust 二进制 `b250d61d2ced19dc018d7e7f98fdc346fdf2b5cd6c97ebf6a429782c13dcdc89`，Web/Worker PID 为 `70338/70306`。该版本的 Python 定向回归为 `126 passed/271 subtests`，Rust 完整离线测试为 `144 passed`。快照存储、本机 TLS 条件结构、VM 观测和 OTP 结果按原版本记录。[发码判定及历史发布报告](../reports/2026-11-28-password-reset-send-contract-fix.md)
> 本文取代旧稿中的“三部分必须全部完成才能改密”“入库归一”和“未知结果必须人工对账”等约定。注册主流程的具体改动仍须另行说明并获得确认。

## 0. 目标、分层与交付范围

目标是让已有账号完成一次可恢复的改密：邮箱验证码重置后，明确使用新密码重新登录，保存新密码、新 AT、完整会话与 Cookie，并确认保存后的凭据能够访问业务接口。

设备采集、设备重放和改密操作仍按职责分层，但完整历史画像治理不再是首版改密的前置条件。

| 阶段 | 内容 | 边界 |
|---|---|---|
| P1：协议改密闭环 | 沿用现有操作入口和驱动配置，补齐重新登录结果写回、业务核验、检查点恢复与邮箱错误分类 | **实现、定向回归与本地真实验收已完成**；不改注册流程，不要求历史账号先达到完整 L2 重放条件 |
| P2：真实画像采集 | 区分不可变注册快照与最近操作快照，保存真实来源、HTTP 与 VM 环境事实 | **Python 账号 `#8716/#4598` 与 Rust native 账号 `#8717/#4599` 的真实采集均已入库**；前者停在邮箱 OTP，后者经历两轮等码后 `sentinel_rs_otp_timeout`，均不能写成完整注册成功 |
| P3：严格重放与 Rust 改密 | 在证据完整的画像上验证重放，再接入 Rust 改密执行 | **代码和受控证据已落地**；完整 TLS/SDK challenge、真实账号改密和业务核验仍待验收，不把普通成功称为完整重放 |

P1 基于现有实现完善，不另建调度系统、密码状态机或通用认证框架。Roxy 改密保持现行行为；不把本设计扩大为注册自动改密、换绑邮箱或其他账号操作的重构。

## 1. 已核实事实及结论范围

### 1.1 设置页与接码路径

2026-11-27 的一个本地协议注册账号样本：

1. 设置页“账户安全与登录 → 密码 → 更改”会进入身份验证。
2. 初始邮箱验证页可选择“使用密码继续”。
3. 旧密码和原有 TOTP 都通过后，仍进入仅提供邮箱验证码的页面。
4. 现有协议 `send-otp → email-otp/validate → password/reset` 路径实际改密成功。

P1 使用已经验证的接码重置路径。该样本不支持“只凭旧密码即可完成改密”；候选端点 GET 返回 404 也不能独立证明所有账号、设备或灰度策略都不存在其他入口。没有邮箱可用性的账号，本阶段不承诺能完成这条路径。

### 1.2 改密、旧凭据撤销与重新登录

同一账号的完整实验结果：

| 场景 | 观察 | 意义 |
|---|---|---|
| 改密前，旧 AT 访问业务接口 | 200 | 旧 AT 当时可用 |
| 改密请求 | 最终 reset 返回 200，随后新密码明确认证成功 | 改密已完成，密码事实可以确认 |
| 改密后，旧 Cookie 请求 `/api/auth/session` | 仍为 200，并有用户信息和旧 accessToken | session 200 不足以证明业务登录有效 |
| 同一旧 AT 再访问业务接口 | 401，明确 `token_revoked` | 旧业务 Token 已被撤销，并非自然到期 |
| 无旧 Cookie 的独立浏览器使用新密码与 TOTP 登录 | 密码验证成功，业务接口 200，身份一致 | 新密码与新登录凭据实际可用 |

本次实验没有测量所有旧 Cookie 的撤销时刻，也不据此承诺所有账号的行为完全相同。流程应直接使用新密码重新认证，不依赖旧 Cookie 会在何时失效。

另有一个实际遗漏：现有改密任务确认了新密码，但普通账号字段中的 AT/session 仍保存旧值；实验中额外执行一次刷新 AT 才补齐。**P1 必须把这段写回纳入同一次改密操作的收尾。**

### 1.3 设备画像与冷却

历史样本提示更换认证环境可能与 `sensitive_action_cooldown` 有关，但样本不足以证明设备变化是唯一触发原因，也不能承诺画像复用后不会冷却。

本轮源码和离线实验已确认：

- 协议注册使用独立上游画像完成认证，成功后才合并到本地 `session.browser_profile`；存档可能混入本地占位字段。
- 协议注册的 Sentinel JS 实际返回 Intel/D3D11 WebGL；存档中的 Apple WebGL 不能倒推为注册实际发送值。后处理读取混合画像是另一条行为边界。
- 高熵 `sec_ch_ua_*` 留空是默认不发送的设计；真值在 `ua_*`，不等于 HTTP 已发送空头。
- Rust 的 `python_profile()` 投影包含 NVIDIA WebGL、部分屏幕/窗口高度；实际 VM 是 Intel/D3D11，尺寸也有差异，不能直接作为原始环境快照。

## 2. P1：改密闭环

### 2.1 执行上下文

使用现有账号操作任务、入队时冻结的配置和账号租约。改密路径由 `ACCOUNT_PASSWORD_DRIVER` 选择，重新登录沿用现有明确配置的刷新驱动；每段记录实际驱动，不将它们描述为已经实现同内核严格重放。

优先复用与当前账号、邮箱绑定的可用会话和设备资料。缺少完整注册画像、历史构建版本或 L2 证据，不新增普通改密与批量重跑禁令。不可恢复的资料要明确记录，不以新生成字段冒充旧设备事实。

同一执行在选定路径内保留设备参数和代理；需要切换认证上下文时隔离旧登录 Cookie，保留设备信息。不得为了跳过密码验证而复用旧认证态，也不得以设备参数相同推断服务器一定认定为同一设备。

### 2.2 正常执行顺序

先按第 3 节恢复检查点；下列顺序只用于尚需重置密码的正常路径。密码已确认的收尾直接进入凭据恢复与业务核验，不重新发送重置验证码；仅在重新登录实际要求邮箱验证时调用原取码能力。

```text
检查邮箱资源和现有认证上下文
  → 接码重置密码
  → 使用候选新密码重新登录，按需完成原有 MFA
  → 核验明确的密码认证证据与账号身份
  → 确认密码检查点并保存正式密码
  → 保存本轮新 AT、完整会话和私有 Cookie
  → 用保存后的 AT 调用只读业务接口并核验身份
  → 确认本地写回与业务可用，任务完成
```

改密前确需登录时复用现有登录能力。已有会话可减少重复登录；会话 200、AT 存在或 JWT 尚未过期，都不能单独作为业务可用性证据。网络故障、限流和安全校验分别分类，不伪装成会话失效而反复登录。

改密后的登录必须实际提交本轮候选密码。Cookie 自动回调、`existing_session`、`session_cookie` 或纯邮箱 OTP 成功不能替代密码认证证据。已有 TOTP 继续按原账号处理，不创建或更换 MFA。

对于 v1/legacy 账号，改密后的密码验证阶段显式调用现有 `protocol_v2`；这只限定改密后的密码认证与验证阶段，普通 AT 刷新继续沿用原有驱动、步骤和调用顺序，不改变普通刷新行为。

`password_driver=protocol` 与 `at_refresh_driver=browser_roxy` 的组合尚未完成本地真实验收。若复用已登录的 Roxy Profile 而没有明确的本轮密码提交与认证证据，必须拒绝报告改密成功；这条验收要求不改变 Roxy 默认行为。本轮验证范围限定为 protocol reset 与当前配置的 Rust 路径，不能据此宣称所有驱动组合已通过。

### 2.3 P1 协议重置步骤

| 步骤 | 请求或动作 | 要求 |
|---|---|---|
| 1 | `GET https://auth.openai.com/reset-password` | 使用本轮认证上下文，确认页面/认证阶段 |
| 2 | `POST /api/accounts/password/send-otp`，body `{}` | 每次发码前记录时间锚点，邮箱身份来自当前上下文 |
| 3 | 通过原邮箱适配器取码 | 复用原租约、收件身份、邮件证据与去重能力 |
| 4 | `POST /api/accounts/email-otp/validate` | 按实际回执处理错误、MFA 或下一步 |
| 5 | 按可信 `continue_url` 导航 | 将现有认证 URL 校验接入本路径，不任意跳转 |
| 6 | 准备并持久化新密码候选 | 沿用已有候选；保存失败不派发最终写请求 |
| 7 | 获取 `password_reset` Sentinel，提交 `POST /api/accounts/password/reset` | 最终请求前校验执行租约并持久化 `started` |
| 8 | 用新密码重新登录 | 隔离会绕过密码校验的旧认证态，取得完整新会话 |
| 9 | 确认密码、保存新凭据并做业务核验 | 满足 2.4 的全部完成条件 |

正常请求主序列、密码认证、完整写回和业务核验已经通过本轮本地真实任务验收；中断恢复通过隔离测试验证，本轮未对真实任务注入进程中断。未实测的 settings 内部请求序列不作为已知契约，认证返回的具体分支继续由已有登录流程处理。

### 2.4 密码确认、凭据写回与任务完成

三个事实分开记录，但使用现有 checkpoint、Run 阶段、远端回执和本地读回机制，不建立第二套持久化状态机：

| 事实 | 确认条件 | 后续失败的处理 |
|---|---|---|
| 新密码已确认 | 明确的新密码认证成功，完整新会话身份匹配目标账号，密码检查点提交成功 | 不回退密码事实，不生成另一候选 |
| 新登录凭据已保存 | 普通账号 `access_token`、完整 `chatgpt_session` 及 `account_protocol_sessions` 私有 Cookie 已写回并读回一致 | 保留已完成部分，按缺失阶段补写 |
| 整体任务完成 | 上述写回完成，保存后的 AT 访问只读业务接口成功且身份一致 | 否则记录具体失败阶段，允许重跑收尾 |

优先复用现有刷新 AT 的成功写回与私有会话保存路径。只在内存返回新 AT，或者只更新私有 Cookie 缓存，均不算完整写回。密码与关联 Attempt 的一致性继续由现有密码确认事务保护。

各仓储如不能在同一事务完成全部写回，应按明确顺序幂等补齐；任务在全部完成前不报成功。旧执行必须经过账号、邮箱、Run、执行 ID 和租约围栏校验，不能覆盖较新的密码或会话。

新密码一经确认，后续保存失败或业务核验失败都不改变 `confirmed`。任务摘要说明“密码已确认，凭据写回或业务验证未完成”；新执行可用已确认密码重新登录取得新凭据，不要求恢复上一次内存中的 Token，也不再次改密。

### 2.5 本地真实闭环验收

2026-11-27 本地应用版本 `dc43d65e` 已完成一次受管任务/API 的真实闭环验收。账号 `#8714` 的 `task536056` / `run539466` 在 `2026-11-27 20:25:33+08` 完成 `send OTP → 新密码重新登录 → 密码、AT、完整 session 与私有 Cookie 保存读回 → 新 AT 业务身份验证`，最终 `completion_pending=false`。`verified.json` 确认密码和 AT 已变化、session AT 一致、`email/user/account` 身份匹配，仅有一项 `password_change`，没有额外 refresh 任务。详细回执保存在 ignored 的 `logs/run/` 运行资料中，以 `task536056`、`run539466` 和 `verified.json` 定位。

最终修订版 `3b8e312e` 上线后，同一任务的 `run539474` 于 `2026-11-27 20:57:02+08` 完成只读复验。密码与 AT 保持不变，没有新增任务、发码、重置或凭据写回阶段，身份与业务核验通过；结果为 `completed_recheck=true`、`completion_pending=false`，回执 `not_submitted` 表示本轮没有新的远端改密请求。复验失败也保留已完成的密码事实，具体失败由隔离测试覆盖。

账号 `#8713` 的 `task536034` / `run539464` 在 `send_otp` 阶段收到 `invalid_auth_step`；同账号原生浏览器携 `auth_page` 也得到相同拒绝，未提交新密码。该样本不称为封禁，也不宣称已经确认远端根因；它只作为错误边界和未完成结果记录。

## 3. 检查点、密码候选与重跑

### 3.1 沿用现有四态

以下是 P1 协议改密对既有四态的使用约定，不据此改变注册、补密码或 Roxy 的既有确认规则。

```text
prepared → started → confirmed
               └→ unknown → confirmed
```

- `prepared`：候选已加密保存，最终 reset 尚未派发。
- `started`：最终 reset 即将派发，执行归属已持久化；不等到响应返回才记录。
- `unknown`：请求可能已被接受，但未取得足够密码确认依据。
- `confirmed`：本轮候选已经明确认证并正式写回；不可逆退。

最终 reset 返回 200 后，仍需完成新密码认证；认证未完成时保留已经提交的事实。超时、断连、进程退出和停止都不能把已派发请求退回 `prepared`。不引入旧稿中的 `submitted` 替代既有存储契约。

### 3.2 候选生成

P1 为改密独立生成符合现有密码规则、且不同于原密码的候选；不要直接使用可能返回固定 `REGISTER_PASSWORD` 的注册密码生成器。注册配置与生成规则保持原样，不为本设计新增目标密码配置或 UI。

同一次恢复只生成一个候选。候选先持久化，再执行远端写入；候选、旧密码及 Cookie 不进入普通任务摘要或日志。生成策略应覆盖固定注册密码账号与再次执行改密的账号。

### 3.3 重跑与启动恢复

- 只有 `prepared`：继续使用原候选和原身份执行。
- 已为 `started/unknown`：新执行接管原候选，先明确验证候选；成功则确认并收尾。候选明确未生效时，可以用同一候选重新执行接码重置；网络或验证不确定时保留原事实，仍允许再次重跑。
- 密码已 `confirmed`、收尾未完成：只补重新登录、凭据写回和业务验证，不能再生成候选或重置密码。
- 账号邮箱、密码版本或执行归属真实冲突：报告具体冲突，不能覆盖并发产生的新事实。

必须让收尾任务与已确认的 recovery 保持可追溯关联。现有恢复读取主要返回未完成候选，不能因为它返回空就将“密码已确认但收尾未完成”误判为一次全新的改密。

这些恢复要求同时适用于显式批量重跑和进程重启后的既有任务恢复。未知结果不是必须人工逐号核对或禁止重跑的理由；不在失去响应时另生成密码。注册流程与邮箱租约的原有保护保持不变。

## 4. 邮箱、OTP、错误分类与并发

### 4.1 邮箱检查

首版仅使用完成改密所需的检查，复用已有适配器，不另建邮箱巡检服务：

| 结果 | 证据 | 行为 |
|---|---|---|
| 可用 | 原资源未明确过期，正常读取或正常返回无新邮件 | 继续发码、取码 |
| 明确不可用 | 已确认的过期、撤销、凭据失效或原身份缺失 | 当前执行按具体原因结束；资源修复后允许重新检查 |
| 暂时不可用 | 超时、网络异常、429、5xx | 分类为暂时故障，保留可重试能力 |
| 响应或适配问题 | 无法解析、格式不符合适配器契约 | 记录来源和具体格式错误，不把邮箱永久标记失效 |

`generic_api` 复用 `get_account_context`、`require_usable` 与原取码路径；`email_butler` 复用原长期租约、凭据与固定收件身份。没有新邮件的正常 pending 回执属于可读，不等于邮箱失效。未声明有效期的历史资源不猜 TTL。

检查可以与正常取码读取复用，不额外发测试邮件，不改领新邮箱或释放已关联资源。首版在本轮任务记录检查结果，不新增统一一小时失败缓存，不因临时故障写永久 `email_invalid`；显式重跑可以重新探测。

### 4.2 OTP 策略

- **每次实际发码前**记录 `after_ts`，再调用发码接口并按该时间等待邮件；不能等响应结束后才取时间，避免漏掉迅速到达的邮件。
- 等待和重发复用 `OTP_MAX_WAIT`、`OTP_RESEND_COUNT`。每次重发保留对应时间锚点、邮件去重和原收件身份。
- 验码被拒绝时按适配器保存的邮件事实与远端原因处理，采用有界重试；不无限提交同一旧码。
- 明确冷却时记录 `cooldownAction` 和远端提供的解除依据，本轮不立即重复；条件恢复后仍可重跑。不把每个 403 都认作冷却或账号停用。

### 4.3 错误与未知结果

复用现有错误分类；确需补充时扩展同一分类入口。错误至少携带 `stage`、具体 `cause_code`、可重试性和远端结果是否未知，不能统一落成无法定位的“改密失败”。

| 失败位置或证据 | 分类与恢复要求 |
|---|---|
| 邮箱明确过期/撤销/凭据失效 | 邮箱资源原因；不与暂时网络故障混合 |
| 邮箱超时、限流、服务错误、解析错误 | 分别保留来源、HTTP/传输/格式原因，允许后续重跑 |
| OTP 等待超时、验证码拒绝 | 保留取码或验码阶段与远端具体回执 |
| Butler 只读取码证据不足 | 账号 `#8717` 的三种 `since` 只读查询均为 pending/no_code；已排除本地时间窗口和去重过滤，但不能据此断言物理邮箱没有任何邮件 |
| 明确 `sensitive_action_cooldown` | 记录真实冷却原因，本轮停止重复派发 |
| reset 请求读超时、断连、无响应 | 传输原因 + 结果未知；保留同一候选，不禁止重跑 |
| 明确密码认证失败、MFA 失败、身份不一致 | 分别分类，不用会话 200 代替认证 |
| 密码确认事务失败 | 保留候选和远端证据，恢复后重新核验并提交确认 |
| 密码已确认，AT/session/Cookie 写回失败 | 已确认密码 + 具体待写回阶段，重跑只做收尾 |
| 保存后的 AT 业务 401/403/网络失败 | 区分 `token_revoked`、其他认证拒绝、安全拦截和传输故障，保留密码事实 |

“结果未知”描述远端事实是否确认，不是错误原因分类。诊断证据缺失时明确缺失发生的步骤和响应类型，不编造远端根因，也不强制人工对账后才允许重跑。

### 4.4 OTP 调查后的状态边界

2026-11-28 的浏览器与收件链路调查显示：账号 `#8716` 的自然 `passwordless/signup` 发码、物理收件、pipeline 入库和签名/收件绑定均已证实；同一自然注册 context 手动切换到 `/log-in/password` 后再进入忘记密码，`password/send-otp` 返回 `400 invalid_auth_step`。账号 `#8717` 的自然发码请求返回 200，但观察窗口内没有物理收件、raw cache、v2 message 或 code event；其母账号 `1628` 的自然 login 发码也返回 200，335.373 秒观察后仍无对应新增记录。Apple 管理接口的 `icloud_session_expired` 只说明管理会话不可读，不能证明 alias 永久失效。详见 [OTP 调查报告](../reports/2026-11-28-password-reset-otp-investigation.md)。

历史 `539900` 的原始响应体未保留，Python/Rust 只能证明当时 sender parser 按控制流判接受；server challenge、实际邮件派发和物理投递未确认。空 JSON 或 error object 不能作为业务发码成功证据。两个官方浏览器样本仍处于 `passwordless_signup`；冻结注册证据均记录 `password_create_http_status=200` 的密码创建请求接受里程碑，但均未完成 email OTP 验证、完整 signup 和完整 session/AT，该 200 不等于完整账号可用。注册续跑生成新设备或回退 Python 时，也不能标为同源 strict。应先完成这两个样本的自然注册验收，不无条件重复发码。用户确认同一最终转发邮箱且无需更新 Apple Cookie；后续继续以实际最终收件证据调查，不要求恢复管理会话。

后续已修复改密明确负 200、精确重置页落点和 Rust 底层发码重试，并取得 `#8714` 官方浏览器正常 reset send 结构对照。该修复没有改变注册或共享入口阶段选择，也不使旧 Rust 快照自动兼容新构建。测试、收件增量与发布边界见[发码判定修复报告](../reports/2026-11-28-password-reset-send-contract-fix.md)。

### 4.5 并发与观测

接入现有共享调度和 `ACCOUNT_PASSWORD_CHANGE_WORKERS` 类型并发；同账号由已有 `openai_interactive` 租约串行。删除旧稿“改密全局并发默认 1”，不增加隐藏 semaphore、独立 worker 池或第二套账号锁。

沿用 Run 阶段、远端回执和本地读回记录：密码确认、账号 AT/session 写回、私有 Cookie 保存、业务核验分别可见。摘要可记录驱动、画像来源、步骤、HTTP 状态与具体错误，不输出密码、完整 Token、Cookie 或带凭据的代理。

## 5. P2：真实画像采集与存储（实现已落，真实业务待验收）

### 5.1 两类快照

| 类型 | 含义 | 更新规则 |
|---|---|---|
| 注册快照 | 注册内核本轮实际使用的设备结构及环境事实 | 取得后保留原始值，不被刷新、改密或后处理覆盖 |
| 最近操作快照 | 最近一次认证操作实际采用的设备资料、内核与观测结果 | 可以更新，不能冒充注册快照 |

现有 `account_device_profiles` 是按账号覆盖的最近画像表；`extra_json.browser_profile` 也可能包含注册结束后合并的字段。二者均不能直接升级为“不可变、完整真实的注册快照”。

注册快照已独立保存于 `account_device_snapshots`：注册行按账号、规范化邮箱和注册类型保持不可变，设备事实加密保存并以摘要校验，最近操作快照另行追加。快照仓储校验账号与邮箱绑定，读回时校验密文、摘要和来源；旧 latest/JSON 资料只能作为 `legacy_import` 操作证据，来源未知不补造注册快照，也不把未知资料升级为可信原注册画像。

### 5.2 逻辑采集字段

| 字段 | 约定 |
|---|---|
| `capture_kind`、`operation` | 注册采集或操作采集，及 registration/refresh_at/password_reset 等用途 |
| `registration_driver` | 账号真实注册驱动，历史未知保留未知 |
| `profile_driver`、`profile_source` | 当前画像实际来源内核与原始输入/运行环境/后合并/历史回填等来源，不能从注册驱动自动复制 |
| `kernel_build`、`generator_version` | 实际构建和生成规则；需能区分代码修订及锁定依赖，不能仅靠 Cargo `0.1.0`；未知不补写当前版本 |
| `device_id`、`emulation` | 本次实际使用的设备 ID 和传输档位，不用新 UUID 代替历史值 |
| `raw_payload`、`captured_fields` | 明确选定设备字段后原样保存，列明投影范围，不承诺完整 74 字段一字不删 |
| `http_observation` | 实际 UA、语言和 Client Hints 的发送状态及观测范围 |
| `vm_observation` | 实际 navigator、screen/window、WebGL、语言和时区等环境事实 |
| `captured_at`、`observation_status` | 采集时间、完整/部分/未观测，未知不能当作一致 |

“原样”指设备字段选定后保留各值，不归一、不补值。Cookie、Token、OTP 和 `react_*` 等请求/会话数据不混入设备结构；认证会话继续由私有会话仓储保存。查询所需 family/OS 可以单独派生并注明依据，不能反写原始画像。

HTTP 和 VM 分别记录。高熵真值与请求头发送状态至少区分“未发送、发送空值、发送具体值、未观测”；必要时标明站点和请求类别，不能用一个会话级布尔值推断所有请求。VM 的 GPU、窗口尺寸来自实际环境，不按 OS 猜测。

### 5.3 采集边界与历史资料

- 协议驱动：保留真实上游生成结构，并区分上游实际 JS/HTTP 环境与成功后本地合并对象。
- Roxy：保存原 `profile_id` 绑定和接口确实返回的字段；接口不返回的 UA/WebGL 不推测。
- Rust：需采集真实 `DeviceFingerprint`、运行时实际 device_id 和真实 VM 环境/实现版本；不能以当前 `python_profile()` 投影代替。
- 写入失败保留具体诊断，不反向改变注册步骤、注册结果、重试或邮箱租约。
- 历史缺注册快照就保留缺失。协议号不能仅按驱动名整批标完整 `trusted`；Rust 占位画像不能当作原注册设备重放。

新采集或历史回填都不能悄悄改写原始 OS、WebGL、Client Hints。旧稿的“A 入库归一”撤销；是否调整实际生成器，须先有真实请求不一致的证据，再单独设计和验证。

### 5.4 已实现的存储与回传边界

- `account_device_snapshots` 是独立的加密快照登记表；注册快照不可被最近操作、刷新或回填覆盖，原始字段不通过重新生成或归一化替换。
- Python 注册、Roxy、Rust native 结果都使用同一快照封装；Rust 的 JSONL/sidecar 设备事实经过 bridge 后可进入 PostgreSQL。没有本地账号 ID 时只保留内存/失败诊断，不伪造持久化账号关联。
- native 设备事实使用运行时 `device_id`、原始 fingerprint、实际 emulation、kernel build、HTTP/VM 观测作为一个来源载荷；禁止把不同来源的 device ID 和 raw fingerprint 拼接。
- HTTP 只记录显式传给 native client 的设备相关请求头及其发送状态，native 默认头仍为未观测；不能把显式构造对象称为 wire 已验证。
- Rust 的 `oai-did` 只在严格设备上下文中校验，并拒绝缺失、冲突、重复或错误域的值；它不构成完整设备或 TLS 等价证明。
- 2026-11-28 上海 `16:14:46` 的历史覆盖率记录总账号 `7,798`（含归档），registration `2` 行 / `2` 个账号、missing registration `7,796`。operation `4,602` 行 / `4,599` 个账号（`legacy_import=4,597` 行 / `4,597` 个账号，`password_reset=5` 行 / `2` 个账号）。总 snapshot `4,604` 行且全部可读，raw 可用账号 `4,599`，10 项交叉检查全为 true。证据为 `latest-coverage-final-post539900-20261128T081436Z-b2a8efd8-kind-breakdown.json` 及同前缀 dry-run 文件。
- 2026-11-28 上海 `15:18:49` 的历史检查中，`#4598/#4599` source eligibility 均通过：Python 9 项源码与 installed wreq 完整 manifest 相等，Rust 33 项源码 build fingerprint 相等，generator 均相等；source HTTP 仅为 observed、VM 为 eligible=true，`source_http_match`、`source_vm_match`、`full_tls` 均为 false。`source_bound` 不等于 strict full；Rust `timezone_iana` 仍 unobserved，Python HTTP native defaults 未观测。证据为 `latest-source-eligibility-20261128T071852Z-c6523c67.json`。发布新 Rust 构建后，旧 `#4599` 的构建指纹与当前构建不匹配。
- 2026-11-28 上海 `16:46:02` 的本地资源清单记录，`outlook`、`generic_api`、`cloudflare_domain`、`icloud_hide`、`email_butler` 五个本地池的 `eligible_for_new_registration` 均为 `0`。该库存记录的范围限于当时的本地资格检查。证据为 `logs/run/diagnostics/device-profiles-p3-20261128/recent-registration-source-inventory-frozen-20261128T090526Z-3a842dd7.json`。
- Rust 任务 `536321` / Run `539830` 已进入 native 注册并经历两轮等码，最终分类为 `sentinel_rs_otp_timeout`；第二轮 resend 未核对 HTTP 状态。账号 `#8717` 的 registration snapshot `#4599` 已入库，emulation 为 Chrome146，manifest 为 `sha1:3726df081af3617f04fc507cc987c72431f19357`，snapshot digest 为 `0ba64625ef6e200ecb990a2e836fc132835f7b8233e25ef09057ef522aa731a6`。这证明真实采集入库，不证明邮箱验证或完整注册成功。
- 本地发布后的协议注册验收记录了任务 `18967`、账号 `#8716` 和注册快照 `#4598`；原任务停在等待邮箱验证码，重跑任务 `18970` 已终态为 `email_otp_no_mail`，未形成完整业务成功。Rust 任务 `18968` 在旧 guard 阻断处未启动改密/注册流程，重跑 `18969` 仍仅为配置来源不支持分类。后续 Rust native 真实证据以任务 `18971`、Task `536321` / Run `539830` 为准。
- Rust 重跑任务 `18969` 已终态失败，错误分类为 `sentinel_rs_email_source_unsupported`：本地 `SENTINEL_PROTOCOL` 启动 flag 未开启，Rust native 未启动。两角色备份已完成，`.env` 未写入同名键，数据库 revision `122` 也不存在同名键；两角色 effective 配置 probe 均为启用。配置 probe 只证明启动配置解析结果，不能写成 native 或业务执行成功。
- `challenge_executed` 与 `collector_snapshot_executed` 即使在执行失败时写入，也只证明原挑战实例的来源 VM 可读环境被采到；它们不能单独证明 SDK challenge 程序已执行成功、挑战已通过或业务请求成功。

## 6. P3：严格画像重放（实现已落，真实业务待验收）

### 6.1 与普通操作的区别

普通改密沿用 P1 契约。严格重放的目标是复现一份有明确来源的注册设备快照；缺少条件时明确“不具备严格重放条件”，不能悄悄换内核后宣称严格成功。这个结果不新增对现有普通操作或批量重跑的禁令。

严格路径同时绑定：账号原注册驱动、注册快照实际来源内核、对应构建和实际环境。最近操作画像只有来源与目标契约一致时才可作为证据；不能把另一内核覆盖的 latest 画像交给注册内核后称为原设备。

保持原注册内核作为严格路径的保守策略，但同内核、同版本并非 TLS 与 VM 行为等价的充分证明。跨内核等价性尚未验证，不将“UA 能照抄”视为允许跨内核的依据。

### 6.2 映射规则与验收层次

允许有依据的字段映射，例如从保存的 `screen` 尺寸字符串解析宽高；记录映射来源并保留原始值。禁止默认改 OS、按 OS 重写 GPU、无条件用 `ua_*` 填充未发送的 `sec_ch_ua_*`，也不修改版本号来适配不支持的档位。

| 层次 | 验收内容 | 不能据此声称的结论 |
|---|---|---|
| 离线配置 probe | 字段映射、实际选中档位、支持能力、缺失项与差异 | 不能证明实际出站头或 TLS 握手一致 |
| HTTP 与 VM 观测 | 实际构造/发送的头及发送状态、VM 暴露的字段与目标比较 | 不能只比较整理对象与它自己，也不能从 HTTP 一致推断 VM 一致 |
| 传输核验 | 受控握手观察与版本/档位兼容验证 | 没有握手证据时不宣称 TLS 已完整等价 |
| 真实操作 | 改密、重新登录及业务接口结果，记录冷却与失败样本 | 单次或少量成功不证明永不冷却 |

“L2”仅用作上述 UA/HTTP、VM、语言时区和传输各项实际一致的目标，不作为既有账号操作的新增前置门禁。缺失项和差异如实报告，不能补造字段后强制输出零差异。

版本信息用于追溯和兼容验证；版本字符串变化本身不自动使所有历史账号不可操作。实际行为变化时明确兼容范围，原始快照保持不变，不把历史缺版本当成当前版本。

### 6.3 受管路由、候选绑定与实现边界

改密入口接受 `auto`、`strict`、`compatible` 三种 `replay_mode`。`strict` 要求注册快照、原注册驱动、来源内核、构建、设备 ID、原始 fingerprint 和绑定账号一致；`auto` 在有可信快照时选择来源内核，快照缺失或读取异常时保留普通操作路径；`compatible` 保持既有配置驱动。普通操作缺少注册快照时不被新增全局阻断，也不能报告严格重放成功。

严格路径把候选密码、账号、邮箱、Run、执行 ID 和租约继续交给 P1 围栏；设备来源只作为受管入口的技术条件，不改变注册主流程。内核档位必须是已安装且被来源内核支持的档位，不能静默回退到另一内核或用版本字符串冒充兼容。当前 Python/Rust 的本机 TLS 证据限于条件结构和受控 ClientHello/传输边界，动态字段、完整握手和跨内核等价仍未证明。

Python Wreq 重放保留显式请求边界；Rust Wreq 的 redirect policy 在最终显式响应处可观察，但没有逐跳设备检查证据时不宣称每一跳均已验证。SDK challenge 仍需在真实目标环境中验收；离线 VM、loopback 和本机受控请求只能证明观测与分类链路。

缺少注册快照时，受管严格入口应返回 `registration_snapshot_missing` 并标记 strict unavailable；本地任务 `536318`、Run `539828` 已复验该边界，`mutation_submitted=false`、`action_dispatched=false`、`remote_receipt_state=not_submitted`，且未发码或发起重置。该门禁证明不会在缺少注册证据时执行变更，不证明真实账号业务成功。

P3 历史真实入口分开记录。Rust 严格任务 `536445` / Run `539858` 已确认 `source_bound` 和注册快照 `#4599`，最终为 `password_reset_otp_timeout`；`mutation_submitted=false`、`action_dispatched=false`、`remote_receipt_state=not_submitted`，账号密码和注册 digest 未变化，仅生成 operation snapshot `#4601`。Python 严格任务原 Run `539860` 的 HeaderMap 接口错误已定位并修复；旧 retry Run `539870` 的 `RequestError` 原细因无法回溯。retry Run `539897` 在 preflight 以原生 wreq `TimeoutError` 终态，未进入 send-OTP；手动 retry Run `539900` 已通过预检，当时的解析路径将 reset OTP 发码响应判为接受，但历史原始响应未保留，业务发码未确认；随后在 `wait_otp` 阶段以 `butler_transport_timeout` / `password_reset_otp_mailbox_unavailable` 标签失败，`source_bound=4598` 且未提交 mutation/action，未进入最终密码提交或新密码认证。早期部署的诊断修订 `1068bad533bf2223a7d8c26051ebbd166ccb95bd` 仅收紧改密发码错误的私有/public 诊断边界，当次 native、upstream 和设备 manifest 均未变化。

新只读 probe `logs/run/diagnostics/device-profiles-p3-20261128/acceptance/butler-longpoll-readonly-20261128T084603Z.json` 显示：账号 `#8716` 的 `me`、`lease`、`wait0`、`wait20` 均为 HTTP 200，长轮询耗时 `21.489s`，结果为 `pending/no_code`，`requested=effective25`，无 `budget`/`coop`；账号 `#8717` 的 `me`、`lease` 为 HTTP 200，短轮询耗时 `5.006s` 后为 `ConnectionError`，未进入长轮询。该 probe 只说明当前读取路径的观测结果，不能还原历史 Run `539900`，也不能证明物理邮箱没有邮件。更完整的自然注册/物理收件调查见 [OTP 调查报告](../reports/2026-11-28-password-reset-otp-investigation.md)。

`#8716/#8717` 终态后的 API readback 显示密码、AT 和原 registration digest 均未变化；两账号均无 AT 与新密码认证闭环。只读回读不能替代改密成功证据。

## 7. Rust 与原四项问题的处理

### 7.1 注册快照投影到最近画像（2026-11-29）

- Rust native 注册的 `device_snapshot` 继续原样写入 `account_device_snapshots` 的 registration 行；对已知 native 生成器，把同一快照的原始字段和 VM 采集显式映射为普通 Python 登录可消费的兼容画像，连同原 `device_id` 填入 `account_device_profiles`，来源标记为 `registration_native`。
- 最近画像只在账号尚无该行时原子插入，保留现有画像、私有会话和不可变注册快照。第一次普通 AT 刷新可复用注册 `device_id`；这不等于普通刷新已完成原始 fingerprint 或 VM/HTTP/TLS 严格重放。
- 设备基础字段或必要 VM 采集不完整、来源不可信或生成器版本未知时跳过投影。已经确认创建账号、但随后 OTP 或后处理失败的完整注册采集，仍可在已有账号关联时填缺；不会据此改写注册成功状态。
- UA、Windows 平台和 Client Hints 显式对应，窗口和 GPU 采用同一快照的 VM 采集；未观测的时区保持未知，不用原始声明代替。`js_heap_size_limit=4294967296` 来自该已知版本 native `python_profile()` / VM 的固定兼容值，不是 `raw_payload` 中的实测字段，也不补写进原始快照。
- `extra_json.browser_profile` 仍是 Python 会话画像，不作为 Rust native 来源；Rust 注册的真实设备事实以 registration snapshot 和 `registration_native` 画像为准。

| 原问题 | 修订后的结论 |
|---|---|
| settings 是否支持免邮箱改密 | 已验证一个样本仍需邮箱码，P1 采用现有接码路径，不再把 settings 核实当作开发阻碍，也不泛化为所有账号唯一入口 |
| Rust 注册回传画像 | `536321/539830` 已证明 native 设备事实经 JSONL/sidecar、Python bridge 和快照仓储入库；`#8717/#4599` 的邮箱验证仍未完成，不能把部分建号证据写成完整注册成功 |
| Rust Chrome152 | 当前固定依赖/画像能力最高 149；本轮核实的已发布 util 版本也仍不含 152，Git 源码已有更高档位。按发布版路线等待，不在本方案中升级或重新编译 |
| 上游生成器补 WebGL/OS | 原“存档 Apple 就是注册实际发送 Apple”判断撤销。先修正采集与回放口径；本阶段不改生成器实际发送内容 |

Rust 的实际维护入口为 `native/sentinel-rs`，Python 桥接默认优先查找该目录下二进制，显式配置可以覆盖。`packages/sentinel-rs-at-refresh` 副本不能当作当前实际运行实现。

Rust 采集方案已覆盖真实设备固定后的采集、CLI/协议输出、Python 桥接消费和独立持久化；部分已建号但后处理失败的路径保留设备事实。当前仍需把邮箱验证、完整注册结果和业务身份核验与采集快照分开验收。

采集不得为方便落库而覆盖仍参与后处理请求的 Python 会话。保存原始结构已足以避免依赖种子重新生成；如需保存种子，还要记录国家与生成器版本。刷新画像也依赖输入 device_id、国家和生成规则，不能无条件承诺“第一次刷新之后永远不变”。

Rust 改密后续复用现有认证能力，但提升 `read_session/authenticate` 可见性只是局部调整，还需支持明确密码证据、原画像输入、Python 取码通道、检查点/租约连接和完整凭据写回。其成功与恢复契约必须与 P1 相同。Chrome152 的跨内核执行不能绕过严格路径的来源绑定。

## 8. 验收与实施边界

### 8.1 P1 的验收要求

1. 正常路径：邮箱码改密、新密码实际认证、目标身份、新 AT/session/Cookie 全部写回，保存后的 AT 业务接口成功；不依赖额外人工刷新 AT。
2. 会话反例：旧 Cookie 的 session 200、纯 Cookie 回调和纯邮箱 OTP 成功均不能误确认候选密码；旧 AT 的 `token_revoked` 正确分类。
3. 中断恢复：最终提交前、提交后响应丢失、新密码确认后、凭据部分写回后中断；进程恢复和批量重跑均沿用已保存事实。
4. 候选约束：固定注册密码账号和再次改密可正常生成不同候选；未知结果不换候选，确认后的收尾不再改密。
5. 邮箱边界：真实过期、无新邮件、快速到码、超时、429、5xx 和解析错误分别处理，显式重跑可重新检查。
6. 并发与写回：同账号串行、失效执行不能覆盖新结果；不同账号遵守现有共享并发；密码确认与关联 Attempt 保持一致。
7. 驱动组合边界：`password_driver=protocol` 与 `at_refresh_driver=browser_roxy` 尚未真实验收；复用 Roxy Profile 但缺少明确密码提交证据不得报成功，且不改变 Roxy 默认行为。

按影响选择现有相关测试并补缺口，不默认执行全量测试。涉及存储使用独立工作区和测试库/schema。P1 的一个完整成功样本和一个 `invalid_auth_step` 边界样本分别证明当时的普通协议改密闭环和错误分类。驱动组合、严格重放和冷却场景的真实证据分别见各自的验收记录。

### 8.2 后续阶段的验收要求

P2 检查原始值可还原、快照不会被后续操作覆盖、来源与构建可追溯、HTTP 发送状态与 VM 事实区分，以及采集失败不改变注册行为。P3 分层检查配置、HTTP、VM、传输与真实操作，并保留不支持及证据缺失的具体结果。

最终部署构建已保存 Python `#4607` 和 Rust `#4608` 两份新注册快照，均通过实际采集、账号绑定和完整来源构建校验，`observation_status` 为 `partial`。两个样本的注册均因未收到验证码失败。前次 `24491ba7` 的 Python `#4605` 和 Rust `#4606` 按原版本保留。[当前构建的严格改密验收进展](../reports/2026-11-28-current-build-password-reset-acceptance.md)

本地运行版本已更新到 `54d9dcee0efbe030b0af0e9e3da30e6f0ed12416`。发码响应判定、实际重置页落点、Rust 隐式重发以及冷却原因和详情的完整投影均已通过受控回归并完成本地发布。Python `#4605` 的同构建来源已观测 VM 和设备头本机重放已匹配；Rust `#4608` 已与当前 `914d575e` 完成真实来源的已知 VM、原始设备和 authorize 显式设备头本机重放，源密文与摘要不变。Rust `#4606` 的旧结果仍只绑定 `b250d61d`。这些 loopback 结果均不代表认证站 wire、服务端 challenge 重放、完整 TLS 或业务成功。Python/Rust 真实严格改密、新密码认证、凭据写回、业务接口核验和冷却样本仍待验收。Oracle 未部署、代码未推送远端。涉及任何注册驱动执行行为的变化，先说明根因、位置、行为与影响并取得明确确认。[冷却修复与发布报告](../reports/2026-11-28-password-reset-cooldown-projection.md)

历史覆盖率截至 2026-11-28 上海 `16:14:46` 为总账号 `7,798`、可读 registration `2`、operation `4,602`、总 snapshot 行 `4,604`，当时的直接范围回归和 source eligibility 均已记录。Python 重跑任务 `18970` 已终态为 `email_otp_no_mail`。Rust 任务 `18968` 被旧 guard 阻断，重跑任务 `18969` 已按 `sentinel_rs_email_source_unsupported` 分类且 native 未启动，native 真实证据以 `18971/536321/539830` 为准。Python retry `539897` 已在 preflight 以原生 wreq `TimeoutError` 终态。`539900` 的当时解析路径判接受，历史原始响应和业务发码未确认，随后在 `wait_otp` 阶段失败，未到最终密码提交或新密码认证。API readback 也显示 `#8716/#8717` 密码、AT 和 registration digest 未变化。[OTP 调查报告](../reports/2026-11-28-password-reset-otp-investigation.md)

## 9. 代码与既有规则参考

- [协议改密实现](../../core/accounts/password_setup/reset.py)
- [密码检查点](../../core/storage/accounts/password_recovery.py)与[原 Roxy 恢复设计](../superpowers/specs/2026-11-02-password-reset-recovery-design.md)
- [账号操作执行与租约](../../core/accounts/setup_execution.py)、[回执与本地读回](../../core/accounts/operation_results.py)
- [私有会话仓储](../../core/storage/accounts/protocol_sessions.py)、[最近设备画像仓储](../../core/storage/accounts/device_profiles.py)
- [设备采集与快照](../../core/accounts/device_capture.py)、[独立快照仓储](../../core/storage/accounts/device_snapshots.py)、[协议注册画像合并](../../core/kernels/protocol/protocol_oss_2/registration/runner.py)、[上游生成器](../../core/kernels/protocol/protocol_oss_2/upstream/fingerprint.py)、[注册 Sentinel 环境](../../core/kernels/protocol/protocol_oss_2/upstream/openai_sentinel_quickjs.js)
- [Rust 桥接](../../core/kernels/rust/sentinel_rs/bridge.py)、[Rust 设备回传](../../core/kernels/rust/sentinel_rs/device_bridge.py)、[Rust 改密桥接](../../core/kernels/rust/sentinel_rs/reset_bridge.py)、[Rust 画像投影](../../native/sentinel-rs/src/fingerprint.rs)、[Rust 环境](../../native/sentinel-rs/src/env.rs)、[Rust VM](../../native/sentinel-rs/src/vm.rs)
- [存储规则](storage-architecture.md)、[发布与验证](../development/release-verification.md)

上述路径用于核对现状；P1、P2、P3 已实现部分以当前代码、定向回归和本机受控证据为准，真实业务发布与完整传输验收另行记录。详细账号、Cookie、Token、原始日志和本地验收产物留在私有运行目录，不复制进方案。
