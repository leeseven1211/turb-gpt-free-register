# Turb GPT 注册与账号管理工具

ChatGPT / OpenAI 账号自动注册与 Codex OAuth 授权工具。注册驱动只保留开源protocol-2 与本地 Roxy：

- **protocol_oss_2**：接入 wangshen233 开源仓库的 AuthFlow 与 wreq，展示为「开源protocol-2」；复用本地邮箱、代理、原 Attempt 恢复、PostgreSQL 和注册后处理。
- **roxy**：RoxyBrowser 指纹浏览器 + Selenium 自动化注册，兼容新版页面流，例如 `create-account/password`、`about-you` 年龄/生日表单、地区本地化页面等。

项目提供 **CLI** 和 **本地 WebUI** 两种使用方式，日常推荐使用 WebUI。本项目由我们自行维护，主仓库为
[leeseven1211/turb-gpt-free-register](https://github.com/leeseven1211/turb-gpt-free-register)。

## 项目概况

- WebUI 入口：`web.py` / `webui.sh`。
- CLI 入口：`main.py`。
- 默认仅监听 `127.0.0.1:5000`；macOS 的 `5000` 端口可能被 Control Center 占用，本机运行优先使用 `8000`。
- PostgreSQL 是账号、注册任务、邮箱池、代理租约和 Codex 凭证的唯一事实来源；根目录中的兼容导出文件不能替代数据库。
- 「总览」按北京时间、账号首次入库日期展示每日账号注册与优惠，默认最近 3 个有数据日，可选 7 个、30 个有数据日或自定义日期；无账号数据的日期不展示，不足所选天数时按实际展示。每个账号只归属一天，包含归档账号，旧账号重跑不计为当天新增。每日账号总数柱形图与每日有优惠／无优惠／待确认的百分比条在桌面端缩小并排，窄屏改为上下排列；保留区间账号总数汇总，不再展示具体优惠种类矩阵或新建查套餐批量入口。确认无优惠需 Team、Plus、Go 及全部查询国家的完整成功证据；未查询、失败或证据不完整单列待确认，占比统一除以当天账号总数。优惠状态采用最近查询快照，不是账号入库当日冻结的历史优惠。主数据、能力检查、提炼摘要及每日统计分别更新，先返回的数据先展示。
- 「批量任务」支持查询套餐、刷新 AT、补密码、补 2FA、补 Codex 和组合补全，复用账号列表列筛选。新建时填写批次名称与并发上限，操作配置统一使用配置页已保存的设置，执行摘要统一显示匹配数量；创建时自动固定名单和执行配置，可选择立即执行或创建并暂停。详情支持整批暂停/继续、按失败等结果重跑、取消未开始及请求停止；暂停保留未开始目标，已开始账号继续收尾，重启后仍保持暂停。六种任务均可从列表或详情页的“查看报告”进入结果、耗时和功能统计，见[批量任务报告](docs/workflows/account-operations.md#7-批量任务报告)。架构与验收见[批量平台实施记录](docs/reports/2026-11-10-bulk-performance-audit/implementation.md)。
  列表顶部按当前筛选范围汇总全部批次的总数、执行中、已结束、成功账号、失败账号和成功率，并显示暂停、部分成功及结果占比，翻页不改变汇总。成功率为成功数除以成功、部分成功与失败之和；无执行结果时显示「—」。账号数按各批次的当前目标结果累加，同一账号跨批次分别计数。
- 项目代码、注释、日志、界面和文档统一使用中文；配置键、协议字段和第三方产品名保留原名。
- `.env`、账号、Token、邮箱池、Codex 凭证、日志、`logs/run/` 和 `.venv/` 都属于运行时私有数据，不得提交仓库。

---

## 功能概览

### 注册

- 批量注册 ChatGPT 账号。
- 支持注册驱动切换：
  - `REGISTRATION_DRIVER = "protocol_oss_2"`
  - `REGISTRATION_DRIVER = "roxy"`
- 注册批次使用全局默认注册方式；每个任务都会冻结所用 driver，任务列表和账号高级搜索可区分本地与开源方式。
- 支持 RoxyBrowser 一号一环境：账号首次需要时创建 Profile，后续注册续跑、Codex、账号配置、查活和 AT 刷新优先复用同一 Profile。
- 支持 Roxy 无头启动：`ROXY_OPEN_HEADLESS=True`。
- Roxy 浏览器注册已兼容：
  - 填邮箱后直接进入邮箱验证码页；
  - 填邮箱后先进入 `create-account/password`，自动设置密码再继续；
  - `about-you/profile` 页面直接输入年龄数字；
  - `about-you/profile` 页面输入年月日生日；
  - React Aria birthday select / spinbutton 年月日控件；
  - 不同出口 IP / 不同页面语言下按钮顺序变化导致的三方登录误点问题。

### 邮箱来源

支持多种邮箱来源：

- Outlook 邮箱池：`email----password----clientId----refreshToken`
- Cloudflare 域名邮箱 + QQ 邮箱 IMAP 收信（`cloudflare_domain`）
- 通用 API 邮箱：`email----取码地址`
- Remail 开放 API：按项目下单领取邮箱并自动收取验证码（`remail`）
- iCloud Hide My Email：同步本机 sidecar 的隐藏邮箱别名，并通过隐藏邮箱实际转发目标的收件箱自动收码（`icloud_hide`）
- `EMAIL_SOURCE` 支持配置多个已启用来源，例如：

```python
EMAIL_SOURCE = "email_butler,icloud_hide"
```

WebUI 启动注册前会显示“本次注册邮箱来源”下拉框，操作者必须为这一批任务明确选择其中一个来源。选中的来源会写入每个任务和重试任务；领取失败时任务直接失败，不会静默切换到另一个邮箱平台。这样可以清楚判断每个账号实际用了哪类邮箱，也避免 Butler 与 iCloud 隐藏邮箱在运行时被程序自动混用。

注册表单通过实时存在性查询判断各来源是否有合格库存，并一次读取注册所需能力；页面概览的精确数量使用最长 15 秒的展示缓存。进入注册页和页面可见期间会刷新来源状态，展示缓存不参与邮箱领取和业务资格判断。已有实例升级时，按[邮箱库存索引发布说明](docs/deployment/email-inventory-indexes.md)补齐查询索引；本地和 Oracle 分别迁移、分别验收。

### Codex OAuth

- 注册成功后可自动跑 Codex OAuth。
- Codex 授权驱动可选：
  - `CODEX_OAUTH_DRIVER = "protocol"`
  - `CODEX_OAUTH_DRIVER = "roxy"`
  - `CODEX_OAUTH_DRIVER = "same_as_registration"`
- 支持 CPA 管理接口生成授权 URL，并提交 OAuth callback。
- 支持接码平台：
  - GrizzlySMS
  - 本地 L 取号服务，见「本地 L 接码服务」
- 手机验证支持自动取号、填号、收码、提交、失败换号重试。
- Codex 凭证、导出状态和 CPA/sub2 callback 回执仅保存到 PostgreSQL；下载时按需生成 CPA 兼容 JSON。
- 账号页与 Codex 管理页都可把已经完成的 Codex OAuth 凭证单个或批量上传到 sub2api；旧的 Codex Agent Token 生成链路已经移除，OAuth 凭证是唯一的 Codex 授权产物。

手动上传使用持久任务 `sub2api_manual_upload`，受全局与 `SUB2API_SYNC_WORKERS` 限制。三个单个/批量上传接口返回 202、`accepted` 与 task/run 引用，仅表示已入队；Codex 页提交后保留当前页面，通过“查看上传进度”主动进入任务中心。任务中心展示最终成功、部分成功或失败，并按实际失败阶段展示原因，可打开对应 Run 日志。回执默认收起明细，刷新和全部完成时保留手动展开状态；批量明细在区域内滚动，任务工具栏和表格继续可见。手动上传保留原上传步骤，不额外执行自动同步的清错或启用远端调度动作。任务保存凭据引用、代际和提交时后端摘要，凭据更新或后端切换会给出明确原因，保留原回执并允许显式重跑。

手动上传、授权后同步、Token 刷新同步及后台补传成功确认远端 ID 后，将最近一次确认的 ID 和后端摘要保存在原 Codex 凭证行。授权列表、Sub2API ID 筛选与导出统计在账号导入附加信息缺少 ID 时读取该回执，已有多账号关联分别保留各自 ID；完整的自动同步目标仍由同步记录保存。Sub2API 存储初始化时会从历史同步记录幂等补齐缺失 ID，仅接纳身份匹配、后端及目标唯一且存在成功记录的关联；已替代或确认不存在的目标不用于回填，也不增加上传次数。旧服务未返回明确 ID 的手动回执保留原上传结果，不猜测关联。

「配置 → 服务集成 → Sub2API → 自动同步」提供「授权后自动上传并启用 sub2api」（`CODEX_OAUTH_AUTO_UPLOAD_SUB2API`，默认关闭）。开启后，新建的 Codex OAuth 任务成功确认真实凭证时，会自动上传并覆盖 sub2api 同账号，再重置错误状态、开启调度。开关在任务入队时固定，保存后对新任务生效；不会主动扫描 sub2api 错误账号或发起重授权。上传或启用失败会保留已成功的 OAuth 凭证并展示具体阶段；Token 刷新后的同步仍由 `CODEX_TOKEN_AUTO_SYNC_SUB2API` 单独控制。

### C2A 本地 AT 重新导入

在账号页选中账号后，可通过「批量操作 → 服务 → 同步C2A」上传账号的 Platform AT 与 RT，支持跨页选择；本地 AT 已过期时需先刷新。批量菜单按「查询、处理、运维、服务、账号」分组，每行五个等宽按钮，显示短名称，悬停查看完整操作说明；普通操作统一浅色，停止和删除类使用浅红色。各组内部顺序及顶部五项快捷入口采用 2026-11-24 本地与 Oracle 点击次数合计快照固定排列，顶部依次为「复制AT、刷新AT、复制整行、补Codex、归档选中」，后续点击不再计数或改变排序；浏览器已有历史计数保留。该动作创建持久任务 `c2a_session_reimport`，受全局与 `C2A_SYNC_WORKERS` 限制；只在 worker 获准执行时读取账号并准备凭据，不把 Token 经过浏览器、任务数据或日志传递。C2A 和 Sub2API 批量提交后仅显示简短提示，不在账号列表上方展示任务结果；执行情况和最终回执统一在任务中心查看。

需要先在「配置 → 服务集成 → C2A」填写 API 基址、管理员 Key 和请求超时；也可搜索 `C2A` 直接定位。每项先按邮箱分页检索 C2A，再以不区分大小写的完整邮箱精确过滤；唯一命中时固定原管理 ID，未找到时走新建。实际写入前，上传任务调用现有刷新 AT 能力恢复认证会话，优先复用有效的协议 Cookie 缓存，再在同一会话中执行独立 Platform OAuth 授权。若 v3/Rust 只命中网页缓存而 Platform 明确要求重新登录，则在本轮网页 AT 写回完成后，固定原驱动、不使用旧会话再认证一次；其他授权错误不触发这次补偿。授权码、PKCE 和 state 均绑定本轮，取得凭据后校验邮箱、用户、客户端和到期时间；上传的是这次 Platform 签发的配对 `access_token` 与 `refresh_token`。普通刷新 AT 任务不追加 Platform 授权。

更新接口同次提交远端 `id`、Platform AT 和 RT；新建接口提交邮箱、Platform AT 和 RT，并显式设置 `sync_after_import=false`。新建回执显示按 AT 去重跳过时，按回执中的同邮箱管理 ID 继续覆盖配对凭据。写入后按原 ID 读回，核对 AT 与可续期状态；回执或读回未确认时保留具体原因并允许重跑。Turb 不直接调用 C2A 的删除、分组、代理、启用或清错接口；C2A 通用更新接口会按自身规则处理凭据错误，异常账号可能随凭据更新恢复正常，最终以 C2A 状态和任务回执为准。Platform 授权失败不会回退成仅上传 AT，也不会把已成功保存的网页 AT 刷新改为失败；认证域会话失效、额外认证、授权同意、账号选择、网络和换票失败分别报告。

兼容当前 C2A 通用更新接口时，worker 会在写入前读取 C2A 设置；只有 `auto_remove_invalid_accounts=false` 与 `auto_remove_rate_limited_accounts=false` 都被确认，才会发送凭据更新。Turb 不会代为修改这两个全局开关。旧版 C2A 没有把这次策略读取原子绑定到 AT 更新请求，因此执行期间必须保持两个开关关闭；无法确认或任一开关开启时，任务会在写入前停止。该旧接口无法侦测检查后发生的并发设置变更；需要服务端级别的“绝不自动移除”保证时，应先升级 C2A 为提供原子安全更新接口的版本。

本地账号已停用、邮箱/AT 缺失、AT 已过期、AT 身份不一致、AT 的有效期或邮箱无法解析、C2A 同邮箱有多条账号时均不会发送导入请求，并在任务中心显示固定原因码。本地解析不校验签名，也不代表在线验证成功。账号定位和策略读取的临时网络失败会有限重试；新建和 AT 更新 POST 不自动重发，因为当前 C2A 接口没有幂等键。POST 超时、连接中断、服务端错误或缺少导入回执时，任务显示对应的请求或回执错误，可显式重跑；任务中心和页面再次提交不会被永久阻断，重跑会重新定位账号，已创建成功的账号改走覆盖。C2A 新建接口按 AT 去重，查找与新建不是按邮箱原子执行；其他客户端同时导入同邮箱但不同 AT 时仍可能产生多条账号。C2A 配置目标在入队后变更时，旧任务不会写入新目标。

### C2A 异常巡检与 AT 修复

在「配置 → 服务集成 → C2A」保存服务地址和管理员 Key。首次配置、轮换或清除 Key 后，需重启该部署的 Worker 才会生效。「查看状态」读取巡检开关和各修复阶段的计数，「立即巡检」提交一轮检查。`GET /api/c2a/automation` 读取状态，`POST /api/c2a/automation/check` 只接受空 JSON 对象 `{}`。返回 `202` 表示已受理，可用 task/run 引用在任务中心查看扫描结果及后续刷新、同步任务。

| 配置键 | 说明 | 默认值 |
| --- | --- | --- |
| `C2A_MONITOR_ENABLED` | 定时发现 C2A 异常账号。关闭后已有修复继续处理 | 关闭 |
| `C2A_MONITOR_INTERVAL_SECONDS` | 两轮定时巡检的最短间隔，范围 30–86400 秒 | 300 |
| `C2A_MONITOR_COOLDOWN_SECONDS` | 同一修复失败后再次调度的最短间隔，范围 30–86400 秒 | 300 |
| `C2A_MONITOR_MAX_PER_CYCLE` | 每轮新调度的账号数上限，范围 1–5000。已固定的批量名单在上限调低后仍按原成员继续执行 | 500 |

Worker 分页读取 C2A 账号并检查 AT 已过期、失效或凭据异常的记录，再一次调度本轮符合条件的账号。匹配到本地账号且已有更新的有效 AT 时直接同步，需要刷新时提交现有的批量 AT 刷新任务。本地没有 AT 的账号当前无法通过该批量任务自动登录，巡检记录 `c2a_local_at_missing`。刷新成功后，Worker 保存网页 AT；后续定向上传与手动上传共用 Platform 授权阶段，取得配对 AT 和 RT 后重新核对原管理 ID、邮箱和自动清理开关，再写入并读回确认。远端已保存相同或更新的有效 AT、无需覆盖时继续保留原有短路判断。

同一邮箱的多个 C2A 管理 ID 共用一次本地刷新。C2A 按单个管理 ID 更新凭据，并要求每个 AT 只归属一个管理 ID；当前接入要求更新接口支持同次提交 `access_token` 与 `refresh_token`（已核对 v3.2.11 契约）。若写入遇到 `c2a_remote_token_conflict`，对应同步回执记录归属冲突，巡检不会因此反复刷新本地账号。任务按现有的全局、AT 刷新和 C2A 同步上限并发执行，各项分别记录回执。扫描本身使用 `MAINTENANCE_CHECK_WORKERS`。

PostgreSQL 保留修复阶段、原目标、任务引用、AT 摘要和重试时间，Worker 重启后继续处理。AT 更新回执不明时，下轮先重新读取原 ID 核对是否已更新，再按冷却重试。用户取消的修复可用「立即巡检」再次发起。

同一 C2A 目标下，同一本地账号连续两次 AT 刷新结束后仍未确认拿到有效新 AT，会停止自动刷新，后续定时扫描和「立即巡检」均跳过。计数与跳过状态持久保存，重复观察同一刷新结果不重复计数；名单准备、任务受理失败、未执行和用户取消不计入次数。可在账号页或原刷新任务人工重试，确认有效新 AT 后清零并继续回传。规则从升级后观察到的刷新终态开始计数，不将旧的批次提交次数当作实际失败次数。

### sub2api 同步与异常巡检

“配置 → 服务集成 → Sub2API → 上传目标”可以设置目标分组 ID、代理 ID、远端账号调度并发属性、优先级、负载因子和允许模型。`SUB2API_UPLOAD_CONCURRENCY` 是写入 Sub2API 账号的远端属性；Turb 本地上传与同步执行上限使用 `SUB2API_SYNC_WORKERS`。分组用逗号分隔，模型用换行或逗号分隔；覆盖项留空时保留已有远端配置，新账号采用后端默认值。更新已有账号前核验平台、类型和邮箱，保留原模型映射及未设置字段。

“系统与维护 → 定时任务”提供 `SUB2API_SYNC_RETRY_ENABLED`（自动补传）和 `SUB2API_MONITOR_ENABLED`（异常巡检），新增开关默认关闭。授权和 Token 刷新后的同步统一包含上传、清错、恢复调度；同步失败保留有效 OAuth 凭据，并在 PostgreSQL 保存原后端摘要、远端 ID、凭证代际和失败阶段。开启自动补传后按退避继续，只请求 Sub2API，不重复登录；后端切换后旧目标暂停，恢复原后端后继续。多个远端目标分别记录状态。

普通 OAuth 和 Token 刷新同步成功后，同一凭据代际的成功目标会写入补传账本。已有远端关联时，自动同步始终按已保存的远端 ID 排队更新，不再按邮箱重新导入。首次上传和显式手动上传保留原有按邮箱完整查找与精确校验，避免远端显示名称被修改后重复创建账号。

原后端对指定 ID 明确确认账号不存在时，系统解除该目标的本地关联并结束自动补传，保留本地账号、Codex 凭证及历史上传次数；不再搜索替代账号。不能因账号未出现在异常列表、移出巡检分组或网络请求失败而解绑；普通路由 404、超时、连接失败及鉴权异常继续保留重试。多个目标只解除已删除目标，其余目标继续同步。断联事实跨凭证代际和进程重启保留；全部目标断联后，刷新和重新授权均不再自动创建远端账号。显式手动重跑仍按原 ID 执行，手动上传在远端成功且本地回写确认后恢复新关联。

巡检只请求远端 `status=error` 的账号列表，按配置分组分页查询，再按邮箱匹配本地账号；不读取全量库存或逐一探测已有正常目标。正常账号被远端删除后，在下一次实际定向同步确认不存在时解除关联。同轮异常列表查询复用连接，只读 GET 遇到临时连接失败、超时或 502/503/504 最多额外重试一次；写请求不自动重发。

巡检默认每 300 秒执行，处理已有补传后按目标分组分页检查远端 OpenAI OAuth 异常账号，按邮箱归并。发现异常账号且自动登录资料可用时，直接调用现有 Codex 重新授权入口，成功后将新凭据写回原远端 ID、清错并恢复调度；不先尝试 Token 刷新，也不以补传已有凭据替代本次重授权。账号忙碌、冷却、Codex 凭证归档、明确停用和资料缺失继续分别处理；账号页归档与 Codex 凭证归档相互独立，账号页归档不会阻断未归档 Codex 凭证的巡检或补传。普通修复失败后，下轮真实扫描仍发现该账号异常且冷却结束时会再次重新授权；用户明确取消的修复不会自动重启。已有刷新、授权和同步任务按原目标继续收口，独立的 Codex Token 自动刷新功能保持原配置。

“配置 → 服务集成 → Sub2API → 巡检范围”中的“sub2api 巡检分组”（`SUB2API_MONITOR_GROUP_IDS`）支持查询远端 OpenAI 分组后多选，也可填写逗号分隔的分组 ID；留空扫描全部分组中的异常账号，配置后只扫描所选分组中的异常账号。此范围与上传目标分组独立，手动与定时巡检均使用已保存的巡检分组。只按配置间隔执行异常扫描，不另外启动进度检查任务；重新授权成功后，由现有授权完成流程直接排队同步原远端账号。历史待续阶段由后续实际巡检收口，普通失败且仍报错的账号按冷却规则在下次巡检重新授权。关闭自动巡检后停止周期扫描，已提交的授权和同步任务继续完成。

巡检间隔、同账号冷却和每轮上限分别由 `SUB2API_MONITOR_INTERVAL_SECONDS`、`SUB2API_MONITOR_COOLDOWN_SECONDS`、`SUB2API_MONITOR_MAX_PER_CYCLE` 控制。同步使用现有持久任务、账号租约和任务中心，重启后恢复待办，不保存 Token 副本。sub2api 配置页可查看状态或立即巡检；手动巡检只使用已保存配置，已提交的刷新、授权和多目标同步会继续到明确结果，不开启新的周期扫描。用户取消、Codex 凭证归档或凭据删除会停止对应补传，恢复后可手动再次排队。分组查询接口为 `GET /api/sub2api/groups`，使用已保存的连接配置；自动化接口为 `GET /api/sub2api/automation`、`POST /api/sub2api/automation/check`，均沿用 WebUI 鉴权。

### 账号贩卖区与店铺联动

「账号 → 贩卖区」统一管理待售、已上架和已售出账号，支持跨页选择及来源、店铺筛选。活跃和归档账号均可从账号列表批量加入待售，加入时保留原归档状态。本机账号加入后不再出现在「活跃账号」，待售、已上架和已售出均适用；移出贩卖区后，符合活跃范围的账号重新显示。线下成交可手动标记，变更保留条目历史。

第一版支持链动小铺，可建立多个店铺实例；每个店铺分别配置地址、Token 环境变量名、执行端和同步周期。新增平台通过适配器扩展，其他小铺不会与当前店铺共用商品、库存或订单标识。接入步骤：

1. 在「配置 → 服务集成 → 链动小铺」填写商户 Token 并保存，密钥写入当前部署 `.env`，保存后新销售操作立即读取，无须重启 worker。在贩卖区「店铺与来源」将 Token 环境变量名设为 `SALES_LIANDONG_TOKEN`，点击「检查连接」绑定商户身份、读取商品。其他店铺仍可引用自定义环境变量名，凭据填写在对应销售执行端的 `.env`。
2. `SALES_EXECUTOR_ID` 表示当前销售执行端，默认 `local`；店铺的执行端须与之相同。该值变更需要重启。一个销售中心使用一个数据库，不支持本地、Oracle 两套独立数据库同时接管同一店铺。
3. 使用其他部署的账号时，添加稳定的来源 ID（例如 `oracle`）、控制台地址和授权码环境变量名（例如 `SALES_ORACLE_AUTH_CODE`）。销售记录以「来源 ID＋账号 ID」定位；相同数字 ID 不代表同一账号。
4. 选择待售条目和店铺商品提交上架任务。交付材料为 `邮箱----密码----2FA密钥` 三段，必须完整；任务不上传 AT、RT 或 Session。新上架先保存加密材料和固定目标，按外部库存回读结果确认；销售操作保留来源账号当前归档状态，不再自动归档。
5. 启用店铺后，后台按配置周期提交库存及订单同步任务，也可「立即同步」。历史同步先核对全部启用来源与完整交付资料，仅建立销售映射；没有本系统销售关联、也不含完整账号资料的兑换码等商品库存会跳过，不计为交付资料错误。已有商品或库存关联，以及本次含完整账号资料的商品，仍严格检查资料格式；上架、手工标记及历史同步均不触发来源账号归档。
6. 「店铺与来源」支持删除店铺：没有销售条目的店铺直接删除；已有销售记录的店铺归档隐藏并停止同步，保留商品、订单金额和销售历史。删除只影响本系统配置，不删除平台上的商品或库存；仍有排队或执行中任务时，任务结束后再删除。

本机可在 Chrome 登录链动商户后台后，点击链动小铺配置中的「从浏览器获取」，将读取到的 Token 填入草稿，核对后点击保存才会写入 `.env`。Chrome 须在「视图 → 开发者」开启「允许 Apple Events 中的 JavaScript」，并允许执行服务控制 Chrome；浏览器获取只适用于运行在同一台 Mac 上的本地服务。Oracle 无法读取 Mac 上的 Chrome，可手工填写 Token 后保存。

销售列表将已确认库存显示为「已同步」，尚未提交上架的待售条目显示「未上架」，手工变更状态显示「手工标记」。店铺同步失败会单独提示原因和上次成功同步时间，列表继续保留最近已确认的数据。「订单与金额」优先显示订单实付，未售条目展示标记价格或商品价；商品价格不作为已售订单的实付金额。

上架和同步复用统一任务中心，受全局上限与 `SALES_SYNC_WORKERS`（默认 1）限制。同一店铺串行执行，中断或响应丢失后按原目标回读并继续缺失项。旧来源归档待办会取消并保留事件，不继续调用来源归档，也不恢复已有归档账号。付款与发货分别核验，订单包含实际交付卡密才判定售出；退款记录事实，不自动把已交付账号重新上架。第一版不执行退款或商户 Token 自动续期。

在贩卖区可从条目行内点击「移出贩卖区」，也可跨页勾选后批量移出。请先撤回平台对应库存并等待同店活动销售任务结束。确认移出后，页面调用 `POST /api/sales/items/release`，请求 `{item_ids:[...]}`。服务回读平台库存和订单，只释放库存已撤回、未售且无成交或订单事实的条目。释放后保留源账号、原归档状态和销售历史，条目退出销售列表与周期历史同步。页面保留失败项的勾选并显示逐项原因。

没有上架、库存或订单事实的移出条目，可从账号列表重新加入，原条目恢复待售并保留移出及重新加入历史；重复加入不会重复记录恢复事件。保留历史上架、库存指纹或订单事实的条目返回 `sales_readd_requires_reconciliation`，需先核对历史，不再提示加入成功；同批其他账号继续处理。后台历史同步不会自动恢复已移出条目。

同一资料误放入本店多个商品时，可用维护命令 `python tools/migrations/reconcile_sales_inventory.py --manifest <清单路径>` 预览，核对后加 `--apply` 执行。清单只含 `shop_id`、`retain_product_id`、`remove_product_id` 和 `moves`（每项为 `item_id`、`from_inventory_id`、`to_inventory_id`），库存编号使用字符串；命令按清单保留可售库存较少的商品，核验完整冻结资料与全店订单，逐条撤回指定重复库存并回读确认，再原子校正原销售映射、保留变更事件。已售或有订单事实时拒绝迁移；中途回执丢失时可用原清单重跑，按实际库存回读恢复。若期间发生真实成交则需按订单单独对账；来源账号和交付资料保持不变。

设计与接口边界见[贩卖区设计](docs/superpowers/specs/2026-11-27-account-sales-design.md)和[协作契约](docs/superpowers/specs/2026-11-27-account-sales-contract.md)。

### WebUI

- 默认进入平台总览，一屏查看账号、套餐、邮箱资源、注册任务、Codex 凭证、代理模式和当前脱敏租约。
- 批量启动注册任务。
- 账号页支持一键巡检、巡检历史和失败详情。巡检按所选列表的归档和 Plus 范围固定账号清单，按需刷新失效 AT 并复用登录会话查询套餐。已废账号单独跳过，也可确认范围后一次清理。
- 左侧主导航会在当前大菜单下展开二级菜单；注册中心拆分为「发起注册 / 任务记录」，任务记录可在 ID、邮箱、邮箱来源、代理、状态、开始/完成日期和错误列内直接组合筛选，并可查看日志或按原断点语义重试。
- 任务记录、账号、Codex 凭证和邮箱池列表采用统一结构：文字列点击列名后直接在表头输入搜索；状态、来源、套餐等枚举列使用基于后端真实数据的紧凑选项菜单；日期列使用单日或起止日期控件。支持多列组合筛选、条件标签回显、单列清空和一键清筛，不再额外占用第二行表头。
- 账号列表的枚举列支持多选：同列满足任一所选项，不同列同时满足；选项数量按其他列筛选、高级搜索及日期条件联动统计，覆盖当前账号视图的全部分页，计算某列时不限制该列自身的选择，便于继续多选。仅显示有匹配记录的值，已选项即使无匹配也保留并显示为 0，不自动清除条件。套餐为空时统一显示并提供「未查询」筛选；有套餐值时沿用该套餐。历史 `cloakbrowser` 注册记录在注册驱动列显示为「CloakBrowser（历史）」并可筛选，该值仅用于历史账号展示。点击「全部」清空该列，点击「完成」关闭菜单，已选条件会在列表上方回显，分页和状态轮询沿用同一组条件。
- 账号列表的套餐列仅附带显示提链排队、提链中和提链成功；未提取到链接时不显示失败标签或原因，具体结果仍可在任务记录中查看，符合资格的账号仍可重跑提链。
- 账号列表右上角提供「高级搜索」：多个条件用空格或 `/` 分隔，全部条件同时满足。例如 `优化协议 jp`、`开源协议/jp` 表示对应协议注册且历史注册出口国家为日本；`协议注册` / `protocol`、`开源协议` / `protocol_oss`、`浏览器注册` / `browser`、`jp` / `JP` / `日本` 可互换，地区也支持 `jp注册` 写法。历史搜索「协议」和 `方式:protocol` 仍只匹配本地优化 Protocol。注册方式按账号关联的最新注册任务快照判断，地区按账号记录的注册出口国家判断，缺失记录不会按当前配置猜测。普通文字搜索 ID、邮箱、姓名、邮箱来源和备注；也支持 `方式:开源协议 地区:JP`、`邮箱:example.com`、`姓名:张三`、`来源:outlook`、`备注:待整理` 和精确 `ID:123`。完整文字用双引号包裹，例如 `备注:"a/b"`、`姓名:"Alice Smith"`；`备注:jp` 或 `"jp"` 可搜索文字而不识别为国家。搜索覆盖全部分页并与列筛选组合，已生效的条件以可单独移除的标签回显；语法错误会在输入框旁提示。输入后自动搜索，回车立即搜索，清空恢复原列筛选结果，「清筛」同时移除全部条件。
- 页面刷新会恢复当前大菜单、二级菜单和配置分组，不会自动跳回总览；列表表头保持固定，长列表滚动时筛选条件和列名不会丢失。
- 四类列表保留原有全部功能，并统一面板外框、操作栏、按钮和表头样式；批量动作只在选中记录后出现，低频动作收进「更多操作」。列宽可拖动、自动记忆，也可一键恢复默认宽度。全局与各独立任务类型上限统一位于「配置 → 系统与维护 → 并发控制」。
- 账号页的批量后台任务受理后统一进入任务中心，并筛选对应操作类型，不自动打开第一条任务详情；从批量入口只选择一个账号时也保持此行为。单账号入口优先显示本次任务详情，未返回任务标识时按账号与操作类型查看任务列表。全部未入队时留在原页提示原因；复制、下载、归档、删除和停止等即时操作仍在原页反馈。
- 账号列表默认每页 10 条，桌面行高随可用空间收紧，每格最多两行；时间列上方为创建、下方为更新，操作列上方为删除、下方为更多。2FA 已配置时直接复制验证码，未配置时提供「补充」。封号邮件平时仅显示「复查」，确认收到封号通知后显示红色「封号」；扫描中及不支持的来源禁用复查，原因保留在提示中。账号列宽可独立缩放，包括最后的操作列；拖动时优先与后一列交换空间，邻列达到最小宽度后再扩展整表，末列可独立调整；列宽自动记忆，仅在超出可用宽度时出现横向滚动条。
- 主侧栏与配置分组导航保持固定，滚轮不会串动主内容；仅在菜单或页面内容确实超过可用高度时出现纵向滚动。
- 历史列宽中操作列异常宽、出现大片空白时，升级后首次加载会只收紧操作列并保留其余列宽；收窄创建/更新时间列时同步缩短整表，避免把多余宽度转入操作列。后续手动拖宽操作列仍正常记忆。
- 动态调整注册线程数，提交后新任务立即使用最新值。
- 全部受管业务共享当前部署的 `GLOBAL_TASK_WORKERS`；查活、刷新 AT、查套餐、Codex、注册和提链等另有独立类型上限，不再受隐藏的账号公共预算限制。全局、类型和注册批次并发均填写正整数，无任意固定上限；提链批次和平台仍为 1–50，任务须同时满足全部限制。详见[全局与任务类型并发](#全局与任务类型并发)。
- 管理账号、邮箱池、Codex 凭证；模块子菜单与列表操作区保持吸顶，选中下方记录后无需回到页首。
- 邮箱资源池拆分为「资源总览 / 邮箱列表 / 历史子邮箱」。新注册只领取本地已导入邮箱，可用数量与领取共用同一过滤规则；库存用完后手动导入。子邮箱生成在 Email Butler 手动操作，Turb 保留固定收码连接和历史归属。
- Codex 授权按「活跃账号 / 归档账号」二级菜单分别查看凭证，归档页支持恢复；同步 sub2api 与重新导入 C2A 都是账号列表批量动作。
- 配置页按用途合并为「注册与账号、代理与网络、邮箱与验证码、浏览器、服务集成、提链、系统与维护」7 个主菜单。「注册与账号」内依次为「注册主链路、账号补全、查询套餐、查活、刷新 AT、补密码、补 2FA、邮箱换绑」；各动作的驱动、重试等参数集中在对应菜单，组合补全开关仍在「账号补全」。「服务集成」按服务拆为「Codex 授权路由、CPA、Sub2API、C2A」；所有定时开关、间隔、冷却和单轮上限集中在「系统与维护 → 定时任务」，按作业分组；并发上限统一在「系统与维护 → 并发控制」，每项配置只展示一次。保存后继续支持热加载，旧分组入口和上次停留位置会迁移到对应新菜单。
- 桌面端配置页固定左侧分组导航，超长配置只在右侧内容区滚动。
- 总览套餐分布会区分「Free」「Free · Plus 免费试用」「Free · Plus 半价」「Free · Plus 其他折扣」和历史优惠待复查；账号页的「套餐优惠」列按 Team、Plus、Go 顺序显示三个短标签，各套餐跨国家按免费、减免比例、优惠期限选择最高优惠。免费试用为绿色，半价为蓝色，无优惠或待查询为灰色；国家、期限、支付方式与历史状态保留在浮窗和账号详情中。优惠筛选按 Team、Plus、Go 分组，从实际优惠生成套餐、折扣和期限组合，数量按账号去重；账号页与批量建批共用选项。状态与已选旧条件另组展示；「无优惠」选项始终可选，仅匹配最近成功快照中 Team、Plus、Go 及全部查询国家均完整成功且明确无优惠的账号，未查询或成功证据不完整不计入；「Plus 无优惠」继续保留原有 Plus 口径。旧记录未查询过 Go 或 Team 时显示待查询，查询失败保留上次成功快照。网络出口只显示当前代理平台与活跃出口，注册流水线显示当天成功、部分成功和失败任务数。
- Roxy 团队/项目可在配置页获取并保存。
- 发起注册时可按批次开启调试模式；支持多并发任务独立抓取 Roxy 页面网络、WebSocket、控制台错误和 protocol HTTP 请求，失败后限时保留浏览器现场，并可在任务日志中对比同批成功任务或下载脱敏 HAR。
- 调试保留期间，任务中心列表、所选 Run 和当前步骤显示“调试暂停”；步骤耗时固定在实际暂停时刻。底层 Run 仍保持执行中，结束调试后才收口；历史记录缺少暂停时间时显示“—”，不倒推时间。
- 单条重跑接口 `POST /api/jobs/<job_id>/retry` 和批量重跑接口 `POST /api/jobs/retry-bulk` 均可传 `debug_enabled: true`，为新注册、继续验证及账号配置补跑开启完整抓包和失败现场保留；未传时继承原任务设置，不修改全局配置，也不切换已经运行的任务。页面上的单条重跑、选中重跑和批次失败重跑均使用当前调试勾选。独立 Codex、套餐补跑暂不支持完整抓包时仍正常入队，页面明确提示仅保留步骤日志。
- 邮箱领取失败且同一 Attempt 仍为 `created`、远端身份与账号均未开始、尚无邮箱和密码时，可从原邮箱来源重跑领取；子任务已经领到邮箱后，即使根任务尚未回填地址，也按同源、同 Attempt 的邮箱快照继续，后续失败不会改领其他邮箱。进入认证或已有提交事实的任务仍复用原身份与断点。
- 未开启调试模式的任务，最终失败时也会自动保存轻量脱敏失败诊断（页面 URL/标题/DOM 摘要、资源时序、浏览器错误、失败请求元数据和截图）；成功任务不抓包、不暂停浏览器。诊断结果可在任务日志的「失败诊断」区域查看。
- Roxy 刷新 AT 的错误按已记录的症状区分登录页邮箱入口未就绪、登录预检请求超时或失败。NextAuth 是登录页使用的认证接口；兜底先读取 `/api/auth/csrf`，成功后才发起登录提交。仅预检尚未发出登录提交，不代表整条任务从未提交过认证。通用登录失败显示「Roxy 登录未完成」，不据此推断出现了登录挑战；已有任务也会按保存的原始错误重新生成展示，不改写历史状态。
- 根据当前邮箱、代理、浏览器、Codex、提链和 sub2api 配置动态判断功能是否可用；缺少必要配置时，前端按钮会禁用，后端接口也会拒绝执行并返回具体原因。
- 批次进度按邮箱逐行展示，包含准备邮箱、打开浏览器、打开注册页、提交邮箱、认证跳转、邮箱验证码、填写资料、获取 Token、Codex 等阶段；顶部显示成功/失败/运行/等待和总耗时。
- 发起注册页只读取当前选择批次的完整步骤，其他批次仅在切换后加载；下拉框只读取批次摘要。分页任务查询不附带批次步骤。当前批次结束后停止自动轮询，切换批次、手动刷新或提交新任务时重新读取；旧请求返回不会覆盖新选择的批次。
- 批次进度分别统计和筛选「运行」「排队」。「重跑失败」只选择仍需重试的失败或部分成功任务，不自动重启已取消、已停止的任务；这些任务仍可通过单条或显式选中重跑。账号后处理补全成功后同步原注册任务的当前结果，原失败记录保留在执行历史中。
- 账号状态自动轮询仅传列表摘要，优惠和逐国结账详情在悬浮或打开账号详情时读取。任务筛选统计与提链批次导航每 30 秒自动更新，主动刷新或切换筛选立即更新；当前页任务及当前批次进度沿用正常轮询。总览与导航共享最多 15 秒的本地邮箱展示统计，页面标明更新时间，领取邮箱仍实时检查资格。定向验证范围见[功能地图](docs/architecture/functional-map.md)和[发布与验证](docs/development/release-verification.md)。
- 任务中心的单条和批量取消在状态校验时不读取历史事件，避免日志积累拖慢停止操作。批量取消结果区分“已取消”和“取消中”；跳过时显示任务 ID 和具体原因，并保留未成功任务的选择，便于重试。

### 2026-08-13 更新记录

- 运营页面包含总览、注册、账号、Codex、批量任务、任务中心、提链、邮箱池、代理和配置；注册任务、账号、Codex 凭证和邮箱列表共用筛选、列宽记忆、分页、批量操作及二级菜单结构，页面刷新后恢复上次模块和子页面。
- 注册批次支持停止运行中任务、取消排队任务、重跑失败任务；单个失败任务也可按断点语义重跑。当前批次逐账号展示每个阶段及阶段耗时，Codex 后继续展示“查套餐”和“完成”，完成后显示任务总时间；失败原因在对应失败阶段查看。
- 注册流程结束时尚未确认成功的任务统一按失败处理，保留原邮箱、密码和 Attempt 事实。已保存原密码的任务，即使账号尚未落库或旧提交结果未知，也可直接重跑；系统自动创建同一 Attempt 的 `registration_resume`，沿用原邮箱、原密码继续认证，无需人工核对。没有保存密码且尚未进入账号创建的任务复用原邮箱重跑；仍有未决提交时保留原结果。活跃运行、废号、恢复资料缺失或不匹配仍会拦截；Remail 付费订单结果未知时仍须先恢复原订单，不能重复下单。原注册任务和续跑子任务的单个、批量及任务中心入口共用校验，同链已有同类重试时复用已有运行。新任务统一记录失败，历史执行记录和任务中心筛选保留原状态并开放相应重跑入口；已确认注册成功的账号仅补跑未完成的后处理。
- 邮箱提交和 OTP 等待减少固定等待：Email Butler 按目标邮箱和任务时间窗口精确读取验证码，已入库时只做轻量轮询；各驱动输出提交邮箱、OTP、手机验证和 callback 等阶段耗时。NextAuth 先单独完成只读 CSRF GET，再在 signin POST 即将发送前写入 Attempt 提交事实；旧未知结果持续保留，使用原密码的显式续跑可以继续新的登录流程。
- Roxy 资料提交使用独立回执关联 `create_account` 请求；本次请求明确返回 HTTP 4xx 时及时报告 `account_create_http_<状态码>`，保留原身份和密码供原任务续跑。原身份密码登录直接进入可信地址上的可见资料表单时，交给资料阶段继续处理。普通流量观测仅解析有限大小的认证失败 JSON，诊断只记录固定错误枚举，原始正文不进入普通日志或流量摘要；HTTP 2xx 仍须取得匹配原邮箱的完整登录会话才算注册成功。
- 当前资料请求明确返回 HTTP 400 且错误码为 `user_already_exists` 时，保留拒绝回执，只进行一次有界的登录会话对账。取得 Token 且完整邮箱精确匹配才继续保存账号；否则保留原身份和续跑入口。后续原任务续跑使用保存的原密码登录，再次进入资料页时不重复创建账号。历史通用 HTTP 400 不会被推断为此错误。
- 密码表单持续未加载且本次密码尚未排队时，可在原预算内 GET 当前可信密码页一次，随后重新核验原邮箱再提交原密码。显式续跑确认新的邮箱登录后，保留先前邮箱 403/429 失败回执，继续当前未提交密码页的恢复。当前会话诊断明确返回 `missing_session` 时，使用原身份有界重建登录，最多两次，并共享固定恢复截止时间；新登录明确提供可用 OTP 页时继续该验证路径。只有 HTTP 404 不会触发密码页会话重建，旧会话迟到响应也不能冒充当前会话。已派发或结果未知的密码、OTP 和资料动作沿用原回执。
- 注册与原身份续跑共用供应商无关的业务换线协调：当前关键请求的 HTTP 403 或代理连接、TLS、DNS、超时等传输故障进入恢复，1024Proxy、711Proxy 和手动池使用相同规则。换线复用原邮箱、唯一候选、Attempt 和 Run，目标国家不变，领取时排除上一实际出口；普通 403 保留原响应原因，不据此全局隔离代理。详细边界见[注册与恢复](docs/workflows/registration.md#步骤内换线恢复)。
- proto2 在当前请求边界保留调用现场，重建连接时沿用原生 Cookie Jar 与网络画像；Roxy 确认关闭原环境后仅更新代理并重开同一 Profile。普通读取和明确拒绝按动作继续；密码、验码、资料或 callback 已派发无响应时保留旧未知事实，先核验 Session，再走受限原身份认证，不能直接重放创建或旧授权码。历史、旁路和邮箱供应接口的 403 不触发注册换线。原 CF 专用回执兼容保留；新增路径不要求 CF 文案。
- Roxy `/browser/create` 明确返回 Profile 总额度不足时立即失败；仅 `/browser/open` 遇到可恢复的窗口忙状态会在当前任务内等待。等待上限和间隔由 `ROXY_WINDOW_WAIT_TIMEOUT`、`ROXY_WINDOW_WAIT_INTERVAL` 控制。
- 注册完成后的套餐查询纳入任务完整进度；查活和查套餐按账号注册地区领取独立短期线路，网络预检失败时释放旧线路并换新代理重试。
- 查活优先在线验证现有 accessToken；只有 AT 缺失、失效或用户明确要求刷新时，才重新登录刷新，避免正常账号重复登录。邮箱失效账号优先使用已保存的 OpenAI 密码登录，并按服务端要求完成 TOTP 2FA；缺少密码或所需 TOTP 密钥时明确报告原因，仍保留手动重跑入口。密码登录不能绕过服务端强制要求的邮箱验证。
- 账号页新增「任务实例」二级菜单。查活、AT 刷新、查套餐和查封号邮件都会创建可检索任务，保存脱敏阶段事件、线路、验证方式、结果和耗时；失败实例可以从任务列表手动重跑。
- accessToken 会解析并保存签发/过期时间；账号列表展示 AT 剩余时间，后台可在到期前按配置自动创建刷新任务。
- 单个、批量以及注册任务断点触发的 Codex 补跑统一创建 `codex_retry` 任务实例。账号菜单不再单独提供“补跑日志”，补跑阶段、错误、线路和结果统一从任务实例查看，失败实例可直接重跑。
- Roxy 注册和查活的 NextAuth 兜底会确认浏览器是否真正落到 `auth.openai.com` 或明确下一步；登录空壳、邮箱框短暂清空只作为过渡态等待。初始 `/auth/login` 的邮箱入口迟迟未挂载时，也会在确认请求尚未派发后使用一次 NextAuth 兜底，继续沿用原阶段预算。若页面已经进入密码、OTP 或登录完成状态，会停止刷新、重填邮箱和重复导航，避免竞态导致空白页或覆盖已成功的跳转。
- 本地 Roxy 已核验的原账号续跑在保存了密码且需要重新登录时，从 `/auth/login` 填写原邮箱，由官方页面选择后续认证分支。已有可用会话或可接管现场时继续复用，入口跳转沿用原准备预算，服务端要求的邮箱验证码仍需正常完成。若服务端仍进入创建密码页，现有逻辑继续提交保存的原密码，不另生成密码。

---

## 环境要求

- Python 3.11+（统一协议传输依赖 wreq；当前锁已在 CPython 3.12.13、macOS x86_64 验证）
- Node.js 18+
- 可用代理、系统代理/VPN，或 RoxyBrowser 代理环境
- 如使用 Roxy 注册：需要本机 RoxyBrowser API 可访问
- 如启用 Codex 手机接码：实际遇到手机验证时需要接码平台配置；缺少接码配置不阻止启动 OAuth
- PostgreSQL 16（本机统一由 `shared-services/postgres` 管理）

推荐在项目内创建虚拟环境安装依赖：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
node --version
```

`requirements.txt` 和 `requirements-dev.txt` 是基于已验证 Python 3.12.13 环境
重新解析的版本锁，不是主环境 `pip freeze`，也不是无需重解析即可覆盖所有平台的
wheel 锁。使用其他 Python 版本或操作系统时，请在独立 resolver 环境重新解析并
运行 `python -m pip check`。依赖与锁覆盖检查：

```bash
.venv/bin/python tools/check_dependencies.py
.venv/bin/python -m pip check
```

Playwright 属于开发依赖，运行相关 DOM 回归时安装 `requirements-dev.txt` 及其 Chromium 浏览器。

macOS 如果本机环境变量仍指向旧版 `openssl@1.1`，安装新版 `cryptography` 可能触发编译失败。可先安装带 wheel 的兼容版本再继续：

```bash
.venv/bin/python -m pip install --only-binary=:all: 'cryptography>=41,<50'
.venv/bin/python -m pip install -r requirements.txt
```

### 启动配置与运行配置

项目根目录 `.env` 只保留数据库连接、WebUI 授权、稳定部署身份和配置加密主密钥。并发、超时、功能开关、服务地址、API Key、CDK 以及历史收码凭据统一保存在 PostgreSQL 的运行配置表中，由 WebUI「配置」管理。数据库启用后，修改旧 `.env` 中的运行参数不会覆盖数据库。

当前源码保留 `python web.py` 的 combined 入口，并以 `web.py --mode web --server waitress` 与
`worker.py` 作为两端统一生产形态。独立模式要求显式绝对 `TURB_RUNTIME_DIR`，两进程共用
`TURB_INSTANCE_ID`、代码版本、数据库/schema、主密钥和稳定日志/缓存目录。Web 只受理、
查询和控制；Worker 持有唯一执行 owner。配置保存回执分别显示数据库版本与 Worker
应用状态，在途任务仍使用原冻结快照。本机 launchd 已运行 `web (Waitress) + worker` 双进程；
Oracle 现网双进程模板（`deploy/systemd/turb-oracle-web.service` / `turb-oracle-worker.service`）及
`tools/deploy.py` 拓扑支持已合入仓库，按 [部署与运维](docs/deployment/operations.md) 在空闲窗口完成切换与验收。

### 全局与任务类型并发

「配置 → 系统与维护 → 并发控制」集中保存全局与独立任务类型上限，并展示当前占用、排队、等待原因及策略版本。同一 PostgreSQL 数据库/schema 中的 WebUI、CLI 和 worker 使用同一准入预算；本地和 Oracle 各自保存与执行。全局计量是占用许可的业务执行单元，不是线程数、HTTP 请求数、批次数或覆盖账号数；调度扫描、心跳、代理供给和资源清理使用独立支撑预算。

| 配置键 | 作用 | 新安装建议默认值 |
| --- | --- | --- |
| `GLOBAL_TASK_WORKERS` | 当前部署全部受管业务合计 | 3 |
| `REGISTRATION_ROXY_WORKERS` / `REGISTRATION_PROTO2_WORKERS` | Roxy / Proto2 完整注册及原身份续跑 | 各 3 |
| `ACCOUNT_LIVE_CHECK_WORKERS` / `ACCOUNT_TOKEN_REFRESH_WORKERS` / `ACCOUNT_PLAN_CHECK_WORKERS` | 独立查活 / 刷新 AT / 查套餐 | 各 3 |
| `ACCOUNT_DEACTIVATION_MAIL_WORKERS` | 独立封号邮件扫描；HME 合并扫描按一个 Run 计数 | 3 |
| `ACCOUNT_PASSWORD_SETUP_WORKERS` / `ACCOUNT_PASSWORD_CHANGE_WORKERS` | 补密码 / 改密码 | 各 3 |
| `ACCOUNT_TWOFA_SETUP_WORKERS` / `ACCOUNT_TWOFA_CHANGE_WORKERS` | 补 2FA / 改 2FA | 各 3 |
| `ACCOUNT_SETUP_WORKERS` / `ACCOUNT_EMAIL_CHANGE_WORKERS` | 直接执行业务的多步骤账号配置 / 换绑邮箱 | 各 3 |
| `ACCOUNT_INSPECTION_WORKERS` | 单账号巡检 Run；保留每轮账号数限制 | 3 |
| `CODEX_OAUTH_WORKERS` / `CODEX_TOKEN_REFRESH_WORKERS` | Codex 授权 / Token 刷新 | 各 3 |
| `SUB2API_SYNC_WORKERS` | Turb 本地上传与同步执行 | 3 |
| `C2A_SYNC_WORKERS` | C2A 手动导入及巡检 AT 同步 | 3 |
| `EXTRACT_LINK_WORKERS` | 提链及同 Run 支付阶段 | 3 |
| `EMAIL_IMPORT_WORKERS` | 实际远端交接调用；批量 25 地址算一份执行，兼容并行调用分别计数 | 1 |
| `SUB2API_SCAN_WORKERS` / `MAINTENANCE_CHECK_WORKERS` | Sub2API 独立扫描 / Sentinel 检查与 C2A 巡检 | 各 1 |
| `SALES_SYNC_WORKERS` | 店铺库存、上架与来源归档 | 1 |

执行须同时满足全局、类型、批次、平台及账号/邮箱资源约束。类型上限不预留配额，合计可以超过全局；类型值大于全局时允许保存，页面提示当前实际仍受全局限制。一般上限均为不小于 1 的整数；0 不表示暂停、无限制或继承，暂停使用现有任务控制。较大数值不预先创建等量线程。

巡检内同步刷新 AT/查套餐、提链内预检与到账核验、注册内原有同步后处理复用父任务许可，展示所属任务和当前阶段；它们不计入另一个独立任务类型。父任务挂起后创建的独立子任务按实际动作重新申请。账号补全的编排等待不重复占槽，仍直接执行业务的旧路径须取得实际执行许可；不能在一份许可下并行启动多个业务分支。

容量不足时任务保留排队，不变成业务失败、不消耗重试次数。等待原因区分全局、类型、批次、平台、账号占用、远端订单与查询未到期。远端支付等待和持久化定时续查的间隔不占本地执行槽，未结束 XXSYUN 订单继续占订单名额；驱动内部 HTTP/OTP/重试等待、停止清理和注册调试保留仍占槽。下调上限不终止现有执行，页面显示“等待现有任务结束”，占用降到新上限以下后再派发；上调在下个调度周期补位。

注册调度每轮先只读检查全局、驱动、批次、注册尝试和账号的剩余容量，满额任务留在 PostgreSQL 队列；本地已提交但尚未准入的候选也计入本轮容量，已获准执行不重复扣减。只有可能有名额的候选才交给线程申请原子许可，避免大批量排队任务反复抢锁、占用数据库连接。容量提示不替代最终准入校验，跨进程竞争、热调整上限和重启恢复仍以数据库为准；并发策略读取只解密相关配置键。

`GET /api/operations/concurrency` 返回 `scope`、`policy_revision`、`observed_at`、全局 `limit/occupied/reserved/executing/cleaning/debug_hold/draining` 和各类型占用、排队、等待原因；`?details=1` 按需附加平台、批次与订单限制。状态轮询只更新统计，保留编辑草稿与焦点；隐藏页面暂停轮询，重新进入后刷新。字段失焦和保存时校验，失败保留草稿并提供可定位摘要。

旧 `ACCOUNT_BATCH_WORKERS` 仅保留迁移参考，旧客户端写入会收到 `concurrency_config_migrated`，不会暗中改变新全局上限。`GET /api/config/concurrency-preview` 仅生成建议；旧账号池上限无法推导历史全系统上限。已有部署缺少 `CONCURRENCY_POLICY_REVISION` 时显示 `migration_required`，新任务等待策略确认；点击“将迁移建议填入草稿”后明确设置全局值，再经 `POST /api/config` 一次保存全部新键及 `CONCURRENCY_POLICY_REVISION=1`，此后新键是唯一权威。若选择与旧账号池相同的全局值，注册、提链也会计入，混跑峰值可能下降。

部署切换前须停止旧版本新派发并排空旧 worker，避免不领取许可的旧版与新版混跑；任务记录继续保留。先完成独立验证和 review，再提交、推送并核验远端版本，最后分别部署该提交。本地保存或 push 均不等于 Oracle 已更新；回滚也须先收口新版 worker，旧版本无法保证新全局约束。

```bash
cp .env.example .env
# 填写 DATABASE_URL、生产库放行项和 WebUI 授权；已有部署保留原值。
python tools/migrations/migrate_runtime_config.py --source-root . --dry-run
python tools/migrations/migrate_runtime_config.py --source-root . --apply
```

升级前先停止服务并备份数据库；使用 launchd、systemd 等托管时，还需暂停自动拉起并确认监听已关闭，迁移验收后恢复原托管。迁移工具会以受限权限备份原 `.env`，生成或保留 `TURB_CONFIG_ENCRYPTION_KEY`，加密导入并核对全部显式值，成功后才精简文件。重复执行不会用旧值覆盖现有数据库配置。保留原 `TURB_MAIL_CONSUMER_ID`，以继续识别 Butler 邮箱的远端归属。

`.env` 中长期保留的主要字段：

- `DATABASE_URL`、`TURB_ALLOW_PRODUCTION_DB`：连接与生产库保护。
- `WEBUI_AUTH_CODE`、`WEBUI_SESSION_SECRET`：登录和会话签名。
- `TURB_MAIL_CONSUMER_ID`：稳定部署身份。
- `TURB_CONFIG_ENCRYPTION_KEY`：解密运行配置所需的 Fernet 主密钥，必须与数据库备份配套保管，不能放在数据库里。
- `TURB_BROWSER_ENABLED`：本部署是否提供浏览器能力，缺省 `true`；纯协议服务器设置 `false`，界面禁用浏览器功能并在任务开始前校验，不修改协议驱动内部流程。此启动项不能在配置页修改。
- `TURB_RUNTIME_MODE`（默认 `combined`）、`TURB_INSTANCE_ID`（默认 `default`）与 `TURB_RUNTIME_DIR`：显式运行角色、执行 owner 身份和稳定绝对运行目录。独立 Web/Worker 必须指定同一目录；combined 未指定时沿用项目 `logs/run`。
- 固定发布包通过服务环境中的 `TURB_BOOTSTRAP_ENV_FILE` 读取和保存包外 bootstrap；`TASK_RUN_LOG_ROOT` 指定共享日志及任务归档目录。`TURB_LEGACY_LOG_ROOTS` 为历史日志读取白名单，使用绝对路径的 JSON 数组。路径接续和归档规则见[分进程运行说明](docs/deployment/split-runtime.md)。
- 按需保留 `TURB_DB_SCHEMA`、`TURB_DB_POOL_MAX`、Node 可执行路径等本机部署覆盖。

配置值及其历史版本均加密保存。主密钥缺失、错误或数据库不可用时直接报错，不回退到旧文件或默认配置。修改配置时先校验整套候选，再在事务内保存并热加载；需要重启的项仍明确提示重启。任务继续使用创建时冻结的配置快照。

`HOST`、`PORT` 等启动参数由 `webui.sh` 的进程环境或 `web.py` 命令行指定，脚本不加载 `.env`；`TASK_RUN_LOG_ROOT` 也需在启动前通过服务环境给定。下文的业务配置示例用于说明字段名和值，请在 WebUI 中填写，不再添加到 `.env`。

迁移、备份与回滚详见[运行配置存储](docs/architecture/storage-architecture.md#运行配置与启动配置)。

### PostgreSQL 主存储

PostgreSQL 是**唯一事实来源**，没有纯文件模式回退：`DATABASE_URL` 缺失或库连不上时进程会在启动时直接终止，而不是静默改用文件（那会让两份副本悄悄分叉）。

账号、注册任务、四类邮箱池、代理租约、代理池库存、Remail 订单意图和 Codex 凭证均由 PostgreSQL 行级表支撑（`registered_accounts` / `registration_jobs` / `email_pool_*` / `proxy_leases` / `proxy_pool_resources` / `remail_order_intents` / `codex_credentials`），可行级更新、可跨进程原子抢占。`app_collections` 仅保留调度状态、兼容集合和迁移期旧数据，不是正常列表的事实来源。

账号、注册任务、Outlook 和 iCloud 邮箱池不再生成根目录 JSON/TXT、`accounts/` 批次归档或 `accounts_viewer.html`，运行时只读写 PostgreSQL。仍有外部消费者的通用 API、域名邮箱和 Codex 兼容产物由后台按需生成；日志和浏览器缓存仍保留在文件系统。

结构、迁移步骤与开发约定见 [`docs/architecture/storage-architecture.md`](docs/architecture/storage-architecture.md)。

本机 PostgreSQL 已从项目目录拆分为公共服务。启动：

```bash
/Users/lihongwei/code/personal/shared-services/postgres/postgres.sh start
```

然后在 `.env` 配置：

```dotenv
DATABASE_URL=postgresql://turb:turb_local_dev@127.0.0.1:55432/turb_console
```

历史兼容 JSON 只会在对应 PostgreSQL 记录不存在且经过兼容入口时作为一次性种子读取；正常运行不从兼容文件回退。迁移过程不会删除兼容文件。查看状态：

```bash
/Users/lihongwei/code/personal/shared-services/postgres/postgres.sh status
```

其他本机项目需要使用 PostgreSQL 时，应在同一个实例中创建独立数据库和用户，不要共用 `turb_console`。具体用法见 `/Users/lihongwei/code/personal/shared-services/postgres/README.md`。

---

## 快速开始

### WebUI 授权码

WebUI 启动后，除 `/login` 外所有页面和 `/api/*` 接口都会校验授权码。推荐在 `.env` 中配置：

```dotenv
WEBUI_AUTH_CODE=你的授权码
```

也可以启动时直接传入：

```bash
python web.py --auth-code 你的授权码
```

优先级：`--auth-code` > `.env`/环境变量。若都未设置，启动时会在日志中生成并打印本次临时授权码。接口调用可使用登录后的 Cookie，或传 `X-Auth-Code: <授权码>` / `Authorization: Bearer <授权码>`。

`WEBUI_SESSION_SECRET` 可选；未设置时会从固定授权码派生稳定的 Session 签名密钥，修改授权码后已有登录会自动失效。

### 1. 配置邮箱源

#### Outlook 邮箱池

准备外部导入文本（示例文件只描述格式，不是运行时库存）：

```bash
cp 用于注册的邮箱.txt.example /tmp/outlook-import.txt
```

每行格式：

```text
email----password----clientId----refreshToken
```

也可以在 WebUI 的「邮箱池」页面导入；导入弹窗先预览新增、已存在、重复和无效行，确认后将资源及本地永久导入事实一起写入 PostgreSQL，不保存或改写源文件，也不创建注册账号。Email Butler v2 不提供外部素材永久事实写接口，这类证据以 `local_only` 留存，不等待已退役的远端同步。命令行可使用 `tools/maintenance/import_outlook_pool.py --file PATH`。

#### 通用 API 邮箱

每行格式：

```text
email----code_url
# 可选第三段：带时区的邮箱/取码有效期
email----code_url----2026-10-28T12:00:00+08:00
```

网页导入也可填写批次有效期；每行第三段优先。过期邮箱不计可用、不再领取或取码，原任务保留原邮箱身份。没有提供有效期时兼容旧两段格式，不推测期限。

取码接口顶层返回 `success: false` 且 `code: invalid_access` 时，立即结束本轮收件并报告“邮箱失效：邮箱不存在或已撤销”（`email_resource_invalid`），不再等待到收件超时；任务仍保留手动重跑入口。

账号补密码、改密及刷新 AT 的结果确认上述失效码时，自动给本次原邮箱及其对应资源记录“邮箱失效”，可在账号列表按邮箱状态筛选。写入前校验当前执行租约和账号原邮箱；普通收件超时、网络故障或服务鉴权失败不自动标记，历史改密未知回执与手动重跑资格保持原样。

在 `config/email.py` 设置：

```python
EMAIL_SOURCE = "generic_api"
```

或使用组合来源：

```python
EMAIL_SOURCE = "outlook,generic_api,email_butler"
```

#### 子邮箱统一由 Email Butler 管理

子邮箱的生成、累计额度、后缀策略和库存状态统一在 **Email Butler** 管理。
生产入口：[Email Butler → 子邮箱](https://email-butler.leeseven.com/)；[库存与交接规则](docs/workflows/email-resources.md)。
Turb 仅负责导入、领取和使用邮箱；新任务通过 `email_butler` 来源领取完整地址。
HME 当前每个母地址累计上限为 1 个、后缀 6 位；Hotmail、Outlook 和其他
微软邮箱分别保存上限与后缀策略。所有子邮箱仅在 Butler 手动点击生成，
启动、导入和同步不会自动补充或替换地址。Turb 不再生成任何来源的新子地址。
Butler 导入支持 HME、Outlook / Hotmail、Cloudflare 和 mail.com；新版通过完整地址对应的 OpenAI 长期租约读取，服务端负责各来源的精确收件验证。独立 Outlook、通用 API 等本地来源保持各自连接器。

「邮箱池 → 历史子邮箱」保留旧子地址的完整地址、母资源、历史状态及关联账号或
任务，支持表头筛选、分页和复制，不提供生成、停用或恢复库存的操作。旧生成和
库存更新 API 返回 `410` 并提示到 Email Butler 管理。旧 `EMAIL_DERIVATION_*`
配置退出编辑页，仅保留旧环境和任务快照的解析兼容，不能重新开启本地生成。

历史子地址的原 `source`、owner、acquisition、固定收件配置和账本状态保留。
旧已保存生成请求仍可恢复原结果。普通失败、重启和结果不明继续原完整地址，
不作为新库存重新发放；CLI 的 `--mail-acquisition-id` 可复用原领取意图。
新远程领取在发请求前持久保存业务意图，超时、断连或响应无法解析时保留
`request_unknown`，恢复时仅使用原 acquisition，避免重复领取。

取码按原始完整收件地址隔离，不能直接读取母收件箱最新验证码。HME 转发可能
改写 `To`，因此会核对 `Received for`、保留的完整子地址及 HME 母资源证据；
当前目标平台的 SendGrid 邮件还可从 iCloud 原始 SPF 通过记录中完整还原收件地址，
仅接受已验证的发信域、明确 VERP 模板和同母证据，不按随机后缀子串猜测。
母地址存在子地址历史时，无法确认归属的邮件不会返回给母账号。同一完整地址的
认证在发码前取得独占租约，不同子地址可以并发。

收件配置有持久版本引用。更换最终 Gmail 不会让历史绑定静默改读新邮箱；应用
密码的版本化引用保留在数据库密文配置中，普通 API 不返回凭据或原始邮件。关联已有子地址
的母资源删除会停止新分配并保留恢复资料。实际转发目标迁移需要明确验证并切换
绑定的收件配置，不应仅覆盖全局邮箱字段。

统一管理、完整地址和收件证据约束见[邮箱资源与取码](docs/workflows/email-resources.md)。

#### iCloud Hide My Email（`icloud_hide`）

新注册只领取本地合格库存，不在注册时远端补号或创建邮箱。邮箱池支持独立 Outlook 四段、通用 API 素材，以及 Butler 已租用完整地址的粘贴恢复；新 Butler 库存通过 **从 Butler 导入** 按来源与数量申请长期租约。等待远端期间不持有业务数据库连接，批次进度、未知结果和原请求持久保存。

导入弹窗支持关闭后后台继续、重新打开查看进度及原批次重试；成功项保留，未确认项不换邮箱补足。点击“终止批次”后停止后续处理，保留已导入邮箱、原租约及未确认回执；已发出的请求仍保存结果。终止后不再继续该批次，右下角进度提示消失，可新建导入。原 `icloud_hide` 库存、历史子地址和固定 IMAP 收码路由继续保留。所有本地领取在同一 PostgreSQL 事务中保存稳定 owner、acquisition 与完整地址；重复导入不重置已有使用、保留或未知状态。详细规则见[邮箱资源与取码](docs/workflows/email-resources.md)。

Email Butler 对接使用 `/v2` 租约 API：人工导入只查询当前可用量，确认后由 Butler 分配 `service=openai` 的长期租约；不再按身份类型、域名或分组挑选地址。每项先保存幂等键和 `external_ref`，超时及重启后继续原请求；超出远端幂等保留期只能查询原租约，不重复随机分配。注册仍只领取本地已经完成导入的库存。

导入浮窗按 OpenAI 服务显示可用数量，并展示 Butler 返回的来源不可用、现有租约占用、历史占用限制和冷却数量。Butler 管理页的“未租用地址”只表示当前没有活动租约；历史导入保留标记或服务的 `new_only` 规则仍可能使这些地址不可导入，历史导入记录也不代表已确认注册成功。

历史 `source=icloud_hide` 的母地址及子地址保持原完整地址、owner、acquisition 和固定 profile。访问时将已知旧入口规范到 v2，并在 `email_butler_lease_bindings` 保存原客户端下的租约映射；没有有效原租约时明确报错，不申请替代邮箱。新旧地址统一通过 `/leases/{id}/code` 取码，保留挑战时间与稳定 `code_id`，单次等待最多 20 秒，总等待预算保持原配置。多投递返回 `ambiguous`，不任取最新邮件。

结果在本地事务内记录为 `local_only`，已使用记录不能被晚到失败覆盖；v2 没有原 `/identities/report` 或 `/service-facts/batch`，不伪造远端送达。邮箱列表和本地删除按完整地址核对账号当前邮箱及原邮箱，母邮箱、子邮箱分别判断，同一任务链改用其他邮箱成功不算原地址有账号。使用情况区分当前绑定、换绑旧址、领取未确认及历史注册等状态；没有本地址现存账号时可以本地移除，保留注册历史、原租约和子邮箱所需收码资料，单条与批量操作均显示结果。自动退租仍只开放删除前为 `available`、没有领取或注册等使用历史的邮箱，发送前再次复查。Butler 当前服务标签随租约结束，Turb 本地永久导入历史继续保留。完整规则见[邮箱资源工作流](docs/workflows/email-resources.md#本地删除与原租约退还)。

```dotenv
EMAIL_SOURCE=icloud_hide,email_butler,outlook,generic_api,cloudflare_domain
ICLOUD_HME_BUTLER_BRIDGE_ENABLED=True
ICLOUD_HME_INBOX_MODE=forward_butler
ICLOUD_HME_AUTO_CREATE=False
EMAIL_BUTLER_API_BASE=https://email-butler.leeseven.com/v2
EMAIL_BUTLER_API_KEY=专用客户端Key
```

Key 必须保持原稳定客户端并授权 `openai`。读取原租约需要 `leases.read`、`codes.read`；人工长期导入需要 `leases.create`、`leases.long_term`；显式删除需要 `leases.release`；限时租约续租还需要 `leases.renew`。连接测试分别展示认证及缺少的权限。v2 不要求 Turb 提供最终物理收件箱；已有 profile 和凭据版本保留，不覆盖历史路由。

v2 公开 API 没有封号邮件扫描，Butler 连接明确显示不支持，自动任务不反复提交无效扫描；独立 IMAP 等具备该能力的来源继续按原规则扫描。所有来源的旧本机入口禁止新生成子地址，已有生成请求仍可恢复，新库存由 Butler 管理。

桥接默认关闭。启用前先将完整历史身份导入 Butler，再运行受控迁移工具；工具默认只读预览，不初始化表、不写密钥。显式执行只改变原固定 IMAP profile 的引用，保留旧 profile 和版本化密钥，母资源和子地址的所有业务状态保持不变：

```bash
python tools/migrations/migrate_hme_inbox_to_butler.py
python tools/migrations/migrate_hme_inbox_to_butler.py --apply --receipt logs/logs/run/hme-butler-cutover.json
# 只读预览回滚；加 --apply 才恢复回执中的原路由
python tools/migrations/migrate_hme_inbox_to_butler.py --rollback logs/logs/run/hme-butler-cutover.json
python tools/migrations/migrate_hme_inbox_to_butler.py --apply --rollback logs/logs/run/hme-butler-cutover.json
```

尚无固定 profile、依赖全局配置的母资源可选加 `--include-unpinned-parents` 预览；执行时同样需要 `--apply --receipt`。扩展回执可精确恢复原字段缺失或 `null`，不会覆盖已有其他连接器。母子地址隔离和固定收件契约见[邮箱资源与取码](docs/workflows/email-resources.md#otp-与身份隔离)。

迁移需按项目数据库保护规则在短暂停任务后执行，不能借测试放行生产库。预览后路由发生变化会明确报 `email_cutover_route_changed`，重新预览即可重跑。回滚时恢复原路由回执、关闭桥接开关并恢复原收件服务；仅关闭桥接不会撤销数据库中的 profile 迁移。固定 Butler profile 保存 API 地址、最终收件箱和版本化 Key 引用，后续全局配置变化不会改变历史取码目标。

以下为保留的本机 sidecar 调试与回滚方式。先启动 `icloud-hme` sidecar，再到 WebUI「配置 → 邮箱 / OTP → iCloud 隐藏邮箱」填写服务地址，账号 ID 留空即可自动发现全部 active 账号；保存后点击“连接并同步”：

```dotenv
USE_EMAIL_SERVICE=True
EMAIL_SOURCE=icloud_hide
ICLOUD_HME_API_BASE=http://127.0.0.1:8081
ICLOUD_HME_ACCOUNT_ID=
ICLOUD_HME_AUTO_CREATE=False
```

turb 只保存别名库存、领取状态和所属 sidecar 账号 ID；Apple Cookie 和 iCloud App 专用密码保留在 sidecar 中。`ICLOUD_HME_ACCOUNT_ID` 留空时会自动发现并同步所有 active iCloud 账号，填写后固定使用指定账号（适合排障或回滚）。Gmail 转发收码支持本机 `forward_imap` 直连和生产 `forward_butler` 两种模式；本机调试/注册可直接连接 Gmail，生产链路仍由 Oracle Email Butler 接收。所有账号共用同一个最终 Gmail/Email Butler 收件箱，OTP 仍按原始隐藏邮箱地址匹配。每个注册任务领取一个别名，注册成功后永久占用；明确未消耗的失败任务才会把别名退回可用池。注册只领取已导入本地库存，空库存直接提示导入；`ICLOUD_HME_AUTO_CREATE` 不会重新开启注册时创建或同步。持续创建由 Oracle sidecar worker 负责，新增库存需手动导入 Turb。

收码前必须确认以下链路一致：

```text
隐藏邮箱别名 → Apple“转发到”Gmail → 本机 Gmail IMAP
                                  或 → Oracle IMAP IDLE → Email Butler PG
```

- sidecar 使用 Apple App 专用密码连接 `imap.mail.me.com` 时，设置 `ICLOUD_HME_INBOX_MODE=sidecar`，且 Apple“隐藏邮件地址 → 转发到”必须选择同一个 `@icloud.com` 邮箱。
- 如果隐藏邮箱实际转发到 Gmail，本机直接收码使用 `ICLOUD_HME_INBOX_MODE=forward_imap`：

```dotenv
ICLOUD_HME_INBOX_MODE=forward_imap
ICLOUD_HME_FORWARD_IMAP_EMAIL=你的_Gmail_地址
ICLOUD_HME_FORWARD_IMAP_PASSWORD=你的_Gmail_应用专用密码
```

- `forward_butler` 表示 Oracle 接收 Gmail 后写入 Email Butler PG。迁移顺序和验收边界见 [部署与维护](docs/deployment/operations.md)。Butler v2 按原长期租约、完整目标地址、服务及 `code_id` 取码，服务端负责投递证据验证，不能通过 IMAP 兜底绕过原租约。历史固定 IMAP profile 可通过上述工具受控切换，旧 profile 始终保留以便回滚。
- `forward_imap` 的 Gmail 应用专用密码加密保存在运行配置数据库中，不会写入仓库或日志。
- 本机收码使用共同的单调时钟截止时间，覆盖建连、登录、只读选箱、搜索、逐封读取和轮询；每步还受 `ICLOUD_HME_REQUEST_TIMEOUT` 限制。按最新候选使用 `BODY.PEEK` 取信，取得有效码即停止扫描并直接关闭连接，不等待 LOGOUT。日志仅记录阶段、数量和耗时。异常网络执行最多占用 8 个后台槽位，等待槽位也计入收码预算；晚到连接会被关闭，不接受超过总期限才返回的验证码。
- 真实 IMAP 连接使用 UID 搜索和读取，避免邮件删除引起序号漂移；批量封号邮件扫描每次最多读取 20 封并按响应 UID 归属，收码仍逐封读取并在取得有效码后立即结束。日期月份固定为英文，不受本机语言影响。
- Apple 账号页面“隐藏邮件地址 → 转发到”的已选地址和 sidecar 返回的 `forwardToEmail` 才是转发目标的依据，不要根据当前浏览器登录的是哪个 Gmail 账号推断。
- 新版 sidecar 会在别名列表返回 `forwardToEmail`。`forward_imap` 和 `forward_butler` 支持 Apple 先转发到中转邮箱再送到最终 Gmail，不要求直接目标等于最终邮箱；同步只检查转发拓扑，真正取码仍需核对完整目标地址。`sidecar` 继续要求 iCloud IMAP 能接收该邮件。
- 连接测试在 `forward_imap` 下应返回 `inbox_method=local_forward_imap`；在 `forward_butler` 下才返回 `email_butler_pg`。两种模式都要确认同步结果的 `forward_incompatible=0`。
- iCloud 创建别名有频率/数量限制。批量运行建议预先同步库存并保持 `ICLOUD_HME_AUTO_CREATE=False`，不要在遇到限流后高频重试。

sidecar 本地启动示例（具体账号导入方式以 sidecar 自带 README 为准）：

```bash
cd /path/to/icloud
go build -o build/icloud-hme .
./build/icloud-hme -addr 127.0.0.1:8081 -data ./data
```

#### Cloudflare 域名邮箱（`cloudflare_domain`）

在 `config/email.py` 设置：

```python
EMAIL_SOURCE = "cloudflare_domain"
EMAIL_DOMAIN = "你的域名"
QQ_EMAIL = "你的QQ邮箱"
QQ_IMAP_PASSWORD = "QQ邮箱IMAP授权码"
```

Cloudflare Email Routing 需要把域名邮件转发到 QQ 邮箱。此模式不调用 Worker 创建接口，仅本地生成地址并通过 QQ IMAP 取件。

#### 历史临时邮箱与接码订单

GPTMail（`gptmail`）、MailNest（`mailnest`）和 CloudMail（`cloudmail`）的旧账号继续使用各自的收件连接。所需配置分别为 `GPTMAIL_API_KEY`、`MAIL_NEST_API_KEY`，以及 `CLOUDMAIL_API_BASE` 和 `CLOUDMAIL_AUTH_TOKEN`。

Cloudflare Worker 临时邮箱（`cloudflare`）通过原邮箱 JWT 读取收件箱。`CLOUDFLARE_API_BASE` 指定 Worker 地址，`CLOUDFLARE_PATH_MESSAGES` 指定收件路径，默认 `/api/mails`。

MailCode（`mailcode`）和西瓜邮箱（`xigua`）沿用 PostgreSQL `mail_provider_orders` 中的原订单记录。`MAILCODE_API_KEY`、`XIGUA_API_BASE` 和 `XIGUA_API_KEY` 用于匹配和读取原订单。MailCode 将取码游标与候选验证码一起保存，支持分页及重启恢复。西瓜邮箱按原订单取码，并连续两次确认相同验证码。

#### Remail 开放 API（`remail`）

在 WebUI「配置 → 邮箱 / OTP → Remail」填写 API Key，并在通用邮箱设置的「邮箱来源」中启用 Remail。发起注册或换绑邮箱时，再选择本次使用 Remail。字段默认值由 `config/schema.py` 统一维护，以下为配置页字段示例：

```dotenv
EMAIL_SOURCE=remail
REMAIL_API_BASE=https://remail.aishop6.com
REMAIL_API_KEY=你的Remail_API_Key
REMAIL_PROJECT_ID=2
REMAIL_EMAIL_SUFFIX=outlook.com
REMAIL_SERVICE_MODE=purchase
REMAIL_SUPPLY_POLICY=public_only
REMAIL_ORDER_WAIT_SECONDS=30
REMAIL_REQUEST_TIMEOUT=20
```

项目 ID 和邮箱后缀应与平台项目列表一致。`purchase` 为可重复收件的长效购买，`code` 为短效接码，后续登录或账号操作能否收码取决于服务是否仍有效。`public_only` 只使用公开库存，`private_first` 优先使用自己的库存。订单未立即返回收件凭证时，客户端最多等待 `REMAIL_ORDER_WAIT_SECONDS` 秒；单次请求超时由 `REMAIL_REQUEST_TIMEOUT` 控制。接口说明见 [Remail 开放 API 文档](https://remail.aishop6.com/docs)。

注册和换绑统一通过 Remail coordinator。`remail_order_intents` 是下单事实表：先持久化 `prepared`，只有一个进程能 CAS 到 `submitting` 后发出付费 POST；POST 返回订单号后立即写入 `order_created`，再进行有界 GET 取回完整凭证。进程在 `submitting` 或 `request_unknown` 中断时只恢复原订单，不按幂等请求头自动重放 POST。订单交付前的私有凭证会先写入数据库，只有 durable 状态为 `delivered` 且凭证完整时才交给注册或换绑流程。

CLI 支持 `--email-source remail` 和 `--remail-acquisition-id PREFIX`。首次运行可以省略前缀，程序会按批次和序号生成持久标识；对未知订单重跑时必须复用同一个前缀，例如：

```bash
python main.py --count 1 --email-source remail --remail-acquisition-id cli:recovery-20261013
```

该参数是稳定标识前缀，不是供应商订单号；批量任务会在末尾追加 `:1`、`:2` 等序号。WebUI/任务恢复使用原注册 root 的 acquisition ID，续跑子任务不会另起一份领取意图。核验接口只返回脱敏订单摘要，不返回邮箱、取件凭证或供应商私有字段。

Remail 属于运行时按需领取来源，无需导入本地 Outlook 邮箱池。API Key 加密保存在运行配置数据库中。订单关联、状态和恢复所需私有取件凭据写入 PostgreSQL 的 `remail_order_intents`；注册成功后账号私有上下文也可引用该恢复事实。进程重启后优先恢复原意图和原订单号。缺少原领取意图或订单号时保持待核验，不按完整邮箱搜索最新订单，也不会改领其他邮箱。普通列表和日志不展示取件凭据。

下单网络超时、服务端结果不明或订单交付凭据等待超时时，注册和换绑任务进入 `request_unknown`，禁止直接重试下单；需先在 Remail 控制台核对原订单，避免重复扣费。短效订单失效后不会自动购买新邮箱代替原地址。

---

### 2. 配置注册驱动

WebUI 批量注册使用全局默认驱动；未显式指定 driver 的 CLI/API 调用也使用该默认值。全局默认可在 WebUI「配置 → 注册与账号 → 注册主链路」设置，Roxy API 和环境参数在「配置 → 浏览器 → RoxyBrowser」调整，对应字段为 `REGISTRATION_DRIVER`。配置默认值和可选项由 `config/schema.py` 统一维护。

#### 使用 RoxyBrowser 注册

```python
REGISTRATION_DRIVER = "roxy"  # 可选 protocol_oss_2 / roxy
ROXY_API_BASE = "http://127.0.0.1:50100"
ROXY_API_TOKEN = "你的Roxy API Key"
ROXY_WORKSPACE_ID = "你的workspaceId"
ROXY_PROJECT_ID = "你的projectId"
ROXY_ONE_PROFILE_PER_ACCOUNT = True
ROXY_REUSE_ACCOUNT_PROFILE = True
ROXY_DELETE_PROFILE_AFTER_RUN = False
ROXY_CREATE_USE_PROXY_POOL = True
```

如要无头：

```python
ROXY_OPEN_HEADLESS = True
```

Codex OAuth 使用独立的 `ROXY_CODEX_OPEN_HEADLESS` 开关，默认显示窗口；注册流程可以继续使用
`ROXY_OPEN_HEADLESS = True`。如果确认当前 Roxy 版本和 OAuth consent 页面支持无头模式，再单独将
`ROXY_CODEX_OPEN_HEADLESS` 设为 `True`。

#### 使用开源protocol-2 注册

```dotenv
REGISTRATION_DRIVER=protocol_oss_2
```

来源为 [wangshen233/turb-gpt-free-register-oss-20260928](https://github.com/wangshen233/turb-gpt-free-register-oss-20260928)，固定提交 `7df094e05e48a74eeacc4ff6e3c27165def21cae`。这是现行唯一的纯协议注册实现，使用独立的 AuthFlow / wreq。需要 Python 3.11+、`wreq==0.13.0` 和可运行的 Node.js；随项目依赖安装，不需要上游 WebUI、SQLite 或浏览器引擎。

在「配置 → 注册与账号 → 注册主链路」选择「开源protocol-2」后，新的注册批次使用该默认驱动；API 也支持通过 `registration_driver` 为单个批次指定。驱动使用邮箱验证码和密码，入队时冻结这一要求。邮箱领取/取码、代理租约、原密码检查点、任务进度、账号保存和后处理均使用本项目服务；失败后可通过原任务重跑，恢复原邮箱与已保存密码。`CODEX_OAUTH_DRIVER=same_as_registration` 对应本地 Protocol OAuth。账号高级搜索支持 `开源protocol-2`、`protocol-2` 或 `方式:protocol_oss_2`。

新注册恢复前置密码流程：验证码落地页或 `passwordless_signup` 分支会先尝试进入创建密码页、提交密码，再重新发码并继续验证；不要求静态 HTML 中存在密码链接。原身份续跑由持久化 Run 的执行类型识别，优先沿本轮实际密码、验证码、资料或回调状态继续，复用原候选密码。CLI 在仅预认证中断或候选密码尚未提交时，重试仍执行前置密码；不按执行次数跳过密码。密码创建明确被拒后仍保留原有邮箱验证回退，同时记录 HTTP 状态和白名单错误码；仅通过 OTP 取得 Token 可以保存账号，但不能视为密码已完成，缺项通过原生账号配置任务补齐。

上游组件与本地适配说明见 [UPSTREAM.md](core/kernels/protocol/protocol_oss_2/upstream/UPSTREAM.md)。原组件许可证为 AGPL-3.0，保留在该目录的 `LICENSE`；不将其标为主项目的 MIT 代码。上游独立邮箱、代理轮换、SQLite、凭据明文日志、付费套餐检测及内置 Codex OAuth 不接入。

失败诊断由外围适配记录；步骤内网络恢复由独立业务协调器控制，诊断写入不参与执行许可。普通模式也保留固定请求类别、HTTP 状态、白名单错误码及异常类型；不会保存凭据或远端正文。任务可区分认证前置传输失败、收到验证码后的传输失败、认证 HTTP 拒绝及资料确认后的会话未完成；资料已成功时，后续失败显示在登录态获取阶段。Roxy 的资料提交明确返回 `registration_disallowed`，或本地未决提交回执阻止新动作时，会显示对应的具体原因；原来的结果未知语义与重跑入口保留。普通和完整抓包均保留 `wrong_email_otp_code` 等固定错误枚举，不凭其他请求的错误推断当前动作失败。远端结果未确认时仍保留原身份和恢复断点；旧记录未保存的细节不会被推测补齐。后置 2FA 错误保留 enroll／activate、HTTP 状态或传输异常类型；配置 schema 不匹配单独显示为本地配置加载错误。

#### 历史注册方式与恢复

现行注册提供 `protocol_oss_2`、`roxy` 和 `sentinel_rs`。旧 `protocol`、`protocol_oss`、`roxy_oss` 及历史浏览器注册实现已退役，原始实现与许可证可通过 Git 历史查看，例如 `git show a4f20f3:core/registration/protocol/__init__.py`。

旧任务与账号的来源标签保留原值供查询；执行和重跑时自动将 `protocol` / `protocol_oss` 映射到 `protocol_oss_2`，将 `roxy_oss` 及旧浏览器标识映射到本地 `roxy`。旧已保存默认配置也按此规则读取，不批量修改历史数据库。新建任务的 API 显式驱动只接受三个现行值。账号查活、刷新 AT、补密码、2FA 和 Codex 的 `protocol` 驱动属于独立账号认证能力，继续使用。

### 驱动扩展与操作隔离

注册、刷新 AT、补密码、2FA、Codex OAuth、普通查活和套餐查询的可选驱动集中登记在
[`contracts/operation_drivers.py`](contracts/operation_drivers.py)，
[`config/operation_drivers.py`](config/operation_drivers.py) 保留配置层出口。配置 schema 从目录生成现有选项；
操作自己的解析入口继续负责配置、任务快照、历史值和能力开关，不能使用其它操作的别名。
协议版本与驱动分别登记，刷新 AT 的 v1/v2/v3 选择不会改变单版本操作。

代码按“内核 → 实现 → 操作”组织：

| 内核 | 实现 | 操作执行位置 |
| --- | --- | --- |
| 浏览器 `browser` | `roxy` | `core/kernels/browser/roxy/` |
| 协议 `protocol` | `local` | `core/kernels/protocol/local/`，AT 变体位于 `refresh_at/v1.py`、`v2.py`、`v3.py` |
| 协议 `protocol` | `protocol_oss_2` | `core/kernels/protocol/protocol_oss_2/`，独立注册执行与上游组件 |
| Rust `rust` | `sentinel_rs` | `core/kernels/rust/sentinel_rs/`，原生进程注册与结果核验 |

[`contracts/kernel_catalog.py`](contracts/kernel_catalog.py) 提供不可变身份和逐操作能力，
[`core/kernels/registry.py`](core/kernels/registry.py) 按已经解析的绑定懒加载对应入口。
`auto` 和 `same_as_registration` 是选择策略，由原操作服务按配置快照解析。
协议刷新 AT 的 `v2` 与注册实现 `protocol_oss_2` 是不同身份。

纯 HTTP、页面和认证状态转换在对应内核实现中；任务、账号保存、会话缓存、邮箱与代理租约、
回调结算和后处理留在原业务模块。旧公开入口保留兼容委托，通过显式回调把原操作上下文交给执行代码。
契约目录不初始化配置，不加载浏览器或协议实现；并发额度仍由统一调度管理。

新增实现时，先在所属内核登记实现，再逐操作登记规范值和静态能力，绑定相应执行入口，并补充
该实现自己的可用性检查，以及选择、快照和结果契约的直接相关验证。登记目录本身不会让新驱动
自动可用，也不会继承其它驱动的配置要求。公共层共享任务和资源管理，具体请求步骤、重试与恢复不合并。
`same_as_registration` 通过明确映射选择 Codex 实现，不将注册驱动名称直接视为 OAuth 能力。
邮箱换绑和 Codex Token 刷新继续使用各自的固定实现，不因本目录新增驱动选项。
Rust 内核当前以一次子进程交付已分配邮箱和代理，只支持 `generic_api` 邮箱来源，未接入
原身份续跑、交互式 OTP 和预提交密码检查点；来源、进程边界与恢复限制见
[Rust 内核接入契约](docs/architecture/rust-kernel-bridge.md)。

普通 Rust 刷新 AT 可在「配置 → 注册与账号 → 刷新 AT」设置 `SENTINEL_RS_REFRESH_BIN`，使用独立的刷新产物；留空沿用 `SENTINEL_RS_BIN` 的原有查找规则。部署可通过启动变量 `TURB_SENTINEL_RS_REFRESH_BIN` 固定该路径，优先于运行配置。注册、原生改密命令及携带原设备证据的严格回放仍使用原产物，保留已有账号的构建绑定；普通刷新不因独立产物而追加 Platform 授权，Platform AT/RT 仍只在 C2A 上传任务中获取。

---

### 3. 配置代理

在 WebUI「配置 → 代理与网络」设置唯一的默认代理池。注册、查套餐、查活、刷新 AT、补密码、补 2FA、邮箱换绑和 Codex OAuth 都向池领取租约；业务页面不再选择代理平台或直连。池内的 `PROXY_POOL_SOURCE` 可选 `1024proxy`（1024Proxy）、`711proxy`（711Proxy）或 `manual`（手动地址），`PROXY_POOL_DEFAULT_COUNTRY` 只为没有指定国家的池请求及缺少历史国家的账号动作提供默认值。默认国家可按中文名、英文名或国家代码搜索，单选后点击保存生效。保存来源或供给字段时，当前 API 来源必须已有对应提取配置，手动来源必须至少有一条完整代理地址；尚未配置代理不会阻止保存其他分组。

新注册的国家在「配置 → 注册与账号 → 注册主链路 → 注册国家」设置，对应 `REGISTRATION_COUNTRY`（默认 `JP`）。该配置支持多选，保存为逗号分隔的 ISO 两位国家码（如 `JP,US,VN`）；每个新任务在提交入队时从所选国家中随机取一个国家，冻结为任务的 `config_snapshot.proxy_country`，运行和重跑沿用原快照，不会中途换国家；CLI 未提供任务国家时也读取注册国家并从候选中随机选择。业务只向代理池申请对应国家，不读取池默认国家或供应商国家字段。缺少国家库存时由池按需求补货，不回退其他国家。新字段尚未配置时兼容读取原有效池默认国家、旧 1024Proxy 国家或 API 的 `region`；保存注册国家后与这些旧字段独立。已有任务优先保留原快照或实际出口国家，均缺失时才使用当前注册国家。

手动地址字段示例（在配置页填写，不要把真实凭据写入源码）：

```dotenv
PROXY_POOL_SOURCE=manual
PROXY_POOL_DEFAULT_COUNTRY=JP
PROXY_POOL="socks5h://user:password@proxy.example.test:1080"
```

手动地址也必须经过健康和实际出口国家检测；只填写 IP 时需要补全协议、端口及必要的认证信息。供应商提取、出口检测和补货在后台 worker 中执行，任务线程只领取 PostgreSQL 库存中的已检测线路。代理池采用 v2 唯一引擎，空闲时保持冷启动，真实任务领取后才激活对应来源和国家；缺少配置、数据库不可用或没有匹配国家的线路时不会回退直连。Roxy 与协议流程使用同一租约契约，Roxy 自动把已领取租约写入 Profile 的 `proxyInfo`。

已有账号优先沿用实际注册国家，未记录时使用池默认国家；多国查套餐按其业务国家列表领取。修改池来源、完整手动地址或平台参数只影响后续领取（包括已入队但尚未领取的任务）。等待中的新国家会动态建立供给状态，不要求预先写入国家列表；切换后旧配置停止新的申请并清理尚未交付的候选和槽位，已发放租约继续到当前动作结束，不在认证中途换 IP。旧任务保存的 `direct`、`pool`、`registration`、`provider:*` 来源不再覆盖当前池，也不阻止历史任务重跑。新配置缺席时，旧 `REGISTRATION_PROXY_MODE=pool/1024` 分别映射为手动来源和 1024Proxy；旧有效国家或供给 URL 的 `region` 可迁移为默认国家，缺失或随机国家采用明确的默认值 `JP`。保存新字段后以新字段为准。

WebUI worker 统计仅代表当前进程，库存容量和租约由 PostgreSQL 在多个进程间统一协调。将来新增平台只需扩展池的供应商适配与配置，不需要在每种业务里再接一次。停止代理池会等待 producer、检测 worker 和维护线程结束；到期仍有线程存活时返回未完成，不会同时启动另一代线程。

`PROXY_POOL_PREFLIGHT_MODE` 控制候选通过出口检测后的目标预检：默认 `light` 使用轻量 HTTP 预检，`rust` 使用 Sentinel 原生预检，`off` 仅检查出口 IP 和国家。预检失败的候选不会发布为可用库存，错误保留在资源记录中；不再提供旧版注册预检开关和国家白名单。

初始 profile 取池默认国家、`PROXY_POOL_COUNTRIES` 额外国家，以及 `PLAN_CHECK_COUNTRIES` 的并集；同一来源、配置和国家只建立一份 profile，真实领取还可动态增加其他国家。`PROXY_POOL_COUNTRIES` 不替代注册国家，也不改变 `PLAN_CHECK_COUNTRIES` 的业务国家和顺序；列表中的国家没有真实需求时不会自动申请库存。国家代码支持换行、逗号或空格分隔，保存时自动大写、去重并校验 ISO 两位代码。WebUI 的“代理池预热国家”和“独立查套餐国家列表”统一使用单行多选入口，可按中文名称或代码搜索、选择和移除国家；国家目录只表示可填写的 ISO 国家和地区范围，不代表供应商在所有地区都有可用库存。静态池同一完整 URL 来源的普通与国家 profile 可领取同一份已检测库存，指定国家时仍校验实际出口，不复制 endpoint 或放宽独占、冷却与 IP 次数限制。

代理池的默认策略是每个 profile 最大容量 20、每个活动 profile 最少保持 2 条可用库存，代理不足时持续等待补货或线路释放，领取时要求剩余寿命至少 300 秒，空闲回收阈值 300 秒，共享检测 worker 数 2。`PROXY_POOL_WAIT_TIMEOUT=0` 表示持续等待，可手动停止任务；设为正数时才限制领取总等待时间并在到期后失败，调用方显式指定的 `timeout` 仍按指定期限执行。等待进度每 30 秒记录一次，供应商提取和出口检测仍使用各自的有界预算并退避重试；缺少配置或不可能满足的寿命策略仍立即报错。`PROXY_POOL_MAX_SIZE` 约束各 profile 的活动槽位，包含正在提取、可用、独占及共享占用的线路，不为补足本国库存退役其他国家的库存。

`PROXY_POOL_MIN_READY` 表示每个活跃来源/地区预留的空闲底数，只计算剩余寿命足够、没有任务占用且锚点有效的可立即领取线路。配置为 5 时，后台以 5 条空闲线路为目标；有 3 个任务等待时，目标是 8 条，仍受该 profile 最大容量限制。提取中的槽位只抵扣重复补货，不算可用线路。供给先在 PostgreSQL 的容量事务中预留槽位，再访问供应商；所有槽位都被独占或共享任务占用时不会额外申请一批候选。供应商失败、取消、停止或配置失效时，未交付的预留槽位会收口。

注册和认证使用独占子租约 `pool_leased`；只有套餐查询明确启用复用时才使用 `shared`/共享子租约。正常释放进入按 `PROXY_1024_RECENT_TTL` 配置的 cooldown，冷却结束且剩余寿命足够时可再次领取。明确的线路传输故障会保留故障原因并隔离该资源；复用次数耗尽后不再领取，最后一个活跃子租约释放后退役。v2 不再周期复检同一 endpoint 或自动确认换 IP。维护线程只处理过期、空闲和终态历史；无活跃关联的库存终态保留 7 天后分批清理，任务子租约历史保留。`PROXY_POOL_MIN_TTL` 必须小于供应商会话时长，并为检测预留时间；不能把新租约视为已经换了出口 IP。

每个来源和国家由独立 producer 保留候选批次，候选通过有界队列交给共享检测 worker。供应商请求使用当前 profile 的 `region` 和会话时长，单批数量由 `PROXY_POOL_BATCH_SIZE` 控制；一次返回的整批线路全部保留在 pending，只有存在可用槽位时才取出校验。剩余候选用完或过期后才申请下一批，等待期间不会重置供应商原始租约寿命。`PROXY_POOL_PENDING_MIN_REMAINING` 默认 600 秒，剩余寿命不超过该值的候选会被丢弃；设为 `0` 时只丢弃已经过期的候选。供应商参数说明可参考 [1024Proxy 动态住宅 API 文档](https://help.1024proxy.com/1024/1024proxy/dynamic-residential-traffic/api)，数据库连接池说明见 [Psycopg 连接池文档](https://www.psycopg.org/psycopg3/docs/advanced/pool.html)。

单条候选的出口检测有独立的 API 超时预算；发生 HTTP、连接或超时错误时，清理该候选并继续检查后续候选。供应商申请使用独立的提取预算，申请失败会清理预留槽位并退避；停止、取消或配置切换会中止尚未交付的候选。业务领取仍沿用调用方原有的等待期限，不因后台继续补货而重置。候选故障日志只记录稳定错误原因和必要的脱敏信息。

WebUI「代理与流量」中的“代理池库存”只显示脱敏库存快照、状态和统计，不提供领取或释放操作。当前配置页的代理池字段只保存策略；完整供应商 URL、账号和密码加密保存在运行配置数据库中。

1024Proxy 推荐基线：

```dotenv
PROXY_POOL_SOURCE=1024proxy
PROXY_1024_API_URL=https://white.1024proxy.com/white/api?region=US&num=1&time=30&format=1&type=txt
PROXY_POOL_DEFAULT_COUNTRY=US
REGISTRATION_COUNTRY=US
PROXY_1024_PROTOCOL=http
PROXY_1024_SESSION_MINUTES=30
PROXY_1024_API_TIMEOUT=12
PROXY_1024_ACQUIRE_TIMEOUT=60
PROXY_1024_VALIDATE=True
PROXY_1024_VALIDATE_ATTEMPTS=2
PROXY_1024_RECENT_TTL=1800
PROXY_1024_ACQUIRE_INTERVAL=0.6
# 独立库存默认值：每个 profile 容量 20，最少可用 2，代理不足时持续等待
# 额外初始国家；不替代注册国家或 PLAN_CHECK_COUNTRIES，没有真实需求时不申请库存
PROXY_POOL_COUNTRIES=
PROXY_POOL_MIN_READY=2
PROXY_POOL_MAX_SIZE=20
PROXY_POOL_WAIT_TIMEOUT=0
PROXY_POOL_MIN_TTL=300
PROXY_POOL_PENDING_MIN_REMAINING=600
PROXY_POOL_MAX_IDLE=300
PROXY_POOL_WORKERS=2
# 注册与续跑遇到当前关键请求403或传输故障，共用最多3次换线（含初始线路最多4条）
REGISTRATION_PROXY_RETRIES=3
REGISTRATION_PROXY_RETRY_DELAY=1
# 查活/刷新 AT 申请线路遇到重复租约时，额外换线重试；不重跑已提交的认证步骤
ACCOUNT_ACTION_PROXY_RETRIES=2
ACCOUNT_ACTION_PROXY_RETRY_DELAY=1
```

- 后台按固定供给参数补充库存并检测实际出口国家；实际国家与请求国家不一致时，该库存不会发布给任务。
- 领取与释放通过 PostgreSQL 原子租约完成，多个 WebUI/CLI 进程共享同一库存；供应商白名单 API 没有单独的远程释放调用。
- 默认国家必须选择明确的 ISO 两位代码；池不使用随机国家替代业务目标国家。
- 粘性时间延长本身不产生流量，只有浏览器实际发出请求才消耗代理流量。30 分钟是注册 + 邮件等待的最低建议值，必要时可设更长。
- 日志和 UI 只应显示脱敏后的代理端点/出口 IP；完整 API URL 属于私密配置，加密保存在运行配置数据库中。

账号动作参数在「配置 → 注册与账号」按功能集中：「查询套餐」「查活」「刷新 AT」「补密码」「补 2FA」「邮箱换绑」分别维护对应执行参数；「账号补全」保留组合补全开关、Codex OAuth、通用认证上下文和共享代理重试参数。这里只维护动作开关、预算和重试等行为；代理来源统一由池管理。查套餐、查活使用已有 Token，但也领取池租约。独立查套餐仅在开启“查询支付方式”后为有效 Plus 优惠创建一次结账预检会话。邮箱、短信、CPA/Sub2、提链服务和 Roxy 控制 API 仍使用各自连接配置。

在「注册与账号 → 查询套餐」中可设置 `PLAN_CHECK_PROXY_ALLOW_REUSE`（查询套餐允许复用 IP），默认 `True`，保存后热加载。它仅影响使用代理池的查套餐（1024Proxy/静态代理池）：允许复用 IP；1024Proxy 仍验证出口国家，静态代理池仍使用健康校验。设为 `False` 后查套餐恢复严格独占和冷却。开启复用时，`PLAN_CHECK_PROXY_REUSE_LIMIT` 默认 `3`，取值范围 `1-100`，按实际出口 IP 在租约有效期内累计，包含首次租用；释放或进程重启不会清零，达到次数上限后会换线。注册及认证任务继续使用独占租约，其他账号动作不受此开关影响。

账号页独立「查套餐」支持 `PLAN_CHECK_COUNTRIES`，默认按 `JP / VN / IN` 查询。可在「配置 → 注册与账号 → 查询套餐」按中文名称或代码搜索并多选国家，收起时为单行摘要，保存时自动大写、去重并保留选择顺序；留空回到按账号注册国家的单次查询。国家列表和业务预算在任务入队时冻结，手动重跑沿用该任务的国家列表；实际代理来源在领取时读取当前池配置。注册同步查询、注册自动补查及注册任务内套餐重跑仍沿用原有单次查询。

「配置 → 注册与账号 → 查询套餐」中的 `PLAN_CHECK_AUTO_REFRESH_AT_ENABLED`（AT 失效时自动刷新）默认 `True`。独立查套餐在 AT 缺失、本地判断已过期或套餐接口返回 HTTP 401 时，按「刷新 AT」配置的驱动、协议版本及线路策略自动刷新一次；确认新 AT 保存成功后继续查询失败国家，已经成功的国家保留结果。每个执行实例最多自动刷新一次，刷新失败会记录具体原因和阶段，普通手动重跑仍可使用。新任务入队时保存该开关及刷新配置快照；缺少此项的历史任务只在手动重跑时读取当前开关，其他已冻结选项保持原值。此开关不影响注册同步查询、注册自动补查或注册任务内套餐重跑。

多国家查询只使用检测到对应国家出口的线路，不会把账单国家、注册国家或未知出口当作本次查询国家。使用 1024Proxy 时，同一个供应商连接按国家维护独立库存 profile；配置国家和真实请求国家均可建立 profile，供给由真实需求激活，各 profile 分别受 `PROXY_POOL_MAX_SIZE` 限制；实际 IP 复用次数仍按持久租约统一核验，代理池库存页显示各国统计。静态代理池也按目标国家区分 profile，在有界检测预算内挑选实际出口匹配的候选；确实没有对应国家线路时按该国等待预算记录失败。`PLAN_CHECK_COUNTRY_WAIT_TIMEOUT` 默认 `60` 秒，可设 `5–300` 秒；每个国家首轮领取只占用最多 5 秒切片，缺货即轮转其他国家，后续公平补试继续消耗同一国家在原 Run 内累计的 60 秒等待预算，不因切片或进程恢复重置。每个 Run 的截止时间、等待切片和 HTTP 尝试次数写入 `operation_runs.data.plan_country_progress`，恢复时沿用原预算。

每个国家完成后立即保存其 Go / Plus / Team 活动、时间和状态；一国失败不影响其他国家，失败国家保留上次成功快照并标明历史。账号列表仅显示 Team / Plus / Go 三个套餐标签，免费试用使用绿色，半价使用蓝色，无优惠或待查询使用灰色。完整国家结果、失败原因、历史时间和活动证据继续在现有浮窗与详情中查看，悬浮、聚焦、点击、键盘和滚动定位保持可用。部分国家失败时，任务标为「部分成功」，可继续重跑。全部失败、取消和重启中断分别显示。`PLAN_CHECK_PAYMENT_METHODS_ENABLED`（查询支付方式）默认 `False`，位于「配置 → 注册与账号 → 查询套餐」。关闭时只查询套餐、优惠和额度，不创建结账会话，减少额外耗时与网络失败；开启后，独立查套餐会为每国当前最优的有效 Plus 活动创建一次结账预检会话，按实际响应显示 `cs_live` / `oaics`、可用支付方式以及应付金额和币种；金额未知时不显示为零。Go / Team 活动及注册流程内查询只保留优惠资格，不创建预检会话。支付方式是服务端本次返回的选项，不代表已绑定或已支付；本流程不会提交支付或确认订阅。支付预检失败仍保存套餐优惠，并将任务标为「部分成功」供重跑；旧记录或未执行预检的活动显示「支付方式待查询」。每国预检最多使用 60 秒预算，同一次预检不重发创建请求。该开关在新任务入队时冻结，手动重跑沿用原任务设置，正在执行的任务不因配置切换改变查询范围。切换开关不会主动清理账号或历史任务；关闭后的新查询按原规则更新优惠快照，未执行预检的支付字段显示待查询，旧证据仍可从历史任务查看。

套餐优惠同时解析 `accounts/check` 的 `eligible_promo_campaigns.team`，例如 `team-1-month-free`（Business 免费试用 1 个月）；Team 的优惠、期限与活动证据保存在原有快照，并显示在列表、优惠浮窗、详情与任务结果中。优惠筛选使用独立轻量投影，按真实套餐、优惠类型、折扣与期限动态生成选项，不再固定列出重叠的免费、半价和期限入口。新旧筛选均沿用历史成功快照，失败不清空资格；同一优惠跨国家只计一个账号，折扣和期限必须来自同一条活动。旧筛选链接和批量固定名单继续兼容。Team 资格使用上游实际返回的活动，支持已有个人付费套餐的账号。历史缺少 Team 记录时显示待查询，重新查套餐后更新。存储和迁移规则见[优惠查询投影](docs/architecture/storage-architecture.md#优惠查询投影)。

历史单国优惠也按 Team / Plus / Go 展示；浮窗中的国家只读取对应成功查询快照的实际出口国家，没有记录时显示「国家未记录」，不借用注册国家或当前线路配置。完整优惠期限仍保留在浮窗中。

---

### Team 管理后端

Team 管理引用已有账号，通过 `/api/teams` 提供绑定探测、工作区配置、成员与邀请读取、候选解析、本地加入预检和持久批量受理。现代界面支持列表与工作区详情。[HTTP 契约](docs/superpowers/specs/2026-11-27-team-management-api-contract.md)与 [OpenAPI](contracts/teams.openapi.json)约束前端和接口。后台使用现有 Task/Run 网关，任务中心支持精确 `team_id` 筛选。

Team 管理列表可从操作菜单删除工作区。删除会清理本地绑定、成员、邀请、加入请求、会话和账号归属，并保留托管账号、远端工作区及任务中心历史。同一远端工作区可以重新绑定。`DELETE /api/teams/{team_id}` 接收当前 `expected_revision` 与统一幂等键。尚有未完成任务时返回 `team_active_tasks`，配置版本变化时返回 `revision_conflict`。

成员页的「调整角色」支持所有者（Owner）、管理员和成员，也可勾选当前页成员批量提交。`POST /api/teams/{team_id}/members/roles` 接收固定 `member_ids`、目标 `role` 与统一幂等键，持久受理后逐项执行、回查角色并保存结果。未关联本地账号的远端成员也能调整。降低现任管理母号的角色前需先更换管理母号，工作区始终保留 Owner。个别成员失败继续处理后续成员，具体原因和逐项任务可在任务中心查看。重跑和重启恢复先回读远端成果。

成员页的「退出工作区」与「批量退出工作区」使用各成员自己的账号认证，支持普通成员退出停用工作区。`POST /api/teams/{team_id}/members/leave` 接收固定 `member_ids` 与统一幂等键，逐项任务在任务中心显示结果并支持重跑。退出成功后，成员转为「已退出」，同时处理邀请占用和本地 Team 归属，释放后的账号可加入其他 Team。尚有进行中的邀请或较新加入事实时显示具体原因。现任管理母号需先更换管理账号，未关联本地账号的成员需使用自己的账号退出。上游对停用空间的 Owner 另有退出限制，任务会展示具体原因。确认弹窗会提示退出后失去工作区访问权限。

同步同时记录工作区可用状态、核验时间、具体错误与任务引用。管理母号不可用时，使用已关联成员的既有认证只读核验工作区。精确工作区的 `is_deactivated=true` 显示为「工作区已停用」，认证、网络或单个成员不可见显示为待核验。同步失败时，成员与邀请名单保留上次成功快照，页面标注其时间。已明确停用的空间在成员退出后继续保留原停用证据及核验时间，同时更新最近同步的失败原因；取得新的明确可用证据后更新状态。

「归档账号」集中显示所有已归档账号，包括 Plus、Team 和已废账号。活跃、Plus、Team 列表只显示各自范围的未归档账号，活跃列表另外排除仍在贩卖区的本机账号。单独归档或批量归档后，账号从原列表移入「归档账号」。解除归档后，账号按当前套餐、Team 归属和销售范围重新显示。具有 Plus 和 Team 两种身份的未归档账号可在两个列表中查看。

账号从其他套餐变为 Plus 或首次确认加入 Team 时会自动解除旧归档。手动归档后，重复查到 Plus 或确认同一成员关系会保留归档标记。套餐查询失败保留上次套餐，只有 Plus 优惠的免费账号仍按免费套餐归类。

账号查询支持 `plus_scope=plus|non_plus|all` 和 `team_scope=team|non_team|all`，两者省略时均为 `all`。Plus 视图使用 `plus_scope=plus&archived=0`，Team 视图使用 `team_scope=team&archived=0`，活跃视图使用 `plus_scope=non_plus&team_scope=non_team&archived=0`，归档视图使用 `archived=only`。活跃视图的列表、轮询、计数、分面及批量名单统一排除内置 `local` 来源中尚未释放的销售条目；`archived=all` 仍能读取源账号。

「额度」列支持按已保存的完整窗口组合多选筛选，例如 `DAY` 与 `5H + DAY`；同列多选取并集，并与其他列条件联动。无窗口时可按未查询、查询中、查询失败、未返回窗口筛选；本次查询失败但保留历史窗口的账号仍按显示的窗口组合匹配。筛选同时用于分页、轮询、计数、跨页选择及批量账号范围。

新增加入遵守单账号单本地 Team 占用。已购席位未知时必须配置含母号的 `planned_member_limit`；已购为零不回退。成员、邀请及本地预留去重后评估容量，名单不完整时等待同步，不将未知人数算作零。远端加入与本地保存分别记录，未知回执、停止或失败不会自动释放可能已产生效果的占位，同 Team 可继续或重跑。具体恢复、事实消退和加密会话边界见[存储架构](docs/architecture/storage-architecture.md#team-工作区与加入事实)。

批量名单通过既有 selection API 的 `team_join/v1` 和 `parameters.team_id` 固定；通用批量创建目录继续只列原六类操作，Team 专用元数据位于 `selection_operations`，执行提交走 `/api/teams/{team_id}/join`。所有新 Team 写入使用统一幂等键命名空间，读接口与 `join-preview` 不登录、不请求远端、不写入占位。

Team 详情的“邀请外部账号”可以填写未由本系统管理的朋友邮箱。`POST /api/teams/{team_id}/invitations/external` 接收单个 `email` 和统一幂等键，返回原有固定请求回执；HTTP 202 仅表示已排队。后台只由母号发送普通成员邀请，对方自行接受，不创建本地注册账号。邀请与成员列表将未关联账号显示为“外部账号／非本系统管理”。邀请确认后显示“等待对方接受”，后续同步确认同一工作区成员后才显示“已加入”。外部邀请计入席位；重跑和重启恢复保持仅邀请模式。已在本地管理的邮箱返回 `account_managed`，通过原“加入账号”入口操作。

第一版后端的验证范围、真实单账号验收及当时未达的预检性能目标见[后端验收记录](docs/superpowers/reviews/2026-11-27-team-backend-acceptance.md)。该记录描述当时的验证和部署状态。

### 4. 配置 Codex OAuth

如不需要 Codex，关闭：

```python
ENABLE_CODEX_AUTO = False
```

如需要自动授权：

```python
ENABLE_CODEX_AUTO = True
# config/codex.py
CODEX_OAUTH_DRIVER = "roxy"  # 可选 protocol / roxy / same_as_registration
```

接码配置在 `config/codex.py`：

```python
CODEX_PHONE_ENABLED = True  # 默认开启；关闭后遇到手机号或手机短信验证会报错退出
SMS_PROVIDER = "l"        # 可选 grizzly / l / h
SMS_API_KEY = "你的 GrizzlySMS key"  # 仅 GrizzlySMS 需要
SMS_SERVICE = "openai"
SMS_COUNTRY = "117,2,148" # Grizzly 可按顺序配置备用国家；无号/超价时自动切换
SMS_MAX_PRICE = ""       # 单号价格上限（不是固定成交价），留空=不限；实际价以平台返回为准
SMS_AUTO_SELECT_COUNTRY = True      # Grizzly 每批次按价格上限内的短信成功率自动选国
SMS_AUTO_COUNTRY_MIN_RATIO = 25     # 排除成功率高但统计量太少的国家
SMS_MAX_RETRIES = 10
SMS_CODE_WAIT = 120                 # 单个号码等待短信的硬上限
CODEX_PHONE_TOTAL_TIMEOUT = 300     # 手机验证整段硬预算
SMS_POLL_INTERVAL = 5

# 若 SMS_PROVIDER="h"，H 固定复用：
#   SMS_SERVICE -> H projectId
#   SMS_COUNTRY -> H country
H_API_BASE = "http://localhost:8788"
H_ADMIN_AUTH_CODE = "你的H后台授权码"
```

WebUI 在「配置 → 邮箱与验证码 → 接码平台 → 通用接码」提供“启用手机接码”开关。未配置接码 API Key 或本地取号服务授权码时，仍可发起 Codex OAuth；只有开启手机接码且实际遇到手机验证时才检查对应通道配置。关闭开关后，不需要手机验证的授权照常完成；遇到手机号或手机短信验证码挑战时，任务明确报错退出，不取号、不等待短信，失败后仍可手动重跑。

#### 本地 L 接码服务

`SMS_PROVIDER="l"` 时，本项目把 L 服务作为内部接码客户端依赖。这里仅记录客户端必须遵守的接口约定；L 服务自身的后台管理、完整错误码和调试示例不属于本仓库文档范围。

配置统一通过 WebUI「配置 → 接码平台」保存到数据库，不要把授权码写入源码：

```dotenv
SMS_PROVIDER=l
SMS_SERVICE=openai
SMS_COUNTRY=10
SMS_MAX_PRICE=0.05
L_API_BASE=http://localhost:8788
L_ADMIN_AUTH_CODE=你的后台授权码
```

所有请求均为 JSON，并携带 `Authorization: Bearer <L_ADMIN_AUTH_CODE>`：

| 用途 | 接口 | 本项目发送 | 本项目读取 |
|---|---|---|---|
| 获取号码 | `POST /api/admin/l/take-phone` | `service`、`country`，可选 `maxPrice` | `item.id`、`item.phone` |
| 获取验证码 | `POST /api/admin/l/fetch-code` | `id` | `code`；空字符串表示继续等待 |
| 释放号码 | `POST /api/admin/l/release` | 单个 `id` 或批量 `ids` | `released` / `updated`、`failed` |

`item.id` 是 L 服务的号码记录 ID，必须原样保存并用于后续取码和释放；`item.phone` 会在客户端按 `L_PHONE_PREFIX` 做号码规范化。服务返回非 `200`、`error`、`NO_NUMBERS` 或 `NO_BALANCE` 时，客户端会转换为对应的接码异常。号码使用完毕或任务失败后由现有释放/取消流程处理，不要在业务流程外重复释放。

`SMS_CODE_WAIT` 是单个号码等待短信的硬上限，`CODEX_PHONE_TOTAL_TIMEOUT` 是取号、页面操作、
等待短信和换号合计的整段硬预算。号码超时后，取消任务会交给后台持久化队列，不再阻塞注册线程。

GrizzlySMS 的订单取消不是“取号后立即取消”：程序会把待取消订单持久化到
`logs/run/sms_cancel_queue.json`，由单一后台 worker 根据平台允许的时间执行取消。
`EARLY_CANCEL_DENIED` 会按平台返回时间或退避策略延后处理，不会高频轮询；WebUI 重启后会自动恢复队列。
`logs/run/` 是运行时私有目录，不得提交 Git。手机号国家选择会按号码国际区号同步页面国家选项；如果页面明确只允许
WhatsApp 而不是 SMS，当前号码会判为不可用并进入换号流程。

CPA 授权地址来源：

```python
CODEX_AUTH_URL_SOURCE = "cpa"
CPA_MANAGEMENT_URL = "你的CPA管理地址"
CPA_MANAGEMENT_KEY = "你的CPA管理密钥"
```

### 当前设计与适配规则

下面这些规则同时适用于 WebUI 自动注册、单账号操作、批量操作和 CLI。修改相关功能时必须一起检查所有入口，不能只修其中一条链路。

#### 代码分层与运行时

- 项目按 `config/`（声明式默认值）→ `core/`（驱动与业务服务）→ `webui/routes/` 和 `main.py`（WebUI / CLI 入口）分层；`core/` 不反向依赖 `webui/`。
- 注册由 `core.registration.dispatcher.run_registration()` 按 `REGISTRATION_DRIVER` 分发，Codex OAuth 由 `core.codex.oauth.run_codex_oauth()` 按 `CODEX_OAUTH_DRIVER` 分发。驱动必须使用统一参数和任务进度上报接口。
- `webui/app.py` 只负责组装应用；领域路由位于 `webui/routes/`，`webui/runtime.py` 负责启动恢复和后台 worker。新增长期任务时必须补充启动恢复，避免重启后记录永久停在 `running`。
- WebUI 只维护现代界面，统一使用 `webui/templates/index.html` 和 `webui/static/js/pages/` 与 `webui/static/js/shared/`。旧书签中的 `?ui=legacy` 和浏览器保留的 `ui_mode=legacy` Cookie 仍返回现代页面。
- 配置页保存到运行配置数据库并热加载，不修改 `config/*.py`。需要读取热加载值的运行时代码应通过配置模块访问，避免 `from config import X` 形成过期绑定。

#### 邮件验证码

- iCloud 隐藏邮箱转发到 Gmail 时，本机可使用 `Gmail IMAP → turb` 直接取码；生产 `forward_butler` 链路仍是 `Gmail IMAP IDLE → Email Butler PostgreSQL → turb HTTP API`。
- 统一 Email Butler 的生产配置使用 `EMAIL_SOURCE=email_butler`；历史 `icloud_hide` 通过显式桥接及固定 profile 继续取码，本机 IMAP 仅保留为调试或回滚方式。
- turb 的账号、邮箱池、注册任务和账号操作任务均以本机 PostgreSQL 为主存储；JSON/TXT 只作为兼容导出或输入文件。项目运行时不再使用 SQLite。
- OTP 查询必须携带任务开始时间并按目标别名精确匹配，避免并发任务互相拿错验证码。轮询间隔由 `OTP_POLL_INTERVAL` 控制，Butler 已经接收到邮件时只做轻量查询。

#### 代理与地区

- 所有注册及账号动作都通过代理池领取，不回退到其他来源、其他国家或直连；后台补货和检测有独立预算，任务遵循原有等待和重跑规则。
- 每个注册任务领取独立租约，实际出口国家写入任务和账号。注册结束后的账号动作仍从统一代理池领取，优先沿用账号注册国家。
- 注册完成后立即查套餐时，优先复用仍有效的注册代理并在释放前同步落库，从而保证套餐/Plus 资格查询与注册出口一致；历史账号或手动操作再按账号已保存地区领取线路。
- 住宅代理只用于访问 OpenAI/ChatGPT 的账号功能。邮箱、短信、CPA、sub2api、提链服务、Roxy 控制 API 和其他本地接口保持直连，不得套用住宅代理，也不得把系统 `HTTP_PROXY/HTTPS_PROXY` 意外注入这些客户端。
- UI 中选择的地区、供应商 API URL 的 `region` 参数、Roxy Profile 的代理字段、任务日志与账号记录必须保持一致。完整代理 URL、用户名和密码加密保存在运行配置数据库中，日志和 UI 只能显示脱敏信息。

#### 711Proxy 与统一代理供给

「配置 → 代理与网络 → 代理来源」支持 `1024proxy`、`711proxy` 和 `manual`。供应商的 URL 参数、数量上限和会话寿命由 `core/proxy/sources.py` 管理；`core/proxy/supply.py` 共用提取、候选去重、出口检测和失败回收，业务任务仍只从统一库存领取。切换来源只影响后续领取；旧来源停止补货，已发放租约保持到释放。

711 当前接入[动态住宅代理 GB 的白名单 API](https://docs.711proxy.com/proxies/residential-proxies-gb/markdown)：先在 711 面板将调用 API 的公网 IPv4 加入白名单，选择对应套餐、代理主机并生成完整 URL，然后填入配置页。API 提取绕过系统代理，请核对白名单对应的是服务进程直连出口。

```dotenv
PROXY_POOL_SOURCE=711proxy
PROXY_POOL_DEFAULT_COUNTRY=JP
PROXY_711_API_URL=请替换为面板生成的完整提取_URL
PROXY_711_PROTOCOL=http
PROXY_711_SESSION_MINUTES=30
```

711 适配器保留 URL 的主机、端口、`zone`、`ptype` 及其他授权参数，按目标国家覆盖 `region`，使用 `count`（最多 900）、`proto`、换行 TXT 输出和 `sessType=sticky` / `sessTime`（1–180 分钟），并关闭 `sessAuto` 提前换 IP。`socks5h` 以 `proto=socks5` 提取，在客户端保持代理端 DNS 解析。供应商返回的是网关地址，实际出口 IP 和国家仍须检测后才能入池；粘性时长须大于代理池最短剩余寿命。

`PROXY_711_API_TIMEOUT`、`PROXY_711_ACQUIRE_TIMEOUT`、`PROXY_711_VALIDATE_ATTEMPTS`、`PROXY_711_RECENT_TTL` 和 `PROXY_711_ACQUIRE_INTERVAL` 分别控制请求/检测超时、补货总预算、检测次数、释放隔离期和提取间隔。「提取并测试 1 个 IP」使用当前供应商及页面草稿参数，测试完成后释放本地测试租约，会消耗少量流量。该入口不修改白名单；711 用户名密码生成方式尚未作为自动供给来源接入，手动地址仍使用 `manual`。

#### Roxy 环境与登录态

- `ROXY_ONE_PROFILE_PER_ACCOUNT=True` 时，每个账号最多绑定一个 Roxy Profile；账号记录的 `extra_json.roxybrowser.profile_id` 是复用入口，没有绑定时才创建环境。创建请求超时或断连属于“结果未知”，客户端会先按唯一环境名查询是否已经创建成功，不能盲目重试并制造孤儿环境。
- Roxy `/browser/create` 明确返回 Profile 总额度不足时立即失败，不进入等待；仅 `/browser/open` 的可恢复窗口忙状态会在当前 worker 等待并重试。默认最多等待 `ROXY_WINDOW_WAIT_TIMEOUT=900` 秒，每 `ROXY_WINDOW_WAIT_INTERVAL=10` 秒重试。多 worker 创建 Profile 时，`ROXY_CREATE_INTERVAL=1.5` 秒限制相邻 `/browser/create` 请求的起始间隔，设为 `0` 可关闭。
- 邮箱 UI 提交前等待页面前端接管表单，避免 SSR 输入框可见但提交变成原生 GET 重载。注册页面准备最多等待 180 秒，每 10 秒上报加载进度；就绪后自动继续首次点击，不刷新正在加载的页面。提交及认证跳转最多 60 秒，整个邮箱阶段最多 240 秒，调用方传入的较小预算仍有效。异常时保留一次有界 NextAuth 兜底；只读 CSRF 预检失败且确认未派发提交时，在剩余预算内等页面就绪后执行首次 UI 点击。页面已经到达密码、OTP 或登录完成状态时立即接受该状态，不能依据旧快照重复提交邮箱。认证域不跨域探测 ChatGPT session；同源探测主动取消超时请求。验证码入口的初始化/发码仍在进行时继续有界等待，不按固定 5 秒刷新，等待仍受阶段预算限制。已交给前端的邮箱提交在结果未确认时不重复点击或启动兜底；到期按结果未知收口。
- 邮箱点击前再次检查输入、表单有效性和按钮状态；排队超过 3 秒的点击仅在原回执仍未执行时原子取消，再进入已有恢复路径。点击已执行或回执丢失时继续保留未知结果屏障；超时日志记录脱敏回执事实。仍停留邮箱表单时，session 探测间隔至少 3 秒，密码/验证码页面识别不受节流影响。
- 本地 Roxy 注册找框超时后，若确认原登录页刚出现可编辑邮箱框且尚未派发邮箱动作，会使用既有下一次尝试继续填写，沿用原阶段和总预算；已经排队、派发或结果未知的动作继续保留原提交屏障。此恢复只由本地 Roxy 注册启用。
- 密码表单等待前端接管后才填写，填写后重新确认输入值和同一表单内已启用的主提交按钮，避免误点返回或验证码入口。输入框重建时沿用同一密码重新填写，准备过程有界；进入单次异步提交阶段后保存可恢复检查点，远端结果仍需后续页面确认。提交结果未知时保留原密码，不自动补点。
- Roxy 原账号注册续跑遇到本次密码请求明确返回 `password_reset_required` 时，进入已有的忘记密码流程。新密码在输入前保存至私有密文检查点；提交中断后重跑先验证同一候选，不重新生成密码。只有本次新密码登录获得配对成功响应后，才原子同步账号及原注册 Attempt 的密码，再继续验证码或资料页；进入资料页不代表注册成功，最终仍须核验完整会话和 Token。账号页“修改密码”使用同一恢复机制，协议注册及普通新注册不启用这一自动分支。
- 默认在任务结束时关闭浏览器但保留 Profile；账号级重试/补配置/查活/AT 刷新再次打开账号绑定的 Profile。复用前会先检查当前 workspace 的活动 Profile 列表：如果绑定记录已被 Roxy 手动删除、移入回收站或不再可用，就创建替代环境并回写账号绑定；活动列表探测本身失败时不会误清绑定或盲目创建。动作领取了新的代理租约时，若 Profile 仍在运行，会先调用 Roxy 官方 `POST /browser/close` 并确认退出，再用 `POST /browser/mdf` 仅更新 `proxyInfo`，最后重新 `POST /browser/open`；关闭未确认或更新失败时停止，不继续使用旧出口。该流程保留 Profile 的 Cookie、指纹和账号身份字段，不发送清理或随机指纹参数。接口字段参考 [Roxy Local API 文档](https://roxybrowser.cn/docs/api-documentation/api-endpoint.html)，代理配置语义参考 [Roxy 代理资源说明](https://roxybrowser.cn/docs/features/proxies.html)。
- 显式注册续跑复用原 Profile 时，先完整读取现有会话并核对邮箱身份；匹配后跳过本轮无需执行的认证步骤，沿用原密码继续保存和后处理。会话读取结果未知或身份不符时停止，不重复发起注册；资料提交后的完整会话读取与 Token 步骤共用已核验结果，避免短探测反复取消慢响应。
- Token 阶段的 session 兜底请求使用当前剩余时间覆盖完整响应体读取，并临时调整、随后恢复浏览器脚本超时，避免被导航留下的短超时提前截断。取得 Token 并核对邮箱身份后，先保存账号、密码和完整会话、绑定任务及 Profile，再响应停止请求、捕获套餐或执行其他后处理。
- `ROXY_DELETE_PROFILE_AFTER_RUN=True` 是高风险兼容开关，会删除本轮新建的 Profile，即使任务已经将其绑定到账号；默认关闭。开启后可释放 Roxy 的 Profile/窗口额度，但下一次使用该账号时需要重新创建环境。启动恢复对没有 `disposable` 标记的历史登记项永不自动删除。需要排查时仍可在发起注册页勾选「调试模式」：失败任务会在配置的超时时间内暂停并保留自己的 Roxy 窗口，用户可在任务日志中点击「释放现场」继续清理。`ROXY_KEEP_BROWSER_OPEN=True` 只保留为低层紧急诊断开关，不适合日常批量调试，因为它不受任务级超时和并发上限管理。
- 注册后紧接着执行 Codex OAuth 时，复用同一个 driver、Profile、代理和 ChatGPT 登录态，授权 URL 不强制 `prompt=login`；若出现账号选择器，只允许选择与当前任务邮箱完全匹配的账号。
- 从账号页独立补跑 Codex 时优先打开账号绑定的 Profile；只有账号没有绑定或 Roxy 明确报告 Profile 已不存在时才创建环境。这与“注册后立即 OAuth 复用登录态”仍是两个不同场景，但两者共享账号级 Profile 绑定。
- Roxy 免费版界面显示的 5 个 Profile/窗口额度不等于整条注册链路必然能稳定并发 5。实际并发还受住宅代理提取频率、邮箱库存、OTP、接码平台和 OpenAI 风控限制；首次部署先跑通单任务，再逐步提高并发。

#### Roxy 浏览器省流量

- `BROWSER_DATA_SAVER_MODE` 是省流量总开关。注册使用 `BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES` 和 `BROWSER_DATA_SAVER_BLOCKED_URL_PATTERNS`；认证及资料提交期间自动忽略 script/stylesheet 类型和 ChatGPT/auth CDN 脚本、样式的旧拦截规则。Roxy 核验完整会话并保存账号后，停止首页应用壳加载，保留轻量的 ChatGPT 同源 session 页面，跳过完整首页初始化；协议 2FA 与套餐查询继续执行，需要浏览器 2FA 或协议失败回退时才恢复核心资源并进入安全设置。已自然捕获的套餐结果在页面切换前保留，缺少结果时仍可在同源页面补查。关闭省流量时继续保留并观察正常首页，最多等待 30 秒，超时保留已保存的账号。刷新 AT、旧 AT 浏览器查活、独立 Codex OAuth 和账号操作使用认证安全规则；注册窗口继续执行 Codex OAuth 时按独立标签页切换认证规则。
- `BROWSER_DATA_SAVER_AUTH_FLOWS` 是可选流程列表，可填写 `token_refresh`、`live_check`、`codex_oauth`、`account_action`；默认全选，填 `[]` 可只保留注册省流量。它和总开关都可以在 WebUI「配置 → 浏览器设置 → 浏览器画像」调整。流程开关同时控制 Roxy 启动参数和 Selenium CDP 拦截。
- `BROWSER_PUBLIC_ASSET_CACHE_MODE` 独立控制 Roxy 注册及账号认证流程（刷新 AT、普通查活、Codex OAuth、账号操作）：默认 `off`；`observe` 仅统计候选，不下载或回放；`enabled` 在浏览器原生缓存之外跨 Profile 复用公共 JS/CSS。可在同一配置分组调整；`BROWSER_PUBLIC_ASSET_CACHE_MAX_MB` 默认 256 MiB。缓存位于忽略提交的 `logs/run/public-asset-cache/`，最多 1000 项、单项 10 MiB、有效期不超过响应声明及 24 小时，旧资源自动淘汰。
- 本地 Roxy AT 刷新使用独立的公共缓存策略：带版本的公开 JS/CSS 即使请求携带 Cookie，也可在真实请求/响应元数据完整、HTTP 200、响应明确允许公共缓存且没有 Set-Cookie 或敏感 Vary 时收录和复用；Authorization、Proxy-Authorization、认证接口和 Session 继续排除。该策略额外接受纯哈希 CSS 文件名和 ChatGPT `assets/async/` 下的版本脚本，并在有界内存中预热已验证的公共资源，减少并发读盘导致的回源；缓存条目与其他流程隔离；注册和其他认证入口继续使用原严格策略。省流量开启时，AT 刷新同时关闭 Chromium 后台联网和组件更新。流量摘要保存固定的缓存命中、写入、拒绝原因、元数据超时及正文读取错误计数；资源完成早于回放确认时，在采集收口按同一请求核验后修正本地回放字节。
- 公共缓存只接受审核过的 ChatGPT/auth CDN 目录下带版本的 JS/CSS，要求 HTTP 200、明确公共缓存、正确 MIME、无 Set-Cookie 和敏感响应变体。注册及其他认证流程仅收录已证实不携带 Cookie/Authorization 的浏览器响应；AT 刷新按上述独立策略处理 Cookie；已完成资源最多等待 250 毫秒收齐 CDP 元数据，优先复用已经下载的正文，不暂停业务请求。明确带凭据的资源不再额外匿名下载；其余注册资源需要匿名验证时，只沿本次新建 Profile 的已知代理下载，不跟重定向、不回退直连。账号认证流程只读取浏览器已经完成的公共响应，不额外发起匿名下载；缓存只连接当前业务页面，复用注册窗口时由注册外层持有并收口，保留窗口也会停止本轮缓存及流量统计。认证 API、HTML、session、OTP 和安全挑战不缓存。原 URL、内容完整性与安全响应头保留，过期、损坏、磁盘或连接异常均回到浏览器正常网络。注册首次填充可能额外下载，不能以冷缓存单次任务承诺省流量比例。
- 省流量拦截或缓存失败会继续原浏览器业务。「代理与流量」页分别标明浏览器和协议采集来源：浏览器统计已采集的 HTTP/WebSocket 字节及缓存匿名填充下载，排除公共缓存本地回放；协议统计已接入 `BrowserSession` 的业务请求，字节使用后端报告的传输正文大小，不含请求头、TLS 或代理隧道，解码后的正文大小另存。协议请求数按每次 `get/post` 调用累计，自动重定向另计；其他客户端、外部脚本和未接入的请求不在此范围。
- 今日请求记录按采集记录的开始时间计数，不是 HTTP 请求数；今日新建线路按任务租约获取时间计数，后台库存锚点不计任务线路，日期边界为北京时间零点。旧协议未采集标记保留在 PostgreSQL 排障但不进入可用记录合计。常规协议采集只存聚合统计和任务归属，不存 URL、正文或凭据；计量异常不改变业务结果。浏览器未确认的本地回放不扣减可观测字节，后台填充未收口时记录下界并标记未知。所有可观测字节都不等于代理商账单。

#### 浏览器代理计量与诊断

Roxy 新建或安全重开绑定 Profile 时，已领取的代理线路可经过本机 HTTP CONNECT 中继。中继只包装原线路，不领取新代理、不替换原出口；端口随窗口生命周期释放，保留窗口时继续保留中继。有原租约恢复资料的窗口可在服务重启后恢复原端口与原线路，续跑仍按实际使用的旧线路归因；端口冲突会明确报告失败。窗口是否仍在运行通过 `/browser/connection_info` 的目标进程与连接资料核验，不能仅凭列表中的 `openStatus` 撤销中继或新建环境；查询失败或结构不明时保留恢复资料。经过中继的 `proxy_transport` 统计覆盖 TLS、启动及后台连接，并按目标 `host:port` 给出上传、下载、占比、连接及失败/恢复次数；它与原 `roxy_cdp` 页面字节分开展示，不能相加，也不等同于供应商计费。复用未经过中继的现有连接时不补造历史数据。

- 开启 `BROWSER_DATA_SAVER_MODE` 后，`BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS` 默认在连接上游前拒绝 `dl.google.com`、`gvt1.com` 及其子域名；配置填 `[]` 可关闭域名拦截。规则只对经过中继的本地浏览器生效，保存后用于新建中继，不改变已有连接；计数只表示拦截次数，不估算节省字节。
- SOCKS5 CONNECT 返回临时错误码 `1/3/4/6` 时，握手阶段最多尝试 3 次，间隔 0.25/0.5 秒。认证失败、规则拒绝及端口拒绝直接返回；建立隧道后不重放 HTTP 或 TLS 数据。日志单独记录重试、恢复和最终失败。
- `BROWSER_TRAFFIC_DETAIL_LOG` 默认关闭；开启后在任务日志输出脱敏的资源 URL、请求类型、状态与实际可观察字节，`BROWSER_TRAFFIC_DETAIL_MAX_ENTRIES` 限制明细条数。
- `BROWSER_JS_COVERAGE_LOG` 默认关闭；开启后通过 Chromium Profiler 记录脚本执行范围摘要，`BROWSER_JS_COVERAGE_MAX_ENTRIES` 限制条数。诊断不保存源码、请求正文、Cookie 或验证码；“未观察到执行”不能单独证明某个脚本可以屏蔽。浏览器不支持 Profiler 时记录不支持，不影响业务。

#### Codex、接码与 sub2api

- Codex 的事实记录在 PostgreSQL 的 `codex_credentials`，导出次数、sub2 同步记录和 OAuth 状态保存在同一凭证行；CPA/sub2 callback 回执单独存入 `codex_callback_receipts`，不作为可用凭证。运行时不再自动生成 `codex_accounts/` 或 `codex_导出状态.json`，下载和上传 sub2api 直接从数据库生成 OAuth JSON，并支持按账号更新已有凭证。
- 注册成功不因 Codex 失败而回滚；账号正常保存，Codex 标记失败并允许单独补跑。补跑停止信号必须贯穿邮箱 OTP、取号、短信等待和浏览器流程，不能被普通换号异常吞掉。
- GrizzlySMS 支持在 `SMS_COUNTRY` 中配置备用国家，并透传 `SMS_MAX_PRICE`（它只是购买上限，不是固定成交价）。开启 `SMS_AUTO_SELECT_COUNTRY` 后，每个批次首次接码会结合正式价格/库存接口与价格页短信成功率统计，在价格上限内选出统计量足够且成功率最高的国家；同一国家连续失败两次会自动切到排名中的下一候选。统计接口异常时自动回退 `SMS_COUNTRY`。实际成交价、国家和价格上限会写入本地运行日志与取消队列，便于复盘。
- sub2api、CPA 和短信平台是第三方控制面请求，默认直连；它们的鉴权字段加密保存在运行配置数据库，不得写入源码、README、日志或明文导出。

#### WebUI 与配置变更

- `/api/capabilities` 是前端功能开关的依据，但后端接口仍必须调用同一套可用性检查，不能只靠隐藏/禁用按钮保证安全。
- 配置保存并热加载后，要同时刷新功能可用性和注册邮箱来源。后台任务启动前读取最新配置，已经运行的任务保持其提交时的邮箱来源和已领取资源，不在途中静默换源。
- 新增、删除或重命名配置时，必须同步检查 `config/schema.py`、`config/*.py`、`config/__init__.py`、`webui/config_editor.py`、`.env.example`、README、CLI/WebUI/自动任务/批量任务入口及测试。字段的领域分组由 schema 维护，配置菜单由前端按用途映射；每个字段只保留一个编辑入口。配置持久化和兼容读取规则见[代码规范](docs/architecture/code-conventions.md#4-配置规范)。涉及代理、邮箱、Codex 或数据结构的改动，还要检查账号页、任务恢复、导入导出和部署配置。
- 注册、续跑、查活、AT/Codex 刷新、封号扫描、邮箱来源、提链工作台、账号页及账号任务中心的入口、实现、存储、配置键与定向测试见[功能链路与测试影响地图](docs/architecture/functional-map.md)；修改公共组件时先按地图反查受影响链路。
- 提交前按[发布与验证](docs/development/release-verification.md)选择与改动直接相关的测试。验证真实业务任务时，按“单任务 → 小并发”顺序验收。`.env`、`logs/run/`、`logs/`、账号、邮箱池、Codex 凭证和生产数据库内容永远不得提交。

---

## 使用方式

## WebUI 推荐方式

推荐使用项目根目录单脚本后台管理：

```bash
./webui.sh start      # 启动
./webui.sh stop       # 关闭
./webui.sh restart    # 重启
./webui.sh status     # 状态
./webui.sh check      # HTTP、数据库和 worker readiness（只读）
./webui.sh logs       # 查看实时日志
```

脚本默认启动 `http://127.0.0.1:5000`，日志写入 `logs/webui.log`，PID 写入 `logs/run/webui.pid`。
`start` 会等待 `/healthz`、PostgreSQL 和必需后台 worker readiness 全部通过后才报告成功；
`check` 不启动或重启服务。固定版本发布、回退和隔离测试见
[`docs/development/release-verification.md`](docs/development/release-verification.md)。

可通过环境变量调整：

```bash
PORT=8000 OPEN_BROWSER=1 ./webui.sh start
HOST=0.0.0.0 PORT=5000 ./webui.sh restart
AUTH_CODE=你的授权码 ./webui.sh start
```

也可以直接前台启动：

启动：

```bash
python web.py --open-browser
```

默认地址：

```text
http://127.0.0.1:5000
```

可指定端口：

```bash
python web.py --port 8000 --open-browser
```

允许局域网访问：

```bash
python web.py --host 0.0.0.0 --port 5000
```

WebUI 页面说明：

| 页面 | 功能 |
|---|---|
| 总览 | 查看账号、邮箱资源、任务、Codex 和代理平台整体状态 |
| 注册 | 「发起注册 / 任务记录」子菜单；设置批次参数，组合查询任务，查看进度、日志和断点重试 |
| 账号 | 「活跃账号 / Plus 账号 / Team 账号 / 归档账号 / 贩卖区」子菜单，支持批量操作和组合筛选 |
| Codex 授权 | 「活跃账号 / 归档账号」子菜单；列表上方集中下载、上传 sub2api、归档/恢复和删除，表头按邮箱、Plan、导出状态、Account ID、更新及过期日期筛选；清筛保留当前归档范围 |
| 邮箱池 | 「资源总览 / 邮箱列表 / 历史子邮箱」子菜单；本地库存统一导入、统计、领取和使用；历史子地址页只读筛选、复制和分页；子邮箱在 Butler 手动生成后导入 |
| 代理与流量 | 「代理池库存 / 租约与流量」子菜单；库存与记录分别展示，记录页保留当前租约、线路历史、请求流量及其筛选、分页、详情和列宽调整 |
| 配置 | 左侧切换 7 个用途菜单，菜单内按小节集中修改；系统与维护统一管理并发、通用配置、网站授权、定时任务和任务历史保留 |

### 线程数说明

- 注册批次并发在每次点击「开始注册」时读取，必须为正整数，按提交值保存。
- 实际执行同时受 `GLOBAL_TASK_WORKERS` 与当前驱动的 `REGISTRATION_ROXY_WORKERS` 或 `REGISTRATION_PROTO2_WORKERS` 约束；满额任务保留排队。
- 已创建批次及其原身份重跑沿用该批次的并发快照；新设置不会自动修改历史任务的批次额度。
- 已经排队或运行的任务会继续跑完，不会因新批次并发改变而被强制取消。
- 账号操作共用一个线程池，批量补跑不会按请求参数另起线程池；注册流程仍使用独立的注册线程数和注册套餐查询线程数。

### 本地验证基线：Roxy + 1024Proxy + iCloud HME

下面是一套适合先在 macOS 本地单账号验证的组合配置。所有运行密钥和真实接口均通过配置页加密保存到数据库，不要改进源码或提交 Git：

WebUI 中代理相关配置统一位于「配置 → 代理与网络」，集中设置来源、默认国家、库存和补货策略。任务列表的“代理”列会显示实际 provider、脱敏端点和出口地区，可据此确认任务是否真的使用了 1024Proxy。

```dotenv
# WebUI
WEBUI_AUTH_CODE=请替换

# 主流程
REGISTRATION_DRIVER=roxy
ENABLE_CODEX_AUTO=False
CODEX_OAUTH_DRIVER=same_as_registration

# 由独立代理池提供已检测的 1024Proxy 美国线路
PROXY_POOL_SOURCE=1024proxy
PROXY_1024_API_URL=请替换为你的白名单提取_API
PROXY_POOL_DEFAULT_COUNTRY=US
PROXY_1024_PROTOCOL=http
PROXY_1024_SESSION_MINUTES=30
PROXY_1024_API_TIMEOUT=12
PROXY_1024_ACQUIRE_TIMEOUT=60
PROXY_1024_VALIDATE=True
PROXY_1024_VALIDATE_ATTEMPTS=2
PROXY_1024_RECENT_TTL=1800
PROXY_1024_ACQUIRE_INTERVAL=0.6
PROXY_POOL_MIN_READY=2
PROXY_POOL_MAX_SIZE=20
PROXY_POOL_WAIT_TIMEOUT=0
PROXY_POOL_MIN_TTL=300
PROXY_POOL_PENDING_MIN_REMAINING=600
PROXY_POOL_MAX_IDLE=300
PROXY_POOL_WORKERS=2

# 新任务使用本地库存；Butler 连接用于固定收码
USE_EMAIL_SERVICE=True
EMAIL_SOURCE=icloud_hide,email_butler,outlook,generic_api,cloudflare_domain
OTP_POLL_INTERVAL=3
OTP_MAX_WAIT=240
EMAIL_BUTLER_API_BASE=https://email-butler.leeseven.com/v2
EMAIL_BUTLER_API_KEY=请从生产客户端配置安全同步，禁止提交
EMAIL_BUTLER_REQUEST_TIMEOUT=20

# 历史 iCloud 隐藏邮箱：先导入历史身份并迁移固定 profile，再启用桥接
ICLOUD_HME_BUTLER_BRIDGE_ENABLED=True
ICLOUD_HME_API_BASE=http://127.0.0.1:8081
ICLOUD_HME_ACCOUNT_ID=请留空以自动发现全部 active 账号
ICLOUD_HME_API_TOKEN=
ICLOUD_HME_REQUEST_TIMEOUT=45
ICLOUD_HME_SYNC_TTL=300
ICLOUD_HME_INBOX_MODE=forward_butler
ICLOUD_HME_FORWARD_IMAP_SERVER=imap.gmail.com
ICLOUD_HME_FORWARD_IMAP_PORT=993
ICLOUD_HME_FORWARD_IMAP_EMAIL=请替换为实际转发_Gmail
ICLOUD_HME_FORWARD_IMAP_PASSWORD=保留原版本供回滚，无需新增
ICLOUD_HME_AUTO_CREATE=False
ICLOUD_HME_CREATE_LABEL_PREFIX=turb
```

本机 `5000` 端口可能被 macOS Control Center 占用，开发测试优先使用 `8000`：

```bash
PORT=8000 ./webui.sh status
PORT=8000 ./webui.sh start

# 如果后台进程被终端会话回收，改用前台运行：
env -u NO_PROXY -u no_proxy .venv/bin/python web.py --host 127.0.0.1 --port 8000
```

运行前检查：

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
curl -sS http://127.0.0.1:8081/api/accounts
```

WebUI 提交真实任务时先设为“数量 1、线程 1”。确认批次进度完整走过“拉邮箱 → 打开浏览器 → 打开注册页 → 提交邮箱 → 邮箱验证码 → 填资料 → 获取 Token”后，再考虑连续任务。Codex OAuth 按授权地址来源使用 CPA、sub2 或本地 PKCE，手机接码仅在开启且实际遇到手机验证时使用；主注册验收期间建议保持 `ENABLE_CODEX_AUTO=False`。

`.env.example` 仅提供启动配置模板；可编辑运行字段由 `config/schema.py` 和配置页统一维护。新增配置时同步检查 `config/*.py`、`webui/config_editor.py` 和本 README；只有启动字段需要进入 `.env.example`。配置页的运行密钥加密写库，页面按密码框处理。

### 当前部署边界

- 本机工作区 `/Users/lihongwei/code/personal/gpt/turb-gpt-free-register` 与 Oracle 使用同一 Git 仓库和 `main`，各自保存独立 PostgreSQL 数据和配置，不同步账号、任务、邮箱库存或凭证。本机 WebUI 优先使用 `PORT=8000`，继续提供 Roxy 与协议能力。
- Oracle 工作目录为 `/srv/apps/turb-gpt-free-register`，由 systemd 托管协议实例，监听 `127.0.0.1:8000`，通过 `https://turb.leeseven.com` 访问；以实际健康检查和提交核验确认当前服务状态。
- 两边可以共用 Email Butler 服务，但各自使用不同的 `TURB_MAIL_CONSUMER_ID`，单独导入邮箱。新建 Oracle 空库使用独立主密钥；已有实例迁移或恢复时必须保留其原主密钥和消费者身份。
- 部署步骤、浏览器能力限制和验收范围见[Oracle 独立实例](docs/deployment/oracle-independent.md)。服务器服务与反代模板位于 `deploy/`。
- 更新或重启前必须保留 `.env`、PostgreSQL 数据、`accounts/`、`codex_accounts/`、日志、`logs/run/` 和 `.venv/`。提交代码、推送仓库、重启服务和验证实际运行版本是四个独立步骤，不能相互代替。

日常重新部署使用[统一部署入口](docs/deployment/operations.md#统一部署入口)，先预览再执行，优先复用热加载能力与现役依赖环境。

### 后续投产清单

- 使用 systemd、launchd 或其他进程管理器托管 WebUI；iCloud sidecar 属于独立邮箱服务，按其部署方式维护。反向代理只暴露 WebUI，不要把 sidecar 的 `8081` 直接暴露公网。
- WebUI 绑定 `127.0.0.1`，由 Nginx/Caddy 提供 HTTPS；设置固定 `WEBUI_AUTH_CODE` 和 `WEBUI_SESSION_SECRET`。
- 部署新代码前备份 `.env`、PostgreSQL 数据库、`accounts/`、`codex_accounts/` 和日志；账号、任务与邮箱池以 PostgreSQL 备份为准，不能用根目录快照替代。
- 代理和邮箱都必须按任务生命周期领取：任务开始领取，成功永久占用邮箱并释放本地代理租约；确认账号未创建的失败任务才退回邮箱，避免同一邮箱注册两次。
- 先按本次发布范围和风险完成验证，再依据明确的部署授权重启服务；涉及共享存储、运行时或迁移时补充对应扩展验证。不要提交 `.env`、许可证、Apple Cookie、App 专用密码、邮箱、代理完整地址或 Token。

### 一键巡检与已废账号清理

账号页的「一键巡检」和「清理已废」都使用确认框显示的列表范围。Plus 页处理未归档的 Plus 账号，Team 页处理已确认加入的未归档成员，活跃页处理未归档、非 Plus、未加入 Team 且不在贩卖区的本机账号，归档页处理所有已归档账号。勾选、搜索、当前页和其他列筛选不影响这两个操作。

「一键巡检」按该范围创建固定账号清单。每轮可设 1–16 并发，同时遵守 `GLOBAL_TASK_WORKERS` 与 `ACCOUNT_INSPECTION_WORKERS`；同一时间只运行一轮巡检。有效 AT 仅本地解析 JWT `exp`，不验证签名、不发网络请求；过期、缺失或格式异常才刷新 AT，先保存新 Token，再借用同一次登录会话查套餐。套餐失败单独计数，不覆盖已经成功保存的新 AT。

「巡检历史」展示范围、进度、AT 失效、查活及套餐结果；「失败详情」保留本轮原始 Run 的错误和已废跳过记录，后续重跑或账号删除不改写原记录，历史保留期沿用任务中心配置。巡检使用现有 PostgreSQL 父子任务、账号租约、取消和启动恢复，不另起无界线程池；可在历史中停止当前轮次，异常结束后仍可重新发起。

「清理已废」只删除范围内明确标记为已废的账号，完成后显示删除数量。普通超时、查活失败和未知状态均不属于已废。邮箱池、原始任务及巡检历史不随账号清理删除。

### 账号任务实例与 AT 生命周期

任务中心默认每天自动执行一次历史保留清理。它只处理已明确结束且超过保留期的统一任务中心记录；排队/运行中的任务、`request_unknown`、有效租约、未完成父子依赖以及仍在执行的注册/账号源任务都会保留。清理前会先在 `logs/task-center-archives/` 生成并回读校验脱敏 gzip 归档，归档失败时数据库事务回滚。配置可在 WebUI「配置 → 系统与维护 → 任务历史保留」修改：

```dotenv
TASK_CENTER_RETENTION_DAYS=7
TASK_CENTER_ARCHIVE_RETENTION_DAYS=30
```

`TASK_CENTER_RETENTION_DAYS=0` 会关闭自动清理；`TASK_CENTER_ARCHIVE_RETENTION_DAYS=0` 会永久保留已生成的本地归档。清理只删除统一任务中心历史及其级联投影，不删除 `registered_accounts`、`registration_*`、`account_action_*` 等业务/兼容事实表。原生任务的独占 `run.jsonl` 会逐文件删除，兼容任务复用的源日志保留。

WebUI「账号 → 任务实例」统一保存以下账号操作：

- `codex_retry`：Codex OAuth 补跑。
- `live_check`：优先验证现有 AT 的账号查活。
- `token_refresh`：AT 缺失、失效、临近过期或手动要求时的刷新。
- `plan_check`：查询账号套餐、Go / Plus 免费试用或折扣优惠及额度。成功结果通过 `account_promotions` 保存各套餐活动，`promotion_query_snapshot` 保存白名单活动证据和响应结构摘要；账号保存最新成功结果，每次独立查询的任务 Run 保留对应历史，后续复查不会覆盖旧任务。首次响应与注册自动复查分别写入 `promotion.query.recorded` 任务事件，Run 摘要中的 `promotion_query_history` 标注各次查询。证据不含完整账号响应、邮箱、Token、Cookie 或代理凭据；出现 Go 套餐 offer 不等于具有 Go 免费资格。
- `deactivation_mail`：扫描支持邮箱来源中的高置信度封号邮件。

每个任务实例保存任务 ID、账号快照、触发方式、状态、验证方式、脱敏线路、开始/完成时间、耗时、结果摘要和阶段事件。账号密码、AT、验证码、邮箱正文、callback 和完整代理凭据不会写入任务库。WebUI 重启时，仍处于排队或运行状态的历史实例会标记为中断，可从实例列表重新执行。

失败分类优先使用实际阶段、固定原因码和脱敏诊断，例如密码认证前置 TLS 失败、验证码未收到、MFA 请求超时或本地写回失败；不再统一包装成 `request_unknown` / `REMOTE-001`。历史任务也按已有证据展示具体原因，没有记录细项时明确标注对应步骤缺少回执。远端提交与回执核验状态独立保留，避免丢失原请求记录或自动重复提交。

任务详情将业务完成情况与过程记录完整性分开：同一 Run 和线路已有明确完成证据时，可显示「已完成 · 过程记录有缺口」并列出漏记的子步骤；没有证据的历史阶段保持未知，不补造时间或成功事件。

任务中心、注册列表和批量详情共用当前 Run 的规范诊断。诊断分别记录失败步骤、实际请求动作、一级原因类别和具体原因码；最近完成的步骤与最近观测的位置单独保留。例如线路已分配、但旧 2FA 激活仍未确认时，显示「历史激活未确认」及「本次未提交新配置」，线路成功不会成为失败证据。每个动作分别记录是否提交、是否收到响应、业务是否确认、本地是否保存，任何一项未知都不能由其它项推导。HTTP 401 不等于密码错误，HTTP 403 不等于账号停用；证据不足时保留原始结构化码并明确诊断缺口。

列表、默认详情与结果关键词搜索按最新 Run 读取已保存结果：`ready` 表示已保存规范诊断，`legacy` 表示尚未保存。普通查询不重新诊断、不重算来源和主证据指纹，也不自动补写历史数据。结果更正和补项收口在正式写入口维护诊断及版本。最新 Run 尚未完成时显示当前进度；历史 Run 仍按自己的执行编号读取，不借用新一轮的结果。父批次保留原业务状态，并独立展示实际成功、失败、跳过、未完成数量；子原因、已恢复原因与收尾问题分别关联原执行。历史分类的早期核查见[原核查记录](docs/reports/2026-11-12-task-error-classification.md)，当前实际入口与验证范围见[任务诊断覆盖矩阵](docs/architecture/task-diagnostics-coverage.md)。

运行日志默认连续文本阅读，保留异常堆栈换行，可切换完整原始记录；步骤和关键词搜索覆盖本次 Run 已保存全文。支持向前／向后分页以及按当前条件下载文本或 JSONL，界面说明文件大小、读取窗口、日志不可用和截断原因。长正文完整脱敏后有序分段保存；写入前已经丢失的历史内容无法还原。任务清理会把原生日志正文随任务归档，核验归档和源文件版本后才删除在线文件。

历史规范化先生成只读预览，再通过已有批量命令按 Run、来源指纹和修订号比较后写入。更正和撤销均追加审计修订，原错误正文、事件、任务状态、结算回执和重跑资格保持原义。来源变化或已有较新修订时跳过冲突，不覆盖其它操作。该维护操作不会触发业务重跑；本地与 Oracle 的覆盖率和清单分别核验。接口和存储边界见[统一任务诊断存储](docs/architecture/storage-architecture.md#统一任务诊断)。

浏览器注册已有的邮箱提交未确认、密码提交未确认、创建密码页跳转超时、资料会话读取失败和认证错误页会分别显示；不会仅凭异常类名中的 `Timeout` 判定网络故障。资料会话读取失败时记录异常类型，摘要不复制可能含凭据的原始异常正文；原提交仍保留待核验状态。这些分类也适用于历史任务的读取，不会改写历史结果或自动重跑。

已保存密码的 Roxy 登录遇到可信密码页明确要求修改密码，或密码表单显示明确错误时，当前执行立即失败并保留具体分类，不再因等待跳转刷新页面或重复提交。已知改密提示支持多语言；其他未识别的可见错误保留失败现场并提示原因未识别，不把页面任意内容写入日志。AT 刷新任务展示为失败，实际请求回执仍按已观测事实保存；注册续跑继续保留原身份及未确认提交事实。

Roxy 登录根据实际页面内容和可见表单交接密码、邮箱验证码及 TOTP 阶段，旧 `/log-in/password` 地址不代表密码表单仍然可用。明确的 `Operation timed out` 和“页面缺少继续所需信息，请重新登录”错误页分别记录「认证页面操作超时」与「登录上下文缺失，需要重新发起登录」；遇到这两类页面时，AT 刷新最多从 ChatGPT 登录入口重建一次同一账号的认证，两轮共用原截止时间并保留旧提交回执。页面状态、等待目标、剩余预算及恢复动作写入任务日志；注册续跑仍遵守原身份与原恢复资格。

任务中心列表、事件时间线和运行日志的时间由 WebUI 按当前浏览器时区显示，页面会标注当前时区；原始 `run.jsonl` 中的 `ts` 保持 UTC ISO 8601 值，便于跨环境排障。缺失或非法时间会保留诊断提示，不静默伪装成本地时间。
旧注册/账号任务的开始时间、注册阶段时间和派生事件按保留的源时间快照进行兼容读取；已有时区偏移的时间不会重复偏移，也不回写历史记录。事件分页仍使用 ID 游标，页面按校正后的时间排列。

任务中心、注册页和批次卡片共用统一步骤模板，按实际执行顺序展示阶段、子步骤与阶段事件。点击步骤可同时筛选事件和运行日志；任务详情按紧凑网格展示步骤和耗时，超出可见高度时在步骤区滚动。点击步骤筛选事件和日志；步骤卡片上的“详情”打开独立步骤对话框，展示起止时间、阶段事件、尝试及子步骤，可用键盘操作并以 Esc 关闭。详情支持切换历史 Run、从头读取和继续加载事件及日志，轮询保留阅读位置。已跳过的主步骤与流程卡片中的子步骤不显示，详情保留已记录的跳过原因；注册任务保存的配置明确关闭的可选分支从排队时就隐藏；实际执行证据优先保留。结果节点在收到收尾事件或任务结束前保持“未开始”，整体任务状态单独展示。原始阶段事件、重试实例和日志保留。失败摘要展示原始阶段、错误分类及关联事件。任务结束时，漏收口的历史阶段显示中性的“记录不完整”，明确失败后未进入的步骤显示“未执行”；没有足够证据的执行结果仍保留“未确认”，不会自动变绿。新增任务与驱动的报告契约见[统一任务步骤与日志](docs/architecture/task-observation.md)。

注册的“登录与身份验证”保留页面、邮箱提交、认证跳转、密码与验证码子阶段；页面加载完成不代表身份验证完成。各子阶段独立记录耗时，事件时间使用实际发生时刻；详情中的“阶段事件”条数不表示重试次数。阶段和日志的扩展规则见[任务观测契约](docs/architecture/task-observation.md)。

普通查活驱动在「配置 → 注册与账号 → 查活」通过 `ACCOUNT_LIVE_CHECK_DRIVER` 独立配置，同页维护 `ACCOUNT_LIVE_CHECK_BROWSER_ENABLED` 灰度开关，缺失时保持当前协议型旧 AT 探测：

```dotenv
ACCOUNT_LIVE_CHECK_DRIVER=protocol_current
```

当前默认仍只启用 `protocol_current`。Roxy 浏览器旧 AT probe 已完成独立 adapter、契约测试和真实样本验证，但仍由 `ACCOUNT_LIVE_CHECK_BROWSER_ENABLED=False` 灰度开关保护；需要本地明确开启后才能把 `ACCOUNT_LIVE_CHECK_DRIVER` 切为 `browser_roxy`。当前没有独立的 v2 协议普通 AT probe，因此它不会出现在普通查活选项中。普通查活无论使用哪种已开放驱动，都不会登录、发送 OTP 或刷新 AT。该配置不影响 `ACCOUNT_PLAN_CHECK_DRIVER`（账号补全套餐步骤），也不影响刷新 AT 的协议版本选择。

账号列表的“查活”请求会把当前配置驱动显式传给后端，后端在领代理/创建 Roxy Profile 前校验；任务结果同时保留 configured/effective driver。也可以在测试账号上通过批量接口的 `driver` 字段做单次 override，该 override 不会写回全局配置。

账号状态列显示“查活通过”及上次检查时间，表示该次检查成功；Token 列按 AT 自身的到期时间和在线验证结果显示当前状态。查活通过后，AT 仍可能随时间到期，普通查活不会刷新 AT；“创建 / 更新”中的更新时间也不是 AT 刷新时间。账号状态筛选中的“未废号”表示未标记停用，包含待查活、查活通过和 Token 异常等账号。

在「配置 → 注册与账号 → 刷新 AT」选择 `ACCOUNT_AT_REFRESH_DRIVER`：默认 `protocol` 使用协议刷新，`browser_roxy` 直接使用 Roxy 指纹浏览器重新登录，不先尝试协议。单号、批量和后台刷新使用同一驱动配置，任务入队后固定本次驱动。任务中心重跑 AT 刷新时，新 Run 重新读取并固定当前刷新配置，包括驱动、国家策略、协议版本和 Roxy 调试开关；历史 Run 继续保留原配置和执行证据。

`ACCOUNT_AT_REFRESH_COUNTRY` 默认留空，跟随账号保存的注册国家；缺少历史国家时使用代理池默认国家。也可指定 `JP` 等 ISO 两位国家代码，刷新 AT 在登录前从统一代理池领取该国线路，预检换线仍使用同一目标国家。该策略覆盖协议、Roxy 和补全账号中的刷新 AT 子任务；普通查活、注册及其他账号操作继续使用各自国家策略。调用方显式传入同一认证链的代理时保留该线路。配置变化只影响后续入队或手动重跑的刷新任务，不触发登录中途换 IP。

AT 刷新遇到确认的连接、代理、TLS、DNS、请求超时或上游暂时错误时，先尽可能沿原线路在失败步骤恢复一次；仍失败则隔离旧线路，在同一任务中领取同国家新线路并重新登录。`ACCOUNT_AT_REFRESH_NETWORK_RETRIES` 默认 `2`，最多换线两次；`ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS` 默认 `900`，首次登录、恢复及等线共用这一预算。逐轮记录原失败原因和回执，最后取得匹配账号的 AT 并确认写回后才报告成功。单次授权码不能盲目重复提交，回调优先核验现有 Session；浏览器已派发表单优先观察原回执。收件超时、邮件来源验签失败、凭据拒绝及 403/429 限制不归入代理恢复。调用方显式传入同链线路时只恢复原线路，不擅自换线。该策略仅作用于 AT 刷新，注册、补密码、2FA 和普通查活保持各自的重试规则。

开启 `LIVE_CHECK_ROXY_FALLBACK_ENABLED` 后，协议 v2/v3 刷新明确等待验证码邮件超时，或 Butler 收件请求发生明确的连接、超时及传输故障，也会尝试一次 Roxy 浏览器登录。前次协议认证的未知回执继续保留，取得新 AT 并确认写回后才确认成功。该兜底与 OpenAI 网络换线策略独立，不把收件服务故障计为代理故障；邮件来源验签失败、收件地址不匹配及凭据拒绝继续保留原错误。Roxy 等码超时同样展示“未收到新的验证码邮件”，Butler 返回的租约、凭据、连接和回执错误分别保留具体原因。

批量刷新 AT 可一次提交全部选中账号，不设 500 个账号的单次上限；重复 ID 只入队一次，任务按 `GLOBAL_TASK_WORKERS` 与 `ACCOUNT_TOKEN_REFRESH_WORKERS` 调度。

刷新 AT 遇到远端明确要求修改密码时，账号密码列显示“需要修改密码”，可通过该列表头的筛选单独查找，也可用于批量任务的账号范围。历史账号中已保存的明确改密错误会同步识别；普通密码错误或网络失败不会归入此状态。已识别的改密要求保留到密码验证通过或明确的密码设置、改密回执确认后清除。

`OPENAI_PROTOCOL_VERSION` 仅为协议刷新选择 v1/v2/v3，默认 v1；直接 Roxy 刷新不读取它。注册协议、协议 2FA、套餐查询、普通查活和 Codex 协议授权继续使用各自的唯一实现：

Sentinel 候选版本检查与 Cloudflare 匿名预检实验见 [协议网络维护说明](docs/workflows/protocol-network-maintenance.md)。版本检查独立运行、不替换现用 SDK；通用协议认证的挑战恢复开关默认关闭，只匹配原有匿名登录页请求。开源protocol-2 的自动接入及专用开关已撤回。

```dotenv
ACCOUNT_AT_REFRESH_DRIVER=protocol
ACCOUNT_AT_REFRESH_COUNTRY=
ACCOUNT_AT_REFRESH_NETWORK_RETRIES=2
ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS=900
ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED=False
OPENAI_PROTOCOL_VERSION=v1
ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK=False
ACCOUNT_PASSWORD_RESET_ENABLED=False
ACCOUNT_AUTH_PROFILE_MODE=current
ACCOUNT_AUTH_RAW_CONTEXT_ENABLED=False
ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS=30
LIVE_CHECK_ROXY_FALLBACK_ENABLED=True
```

协议刷新设置为 `OPENAI_PROTOCOL_VERSION=v1` 时使用现有邮箱 OTP 登录，并按 `LIVE_CHECK_ROXY_FALLBACK_ENABLED` 决定是否使用 Roxy 兜底；设置为 `v2` 时优先尝试保存的 OpenAI 账号密码，并按远端响应进入直接回调、TOTP MFA 或邮箱验证码。邮箱验证页没有显式链接时，只要保存了密码也会在当前会话探测可信的标准密码路由；服务端仍返回邮箱验证页时继续邮箱认证。邮箱已失效的账号优先使用支持密码和 TOTP 的登录路径。账号没有保存密码时不会伪造密码提交，密码页/返回结果无法识别时记录明确失败。密码明确错误默认不发送邮箱验证码；仅邮箱有效且打开 `ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK` 时，最多另起一次会话走邮箱 OTP，结果仍保留“密码被拒绝”。普通查活不会触达这条认证链。

`v3` 是独立可选的 AT 刷新实现：优先用该账号上次 v3 成功后保存的登录 Cookie 读取 Session；会话明确失效或没有缓存时，再处理密码、邮箱验证码、TOTP MFA 和工作区选择。邮箱验证挑战出现时，如果保存了密码则先探测可信的标准密码路由；服务端仍返回邮箱验证页时继续 OTP，探测网络错误不会伪装成邮箱验证码失败。首次使用通常需要完整认证，后续有效会话可以减少重复验证。它支持嵌套 MFA factor、认证 Cookie 中的挑战信息和连续挑战，并在保存 AT 前核对返回的账号身份与 AT 到期时间；资料尚未完成时明确失败，不代填资料或创建账号。缓存使用 PostgreSQL 私有加密表，绑定账号与邮箱，每次成功验证后保存 24 小时，远端会话或 Cookie 可提前失效。网络错误不会被当成会话失效，缓存保存失败不抹掉已取得的 AT；远端返回已过期 AT 时明确失败，不把旧 Token 当作刷新成功。切回 v1/v2/Roxy 后不读取 v3 缓存。此功能不使用 Codex refresh_token，也不改变注册或 Codex 授权流程。

AT v2 刷新在认证后逐跳完成 OAuth 回调，取得回调响应后直接核验 Session 和目标邮箱身份，不下载最后首页的完整正文。回调网络异常时先检查原 Session；已经取得有效 AT 则完成，尚无会话且属于临时网络故障时，沿用原 Cookie、设备与代理恢复一次失败导航。回调恢复与 Session 临时失败重读共用一次恢复机会，已经完成的密码、邮箱验证码和 TOTP 不重复提交。明确 OAuth 错误、HTTP 拒绝、Session 格式、身份与到期问题分别分类，403/429 保留冷却；回调失败也保留已完成的 OTP/MFA 事实。此策略仅由 AT v2 刷新入口启用，其他共享登录调用保持原调用约定。

账号列表的“更多 → 重跑原注册任务”（可用时显示“继续注册”等实际动作）与批量“重跑注册”，调用注册页同一套重跑服务。后端按账号关联的原注册 Attempt 和最新执行判断动作；进行中的任务可直接查看，已完成或缺少原记录时显示原因。现有“补全账号”仍负责当前密码、2FA、套餐、Codex、AT 缺项。尚未产生账号记录的失败任务继续从注册页或任务中心处理。

本地 Roxy 刷新 AT 与其他本地 Roxy 登录入口共用[保存密码的页面入口规则](#账号密码说明)，识别页面实际提供的登录密码或创建密码入口并复用保存值。邮箱验证页没有显式密码链接时，只要保存了密码也会在当前会话探测可信的标准密码页；服务端不提供时继续邮箱验证。密码被接受后仍按服务端要求完成邮箱验证码或 TOTP；密码结果与是否取得 AT 分别记录。邮箱已标记失效且仍被要求邮箱验证码时保留明确失败原因。
Roxy 刷新 AT 在邮箱码通过后，按可信的 OpenAI MFA 地址及可用验证码输入框识别 Authenticator 页面，再交给保存的 TOTP 登录能力；日文页面不会继续按邮箱验证码等待或重发。此识别适配仅在 AT 刷新入口启用。
验证码确认会区分提交前已有的页面错误与本次新错误；只有明确的验证码无效结果才重发。提交未确认或认证会话失效时保存具体原因，本轮不再追加收码等待；任务仍可手动重跑。

开启 `ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED`（Roxy 刷新调试）后，实际使用 Roxy 刷新 AT 时会显示浏览器窗口并全程抓包；失败后保留窗口，可在任务日志的“诊断资源”中查看失败截图、下载完整页面现场与 HAR。网络故障先保存现场，再关闭本次窗口以便换线重登；恢复总时限耗尽时也会清理本次窗口。该开关默认关闭，位于「配置 → 注册与账号 → 刷新 AT」，独立于注册任务的调试开关；它不自动打开 Chrome DevTools，也不暂停任务线程。实际启用时任务日志会明确记录。该开关只作用于实际 Roxy 刷新，不改变协议请求或普通查活。
账号补全遇到“本地没有 OpenAI 密码、远端显示登录密码页”时，只有明确打开 `ACCOUNT_PASSWORD_RESET_ENABLED=True` 才会执行：点击多语言“忘记密码”链接 → 在重置页点击继续 → 等待该次请求之后的新邮箱验证码 → 提交验证码 → 填写并提交新密码。新密码提交后立即写入账号的 `extra_json.account_password` 检查点；若远端结果无法确认，任务会失败但保留检查点，后续重试使用该密码，不会再次盲发重置邮件。该流程只属于账号补全，不影响注册恢复、普通查活或刷新 AT。
账号页“补密码”及组合补全的密码步骤可通过「配置 → 注册与账号 → 补密码 → 密码补全驱动」选择 `ACCOUNT_PASSWORD_DRIVER=roxy|protocol`，默认仍为 `roxy`。同一菜单也维护 `ACCOUNT_PASSWORD_RESET_ENABLED`（允许邮箱重置账号密码）。`protocol` 优先复用私有协议 Cookie 缓存，不因本地已有密码或候选值而跳过会话校验。在线确认会话、AT 和账号身份后直接进入添加密码流程，按远端返回的邮箱验证码、已有 MFA 和新密码页面依次处理。缺少缓存或会话明确失效时才正常登录：有本地原密码走原密码登录并完成远端要求的已有 MFA；没有原密码走邮箱验证码，有 MFA 时继续验证，登录成功后进入添加密码流程。本次登录明确验证原密码有效时直接确认原密码，不再添加新密码。

显式“修改密码”同样按 `ACCOUNT_PASSWORD_DRIVER` 选择驱动。协议路径使用邮箱验证码重置，并复用绑定当前账号的私有设备画像；`ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET` 默认开启，仅在 AT 缺失或过期时先按当前刷新驱动取得登录态。该开关在提交任务时冻结，入口仍位于「补密码」。密码候选绑定当前任务执行与账号租约并加密保存；结果未知时重跑继续使用原候选，只有明确的新密码登录验证才确认，旧 Cookie 可用不能作为密码有效的证据。设备画像与登录 Cookie 分开保存，前者不随 Cookie 缓存过期；该存储不改变注册驱动的执行步骤。

补密码认证后会保存可复用的 Cookie，Protocol v3 已保存的会话也可使用；没有完整 Cookie 缓存时，继续尝试从 `chatgpt_session` 中的 `sessionToken` / `session_token` 恢复登录 Cookie，并在线核验。只有 AT 或不含会话凭据的普通 JSON 不等于可恢复的登录态。会话有效不代表本地密码已经验证；远端明确已有密码时保留专门分类，不把本地候选标为有效。添加密码入口仍可能要求新的邮箱验证码或已有 MFA；页面两次输入密码用于一致性确认，协议接口只提交一个密码字段，以明确远端成功回执确认保存。单独补密码无需浏览器，可用于 `TURB_BROWSER_ENABLED=false` 的部署。显式“补密码”即使本地已有密码或确认标记也会执行，组合补全将候选和缺少确认状态的历史密码视为待补。补密码流程不会进入资料创建或注册，也不替代显式“修改密码”的重置流程。

纯协议补密码进入邮箱验证页后，先读取并核对当前认证上下文。需要初发时，按页面契约携带 `authorize_continue` Sentinel 调用 `POST /api/accounts/passwordless/send-otp`；其他可重发状态使用 `POST /api/accounts/email-otp/resend`。初发前再次核对同一会话，待发送标记已清除时不重复初发。初发的收码时间锚点早于授权跳转，避免漏掉跳转期间已经投递的邮件；明确重发时重新记录锚点，避免读取重发前的旧验证码。发码接口接受请求和实际收到邮件分别记录，不再把返回验证码页面当成邮件已发送的证据。此适配仅用于补密码，不改变注册或其他登录流程。

纯协议补密码在最终请求发出前，将唯一候选密码写入私有加密检查点，收到明确成功回执后才原子写成正式账号密码。提交结果未知或任务中断时保留候选，手动重跑沿用同一密码，不重新生成；远端明确拒绝与结果未知分别记录。认证取得的新 AT 独立保存，后续密码或 2FA 步骤失败不会回滚已经确认的结果。补密码使用协议 v2 或 Roxy 认证时，错误候选被远端明确拒绝后可在该补密码调用内改走邮箱 OTP；其他账号操作继续遵循各自密码失败策略。

Roxy 补密码的首次邮箱登录和重置后重新登录分别使用有界的邮箱确认流程，调用结束后恢复临时预算与提交回调；同一次邮箱阶段内仍共享截止时间。已保存密码登录复用共享密码表单的就绪检查、一次提交回执和密码跳转确认预算；明确拒绝时按账号补全配置决定是否重置，结果未确认时保留密码与回执。任务进度按实际驱动记录分配网络、登录验证和设置密码，Roxy 路径另含启动浏览器；外层“执行账号配置”保留在执行记录中，缺少历史记录的步骤按计划位置展示“记录不完整”。
`ACCOUNT_AUTH_PROFILE_MODE=current` 保持现有每个新会话随机设备画像；实际使用 v2/v3 协议刷新且明确改为 `account_stable` 时，按账号懒创建私有稳定 Protocol identity。v3 复用有效登录会话时沿用该会话保存的画像。它不修改注册时的 `device_id`，不影响普通查活、v1 协议刷新或浏览器兜底；画像的原始 profile key 不进入账号 JSON、导出和普通 API。
`ACCOUNT_AUTH_RAW_CONTEXT_ENABLED` 默认关闭；开启后才会为 v2/v3 协议的实际认证 session 按白名单保存受限 run context，包含原始 device/session 标识和当次代理上下文，不会作为后续任务的代理或会话来源。默认保留 30 天，`ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS=0` 关闭自动清理；这些原始值不进入普通账号 API、任务事件和导出。v3 的加密登录会话缓存独立于此诊断开关，不保存或复用旧代理。
`LIVE_CHECK_ROXY_FALLBACK_ENABLED` 控制协议刷新 AT 失败后的 Roxy 登录兜底，不影响普通查活。v2 密码认证的 Sentinel 前置步骤失败且已确认密码请求未提交时，可以切换浏览器；密码或验证码已经提交但没有完整回执时，保留具体失败原因和核验记录，不自动重新提交。普通查活是否使用浏览器由 `ACCOUNT_LIVE_CHECK_BROWSER_ENABLED` 与 `ACCOUNT_LIVE_CHECK_DRIVER` 独立控制。迁移保留的历史配置 `ACCOUNT_TOKEN_REFRESH_DRIVER` 和 `ACCOUNT_AUTH_V2_ENABLED` 仍可被兼容读取，但不再是新配置项，也不在 WebUI 展示。

“补全账号”只因同账号仍有活跃注册任务而等待，按账号 ID 或邮箱匹配；历史失败、待确认或已结束的注册记录不会强制转成注册续跑。补全按当前缺项与配置执行；开启补全刷新 AT 后，没有现有 Token 的账号也可通过账号认证获取 AT，再继续其余补全步骤。刷新驱动仍遵循 `ACCOUNT_AT_REFRESH_DRIVER`，注册任务本身的续跑规则保持独立。

已有账号单独执行“补 2FA”时，`ACCOUNT_2FA_DRIVER` 独立于注册 `TWOFA_DRIVER`：

```dotenv
ACCOUNT_2FA_DRIVER=auto
ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED=True
ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED=True
```

协议 2FA 的重认证总尝试次数由 `TWOFA_REAUTH_MAX_ATTEMPTS`（默认 3，范围 1–8）控制，退避基数由 `TWOFA_REAUTH_RETRY_DELAY`（默认 3 秒，范围 0–60）控制，均可在「配置 → 注册与账号 → 补 2FA」配置。邮箱 OTP 只对无业务拒绝、无交互挑战的 403/429 复用原会话与验证码重试，不重新发码，并尊重 120 秒以内的数字 `Retry-After`。明确拒绝、挑战及网络结果未知会保留失败原因，当前调用不自动重放验证请求；后续仍可使用已有任务重跑入口。

`auto` 是推荐配置：单独补 2FA 时先复用已有 AT；没有 AT 或旧 AT 被 MFA 要求近期认证时，通过协议邮箱 OTP 重认证并写回新 AT；协议仍无法完成且 `ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED=True` 时，才进入 Roxy 安全设置页。组合“补全账号”同时缺密码时，先按 `ACCOUNT_PASSWORD_DRIVER` 补密码：`roxy` 从当前浏览器会话取得新 AT，`protocol` 保存协议认证取得的新 AT；随后 2FA 仍按自身驱动和兜底开关执行。密码步骤选为纯协议不会强制打开浏览器。`protocol` 强制使用协议执行 2FA，但仍按上述认证上下文和兜底开关处理；`browser` 直接走现有浏览器安全设置页。历史配置中的 `protocol_direct` 仍兼容，但会自动归一为 `auto`，不再作为单独选项显示，也不会传给只接受 `protocol`/`browser` 的注册校验器。「配置 → 注册与账号 → 注册主链路」管理注册 2FA；「配置 → 注册与账号 → 补 2FA」管理账号补全 2FA、协议重认证和浏览器兜底开关。

若上次激活回执失败但已经保存待确认 TOTP 密钥，后续登录会将其作为验证码候选；这不会直接把本地 2FA 标记为成功。允许浏览器兜底时，补 2FA 会先核验原浏览器会话的远端 TOTP 状态，确认已启用后才保存为正式密钥，避免重新 enroll 覆盖恢复检查点。新版 MFA 优先在核对登录邮箱后只读查询 MFA 信息；仅有 SMS、Passkey 或恢复因子不算 TOTP 已启用，无法确认时再沿原安全设置页处理。

补 2FA 的协议重认证必须确认进入 HTTPS 认证域的邮箱验证码页，再显式请求发码；发码成功后才按本次发送时间收取新邮件。落到密码页、错误页或其他页面时保留脱敏页面类型，按现有配置进入浏览器兜底；发码被拒绝或结果未确认时不空等邮箱，也不在本次调用中自动重放发码请求，后续任务仍可重跑。调用方已提供验证码时不重新发码。普通 AT 续期不保证满足 MFA 的近期认证要求，仍以开通接口的实际结果为准。

已注册账号的 `email_source` 是后续 OTP 取码的权威来源；即使进程重启或 Outlook 池记录被清理，也会优先按账号来源取码，Outlook 账号凭据可从已注册账号快照恢复，不会因为当前 `EMAIL_SOURCE` 顺序变化而误走其他邮箱平台。

账号列表支持独立的“邮箱失效”标记、原因和时间，可在单号或批量操作中标记、解除，并按邮箱状态筛选。“未标记失效”只表示没有失效记录，不代表已验证可收件。标记同时记录关联母资源与地址账本的邮箱事实，不改变 OpenAI 账号状态、Token、归档或手动任务重跑资格；按原 Apple 副号整组标记时包括当前关联的母地址与派生地址。普通 Token 写回保留标记，确认换绑后按目标邮箱事实重新计算。解除单号标记不会自动清除所属副号整组的母资源失效依据。

在「账号 → 批量导入账号」逐行粘贴 `邮箱----密码----2FA密钥[----邮箱取码链接]`。前三项必填，取码链接可以省略或留空，此时账号仍会入库，邮箱标记为失效。已有邮箱（含已归档账号）和同批重复邮箱均按大小写无关的规则跳过。导入结果显示原始行号，方便定位重复或格式错误的记录。新增账号会取得本地编号，记录导入时间和「手动导入」来源。单号详情支持按需复制导入资料。

导入密码和 2FA 密钥同时写入正常账号认证字段，可供 Codex OAuth 等账号功能使用；密码在实际认证前保持候选状态。加密原始资料保留导入时内容，不随后续改密或 2FA 轮换更新。历史账号可调用 `POST /api/accounts/<账号ID>/import-credentials/restore` 补齐缺失凭据，请求体留空或为 `{}`；该接口核对原始邮箱身份，仅填缺项，保留已有密码、密钥和 2FA 轮换检查点，不返回凭据。

「配置 → 注册与账号 → 邮箱换绑」统一维护 `ACCOUNT_EMAIL_CHANGE_ENABLED` 开关和 `ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS` 年龄门槛。协议邮箱换绑默认要求账号已创建至少 24 小时，提交阶段会先检查 `created_at`，不满足时不会租用新邮箱或发送远端换绑请求；年龄门槛设为 `0` 才会关闭前置保护。远端拒绝、请求未收到响应和本地写回缺少回执分别展示具体失败原因，不会自动切换浏览器或盲目重试。

换绑需要 Recent Login 重认证时，已保存登录密码的账号会先检查邮箱验证码页上的密码入口，并按服务端实际允许的页面使用密码及已有 TOTP；认证成功后保留同一协议会话继续换绑。没有保存密码时继续原邮箱验证；密码入口返回 404、仍落邮箱验证码页或密码后仍要求邮箱验证时，也继续验证原邮箱。新邮箱验证码在换绑请求受理后单独读取。

领取的目标邮箱若已属于本地账号（包括已归档或已废号的账号），换绑会在申请代理和发送远端请求前停止，并将任务与当前账号的换绑状态收口为失败；已用邮箱不会被释放为可用邮箱。应先核对邮箱来源的已使用记录，再重试。

换绑远端成功且本地写回确认后，目标邮箱收口为已使用并保存本地证据。Butler v2 的 OpenAI 服务标签来自原有效租约；任务结束保留读取权，不发送退役的注册结果报告。失败告警不会撤销已确认的换绑结果。

账号列表显示 AT 签发时间、过期时间和剩余时间。定时刷新只处理进入提前刷新窗口的账号；默认提前 24 小时检查。自动刷新开关、扫描间隔、提前刷新窗口、启动后首次巡检延迟和单轮上限统一在「配置 → 系统与维护 → 定时任务 → ChatGPT AT 自动刷新」维护，配置如下：

```dotenv
AT_AUTO_REFRESH_ENABLED=True
AT_REFRESH_BEFORE_HOURS=24
AT_REFRESH_SCAN_INTERVAL_SECONDS=3600
AT_REFRESH_INITIAL_DELAY_SECONDS=120
AT_REFRESH_MAX_PER_CYCLE=20
```

### Codex OAuth Token 生命周期

「Codex 授权」列表会把凭证导出状态和 OAuth 状态分开显示。OAuth 状态依据凭证的
`expired`（必要时回退 access token 的 `exp`）计算为有效、即将过期、已过期或未知；
同时显示是否存在 `refresh_token`。手动“刷新 OAuth Token”和后台定时刷新都只执行
refresh-token grant，不重新登录，也不会请求邮箱 OTP 或接码短信。只有 refresh token
本身失效、被撤销或缺失时，才需要“重跑 Codex 授权”。这类刷新失败会额外标记为“需重授权”；
本地 access token 的过期时间尚未到，并不代表服务端仍接受已被撤销的 refresh token。

```dotenv
CODEX_TOKEN_AUTO_REFRESH_ENABLED=True
CODEX_TOKEN_REFRESH_BEFORE_HOURS=24
CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS=86400
CODEX_TOKEN_REFRESH_INITIAL_DELAY_SECONDS=120
CODEX_TOKEN_REFRESH_MAX_PER_CYCLE=20
CODEX_TOKEN_AUTO_SYNC_SUB2API=True
```

为避免 refresh token 轮换后 sub2api 仍持有旧凭证，曾由当前页面成功上传过 sub2api
的凭证会在本地刷新成功后自动同步；仅本地保存、从未由当前页面上传的凭证不会被自动上传。

### 查封号邮件

WebUI「账号」页提供单账号“复查”和批量“查封号邮件”。该功能只读取邮箱服务返回的高置信度 OpenAI 封号通知信号，不登录 OpenAI、不读取或刷新 AT/accessToken，也不保存邮件正文。

当前支持以下账号邮箱来源：

- `email_butler`：v2 公开 API 不提供封号邮件扫描，显示不支持，不伪造阴性结果。
- `cloudflare`：优先调用只读 `CLOUDFLARE_SIGNAL_PATH`；当前进程仍保有邮箱 JWT 时可回退扫描收件箱。
- `icloud_hide`：固定 Butler 路由同样不支持；原独立 Gmail/IMAP 路由通过协调队列合并扫描，再按完整地址拆分结果。

`outlook`、`cloudflare_domain` 等其他来源会显示“不支持”，不会误报。已确认收到封号通知后，证据会持久保留；后续缩短回溯窗口或一次未命中不会把它自动清除。

```dotenv
# Email Butler（本地开发可使用受 API Key 保护的 HTTPS 入口；服务器本机可用 127.0.0.1）
EMAIL_BUTLER_API_BASE=https://email-butler.leeseven.com/v2
EMAIL_BUTLER_API_KEY=请替换
EMAIL_BUTLER_REQUEST_TIMEOUT=20

# Cloudflare 只读封号信号接口（按需）
CLOUDFLARE_SIGNAL_API_KEY=请替换为独立只读Key
CLOUDFLARE_SIGNAL_PATH=/signals/scan

# 后台周期扫描
EMAIL_BUTLER_RISK_SCAN_ENABLED=True
# 封号扫描执行受 GLOBAL_TASK_WORKERS 与 ACCOUNT_DEACTIVATION_MAIL_WORKERS 约束；icloud_hide 合并扫描按一个 Run 计数
EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS=21600
EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS=90
EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS=120

```

手动接口：

- `POST /api/accounts/<id>/check-deactivation-mail`
- `POST /api/accounts/check-deactivation-mail-bulk`，JSON 为 `{"account_ids":[1,2]}`

---

## CLI 使用方式

注册 1 个：

```bash
python main.py
```

批量注册 10 个，3 线程：

```bash
python main.py -n 10 --workers 3 --continue-on-fail
```

详细日志：

```bash
python main.py -n 1 --verbose
```

参数：

| 参数 | 说明 | 默认 |
|---|---|---|
| `-n, --count` | 注册数量 | 1 |
| `--workers` | 正整数，当前批次请求上限；另受全局与注册类型准入约束 | 1 |
| `--delay` | 每次注册结束后的间隔秒数 | 0 |
| `--continue-on-fail` | 单个失败后继续 | False |
| `--verbose` | DEBUG 日志 | False |

---

## Codex 补跑

WebUI 账号页可单个或批量补跑 Codex；注册任务在账号已创建但 Codex 失败时，也会按断点语义只补跑 Codex，不重复注册账号。

每次补跑都会创建 `codex_retry` 任务实例。账号菜单只负责发起补跑；运行阶段、脱敏线路、耗时、失败原因和最终结果统一在「账号 → 任务实例」查看。单个、批量和注册任务触发的补跑都使用同一套任务记录，失败或中断的实例可以在任务列表中手动重跑。

Protocol Codex 授权沿服务端返回的后续地址跳转，不再按域名白名单阻断；相对地址按当前响应地址解析。回调仍须包含有效的 `code` 和匹配本轮的 `state`。工作区响应与后续跳转日志记录状态、目标域名、端口、路径类别和查询字段名，不记录查询值。

账号单个、批量和重跑 Codex 授权时，在执行开始后读取已确认的 Team 成员关系：已加入 Team 的账号选择对应团队工作区，未加入的账号选择个人工作区，不依据 Free/Team 套餐标签或工作区列表顺序。Roxy 与协议使用相同目标；任务预检和结果保存目标工作区信息。目标缺失、不唯一、凭证归属不符或无法核验时分别分类，保留已有凭证并允许后续重跑。注册流程内嵌的 Codex 调用未指定目标时继续沿用原有行为。

CLI 单独补跑：

```bash
python tools/maintenance/test_codex_oauth.py --email <已注册邮箱> --verbose
```

补跑按服务端要求消耗：

- 1 次邮箱 OTP
- 手机接码开启且遇到手机验证时使用接码号码

兼容文件日志仍保留用于本地故障排查：

```text
logs/codex-retry-邮箱.log
```

标准 WebUI 不再从账号菜单打开该文件；日常查看以任务实例中的脱敏阶段事件为准。

---

## 账号密码说明

OpenAI 新版注册通常先展示邮箱验证码页；新账号页面同时提供：

```text
/create-account/password
```

两种注册驱动都优先使用当前认证页面实际提供的密码入口：登录密码页提交原保存密码，创建密码页使用原候选密码；没有原值时生成并保存候选。邮箱验证仍按服务端要求完成。历史 `REGISTRATION_AUTH_MODE` 配置可以读取，但不会让当前提供的密码入口被跳过。页面没有密码入口时继续邮箱认证，最终单独判断密码是否确认。

`REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS` 控制密码提交后等待验证码页、资料页或登录态的独立预算，默认 `60` 秒。该预算从点击密码页“继续”后重新计时，不占用前面的密码页识别/填写时间；密码提交请求一发出就会先保存可恢复检查点，超时且没有明确远端结果时，不会丢失已生成的密码或把邮箱重新放回注册池。邮箱表单提交后的认证跳转也会重新获得独立预算；纯代理隧道、空登录壳、页面未水合或注册前阶段预算耗尽且未产生账号状态时，会先自动刷新/强制新导航，仍为空壳才软删除本轮临时 Roxy Profile、释放代理租约并换代理线路重试。普通页面识别失败仍保留现场，已保存账号检查点的失败不会触发这项回收。

邮箱、密码、邮箱验证码和资料提交后没有推进时，会在原确认预算内预留最多 `20` 秒执行一次受控刷新；资料阶段遇到认证错误页、会话读取异常或未返回登录态时立即尝试刷新，仍未确认登录态时再回到浏览器历史里的上一认证地址。资料会话的首次读取也会给恢复预留时间，身份不匹配则直接停止。刷新和回退使用原地址的 GET 导航，沿用原邮箱、原密码和同一 Attempt，只观察原提交结果，不再次点击未知结果的表单；恢复后须有真实可见的下一步表单或经过身份校验的完整登录会话才接续，空壳 URL 不能作为确认。恢复没有推进时仍保留原提交和恢复资料，不增加一轮注册。以密码确认预算 `120` 秒为例，等待约 `100` 秒仍未推进时开始刷新，恢复不延长原预算。

邮箱提交或 NextAuth 导航已到达 `/email-verification`、但页面空白且没有验证码表单时，不必等到进入收码阶段才恢复：空白持续 `3` 秒后，在原提交剩余预算内对当前验证码地址执行一次 GET，并继续等待真实表单；刷新后仍为空白时不追加刷新或表单提交。

邮箱验证码收码前最多等待 `45` 秒挂载表单，空壳持续至少 `3` 秒或出现可识别的路由错误时最多刷新一次；页面等待与刷新仍受原 OTP 总预算裁剪。收码前的刷新和提交后的恢复分别计数，提交后按原回执最多恢复一次，不重新填码或重发。重发后的失败说明会区分本轮没有追加重发与此前已经尝试重发，并在有观测时保留 HTTP 状态。

认证会话结束页即使仍停在 `/email-verification`，也按登录已结束处理，支持中文、英文和日文提示。若既有网络观测发现认证站点最近一次 `/api/accounts/client_auth_session_dump` 返回 `404`，即使验证码表单仍可见，也停止收码或继续等待，记录 `auth_session_unavailable` 并保留原 Attempt 和未知提交；通过服务端的继续验证入口沿用原身份建立新的登录会话。该检查不额外请求认证接口，较新的成功或尚未完成请求不会沿用旧 `404` 的结论。

开源protocol-2 的新注册和原任务续跑恢复按实际认证入口继续：真实创建密码页提交密码，登录密码页校验原候选；只有邮箱验证码入口时先完成验证，资料页继续提交资料，不强行返回创建密码页。密码创建请求明确被拒时允许沿原邮箱验证回退；仅 OTP 取得身份一致的 Token 时保存核心账号，密码保持候选，按配置继续账号补全。本地 Roxy 仍在原预算内等待、恢复并进入可用密码表单，未能进入时明确报告密码步骤未完成。历史密码值、旧 `confirmed` 提交回执不能单独证明密码可用。同一认证会话已提交密码时继续它的 OTP、资料和回调；新会话沿原邮箱、原候选继续。刷新 AT、账号补全和 Codex 授权继续按各自认证驱动处理。

任务日志会记录「认证提交诊断」：提交回执、页面路由、加载状态、控件是否禁用、固定错误标记，以及认证接口的方法、HTTP 状态、耗时和网络错误。提交确认等待期间每 `15` 秒记录一次，刷新/回退前后分别记录，失败关闭浏览器前补记最终现场。页面、控件、资源和接口记录按同一 `capture_id` 分段写入，避免单条日志上限截断 JSON；资料会话还记录状态码、固定标记和是否有 Token。Roxy 复用既有 CDP 连接，响应头到达但响应体未结束时也会记录状态；普通失败诊断关闭时仍有这段脱敏日志。认证响应只额外保留经过值校验的 `server`、`cf-ray`、`cf-mitigated`、`content-type`、`retry-after`，不保存完整响应头或 Cookie。403 遇到 `cf-mitigated: challenge` 时标记为「检测到 Cloudflare 挑战」；只有 Cloudflare 服务标志时标记为「请求经过 Cloudflare，拒绝原因未确认」，其余情况保留来源与原因未确认，不据此判断代理 IP 被封。补充响应头允许乱序到达；重定向链只使用能可靠对应到各跳的响应头。诊断采集本身不发送额外认证请求，不保存表单值、正文、请求头或 URL 查询值；未知路径只保留指纹。资源时序里的状态 `0` 记为未知，不能当作请求失败。

Roxy 的密码与当前邮箱验证码表单会先核验控件、输入值和按钮遮挡情况，再预留一次提交并通过 CDP 派发真实鼠标事件。鼠标事件派发未确认时不会再切换 JS 点击；原密码、邮箱和 Attempt 仍保留给后续续跑。没有 CDP 的兼容驱动沿用原有表单提交方式。

数据库里有密码、密码创建请求返回成功、邮箱验证码通过或到达资料页，都不足以单独确认密码生效。注册只有取得与原邮箱精确匹配的 Token，并且当前认证链实际创建或验证过该密码，才将 `account_password_state` 记为 `confirmed`。此前保存为 `candidate`；历史只有密码值而没有确认状态的记录也按候选处理。仅凭 OTP 或既有会话取得 Token 时保留核心账号成功事实；配置要求密码而尚未确认时，记为部分成功并继续补齐。原注册任务的账号配置补跑按缺项创建原生账号 Run，协议任务无需浏览器，执行时取得真实账号租约。密码、2FA、套餐结果分别保留，任何本次必需步骤未完成都不能被其它成功步骤覆盖；历史无密码入口不再永久阻止显式重跑。

“继续邮箱验证”续跑取得 Token 后，若本轮要求密码且账号密码仍未确认，公共收尾层会自动衔接一次独立补密码任务，沿用已配置的密码补全驱动。已有补密码任务排队或运行时复用；同一次续跑不会自动重复补跑。等待期间保留账号和 Token，任务中心关联展示补密码子任务；密码确认后汇总为成功，其他后处理失败仍保留部分成功及具体原因。补密码失败可手动重跑，原续跑的认证记录与历史执行代次继续保留。普通新注册及已确认密码的账号不触发此自动步骤。

密码请求被接受后，认证页面仍可能要求邮箱验证码、MFA、资料或回调；后续失败保留原候选密码和请求证据，原任务可继续重跑。取得 Token 前的密码校验只记录本轮观察事实，不提前将账号密码标为有效。

密码始终按账号独立随机生成：14 位，包含大写、小写、数字和符号。配置页不提供固定密码输入，避免一批账号共用同一个密码。

注册、查活、刷新 AT、补密码和补 2FA 的完整支持矩阵见 [`docs/workflows/account-auth-support-matrix.md`](docs/workflows/account-auth-support-matrix.md)。

保存位置：

- 账号 `extra_json.account_password`：账号唯一密码。注册时或账号配置补跑时设置后都写入这里，后续补跑只会读取，不会改密码。
- 旧数据中的 `extra_json.registration_password` / `extra_json.login_password` 仅作为兼容读取来源，新写入不会再生成这两个字段。

账号页的“账号密码”筛选只依据本地是否保存密码；详情明确显示“本地已保存”或“本地未保存”。最近远端密码结果独立展示：`verified` 为“登录验证通过”、`accepted` 为“创建密码被接受”、`rejected` 为“密码被拒绝”、`unknown` 为“未确认”、`skipped` 为“未提交”。这只是最近一次有记录的认证结果，不保证当前密码或登录态仍有效，也不代表已取得 AT；历史数据没有记录时显示“未记录”，不会依据本地密码或 Token 追认成功。已保存的密码可以单独复制；批量选择后可用“复制密码”导出 `邮箱----密码`，本地未保存密码的账号会自动跳过。

勾选账号后，在顶部「更多操作 → 复制与导出 → 下载 Session」批量下载已保存的 ChatGPT Session。ZIP 内每个账号对应一个 `账号ID-邮箱.json`，内容原样保留 `/api/auth/session` 的已存 JSON；`manifest.json` 列出成功账号以及 Session 缺失、无效、读取失败或账号不存在等跳过原因。跨页选择会一并导出，单次最多 5000 个账号，重复 ID 只导出一次。整批都跳过时仍下载结果清单；缺失或无效的账号应先刷新 AT，读取失败则重试。导出本身不会重新登录或从 AT 拼造 Session。单个账号仍可从行内「更多 → 复制 ChatGPT session」复制。

注意：账号表里的 `password` 字段仍用于 Outlook 邮箱素材密码，不会被 OpenAI 账号密码覆盖。

---

## 重要配置文件

| 文件 | 说明 |
|---|---|
| `config/schema.py` | 可编辑字段的唯一契约：默认值、类型、领域分组、范围、选项与生效策略 |
| `config/roxybrowser.py` | 注册驱动、Roxy API、Roxy 环境生命周期 |
| `config/codex.py` | Codex OAuth、授权驱动、CPA 管理接口、接码平台 |
| `config/email.py` | 邮箱来源、OTP 轮询、Email Butler、QQ IMAP、iCloud HME、Cloudflare 临时邮箱及封号信号 |
| `config/proxy.py` | 代理池 |
| `config/register.py` | 默认邮箱、认证模式、显示名 |
| 外部共享 PostgreSQL | 本机由 `/Users/lihongwei/code/personal/shared-services/postgres` 统一管理 |
| `config/twofa.py` | 注册 2FA 开关与开通方式（`auto` / `protocol` / `browser`） |
| `config/humanize.py` | 随机停顿/人工节奏 |
| `config/flow_trigger.py` | 注册成功后触发 Flow |
| `config/browser.py` | 协议模式浏览器指纹 |
| `config/openai_protocol.py` | OpenAI OAuth/Sentinel 参数 |
| `config/sales.py` | 贩卖区销售执行端身份；商户和来源凭据通过 `.env` 变量引用 |

WebUI 配置页保存后会调用热加载；Roxy、Codex、邮箱、代理、人工节奏等常用项可立即生效。

---

## 数据与产物

核心业务数据以 PostgreSQL 为唯一事实来源；下表列出数据库记录和仍需保留的运行产物。

| 路径 | 内容 |
|---|---|
| PostgreSQL `email_pool_outlook` | Outlook 邮箱池及状态；通过 WebUI/API 或显式文件导入写入 |
| `用于注册的API邮箱.txt/json` | 通用 API 邮箱池及状态 |
| PostgreSQL `registered_accounts` | 注册成功账号、access token，以及单独保存的完整 `chatgpt_session`（恢复用，不进入普通列表/导出） |
| PostgreSQL `codex_credentials` / `codex_callback_receipts` | Codex OAuth 凭证、导出/同步状态，以及单独保存的 CPA/sub2 callback 回执 |
| PostgreSQL `account_action_batches/account_action_tasks/account_action_events` | 账号操作任务实例及脱敏阶段事件 |
| PostgreSQL `sales_sources/sales_shops/sales_products/sales_items/sales_item_events` | 来源、店铺、商品、销售映射、加密上架快照和变更事件；执行记录复用统一任务 |
| `logs/` | WebUI、注册任务、查活和 Codex 补跑日志 |
| `logs/run/` | 诊断产物、运行状态、迁移备份和浏览器公共资源缓存 |

旧版本生成的 `accounts/` 批次目录仅是历史归档，当前注册流程不会继续创建或读取它；是否清理历史目录应在核对 PostgreSQL 数据后单独执行。

历史 `codex_accounts/`、`core/codex_accounts/` 和对应的 `codex_导出状态.json` 不再自动更新，也不参与运行时读取。需要补齐历史文件时，使用 [Codex 文件迁移工具](tools/migrations/migrate_codex_files.py) 显式对账和补缺；现存数据库行不会被历史状态覆盖，启动时不自动导入。迁移步骤与表设计见[存储架构](docs/architecture/storage-architecture.md#codex-凭证与回执)。

---

## 当前主流程

### Roxy 注册流程

```text
创建/打开 Roxy Profile
  ↓
打开 chatgpt.com/auth/login
  ↓
按 DOM 技术属性定位邮箱输入框，避免误点 Google/Apple/Microsoft
  ↓
提交邮箱表单
  ↓
等待 OpenAI 认证跳转；前端尚未接手且确认异常时使用一次 NextAuth 兜底，已提交但结果未知时继续等待同一预算
  ↓
若页面已进入密码、OTP 或登录完成状态，停止刷新、重填和重复导航
  ↓
如进入 create-account/password：设置密码并提交
  ↓
等待邮箱验证码页
  ↓
读取邮箱 OTP 并提交
  ↓
如进入 about-you/profile：填写姓名 + 年龄或生日
  ↓
进入 ChatGPT，读取 /api/auth/session accessToken
  ↓
核验邮箱身份，立即将账号、密码和完整会话保存到 PostgreSQL 并绑定任务及 Profile
  ↓
使用当前注册代理查询套餐、Go / Plus 优惠和额度并保存注册地区
  ↓
确认正常首页就绪后收紧注册静态资源；未就绪继续放行
  ↓
可选 Codex OAuth（复用当前 Profile、代理和登录态）
  ↓
可选 2FA，并保存后处理结果
  ↓
关闭/删除 Roxy Profile
```

Codex Protocol 登录后若进入 `/sign-in-with-chatgpt/codex/consent`，仅在页面返回 HTTP 200、
且当前 Cookie / Auth 元数据能确认本次目标工作区时，继续提交工作区选择并校验 callback 的 `state`。
未指定目标的旧调用还要求页面未返回 JSON 后续状态，且工作区唯一一致；账号任务按明确目标匹配，不能自动改选个人空间。即使服务端直接返回 callback，也会在保存凭证前核对其工作区归属。旧调用工作区缺失或冲突时仍需浏览器驱动；任务详情会显示
`OA-CODEX-CONSENT-001` 和具体原因，同时保留远端结果核验状态。

### Codex Roxy 授权流程

```text
获取 Codex 授权地址（CPA 或 local PKCE）
  ↓
注册后立即授权：复用现有 Roxy 登录态；独立补跑：创建新环境并重新登录
  ↓
邮箱登录 + 邮箱 OTP
  ↓
手机号验证：取号 → 填号 → 发送 → 等短信 → 填 OTP
  ↓
等待 consent/workspace/callback
  ↓
提交 callback 给 CPA 或本地换 token
  ↓
保存 PostgreSQL `codex_credentials`；仅在主动下载时生成 CPA 兼容 JSON
```

---

## 常见问题

### 提链平台配置

提链工作台由 `EXTRACT_LINK_ENABLED` 总开关控制，默认平台为虾扯蛋链（内部标识 `legacy`），默认模式为 `extract_only`。全局提取、手动支付、自动支付和支付后检查/刷新 AT/查询套餐开关，与对应平台开关取交集；自动支付及支付后操作默认关闭。支付后刷新 AT 还依赖支付后检查，并且只在检查确认 AT 失效时触发。每个平台可单独设置启用状态、能力开关和并发，默认并发为 1；`lumen_flow`、`huanguang`、`anguang` 新平台默认关闭。

**暗光（XXSYUN 一条龙）**是独立提链平台，内部标识为 `anguang`，配置位于“配置 → 提链 → 暗光（XXSYUN 一条龙）”。服务入口为 [ytc.xxsyun.xyz](https://ytc.xxsyun.xyz)，[接口文档](https://ytc.xxsyun.xyz/api-docs)对应的 API 根地址为 `https://ytc.xxsyun.xyz/openapi/v1`。它与普通独立扫码的 `https://upi.xxsyun.xyz/api/v1` 是两个接口，必须单独配置 `EXTRACT_LINK_ANGUANG_API_KEY` 一条虫 Key；普通扫码 Key 不受理。系统不会迁移或复制 `EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY`、幻光后台备用扫码 Key 或其他平台凭据。密钥加密保存在运行配置数据库中，配置 API 只返回是否已配置，任务快照不包含明文。

暗光仅支持 `auto_payment` / UPI，支付来源固定为 `native`。平台必自动扫码，不能关闭，因此不提供纯提链或手动支付开关，也不会另外向独立 XXSYUN 提交扫码订单。`EXTRACT_LINK_ANGUANG_ENABLED` 与 `EXTRACT_LINK_ANGUANG_AUTO_PAYMENT_ENABLED` 均默认关闭；使用前需显式启用全局自动支付及暗光平台自动支付并保存独立 Key。选择暗光不会自动开启这些开关，也不会把默认的 `extract_only` 模式转换成自动付款。

暗光默认并发 `EXTRACT_LINK_ANGUANG_CONCURRENCY=1`，支持 1–50；请求超时默认 30 秒（5–300），轮询间隔默认 10 秒（10–300），每轮查询一次原单后释放执行线程，按配置间隔定时续查。`EXTRACT_LINK_ANGUANG_PROCESSING_MODE=STANDARD` 使用流光，`STRICT` 使用 sea；首版仅接入 Plus，`EXTRACT_LINK_ANGUANG_PLAN_NAME` 固定接受 `chatgptplusplan`，由本地独立套餐查询核验到账。`EXTRACT_LINK_ANGUANG_AUTO_RETRY=false` 默认关闭平台内部自动重试。这些设置在任务创建时固定，原单同步沿用原请求。价格、积分扣费及套餐可用性以平台实际和账户接口为准，不使用普通扫码余额代替一条龙账户额度。

暗光返回 `status=SUCCEEDED` 只表示出链；`scan.status=completed`（界面说明中的 `scan.completed`）表示扫码完成。Plus 到账由本地独立套餐查询核对，工作台分别显示提链、支付与 Plus 核验结果，不把出链成功当作支付成功或 Plus 已到账。

提链前行为可在“配置 → 提链 → 通用配置”调整：`EXTRACT_LINK_PREFLIGHT_ENABLED` 控制“提链前预检”，`EXTRACT_LINK_PREFLIGHT_REFRESH_AT_ENABLED` 控制“预检失败时刷新 AT”，两项默认开启，保持原有流程。保存后热加载，对下一次执行或重跑生效；已开始的执行沿用本次设置。只有启用预检并确认 AT 失效时才会按刷新开关尝试刷新；关闭刷新后，预检确认 AT 失效会结束本次提链。关闭预检后直接使用库中保存的 AT，不执行提链前检查或刷新；账号是否归档、停用、缺少 AT 等基础资格仍会校验。

虾扯蛋链（`legacy`）的连接参数继续使用既有环境变量 `EXTRACT_LINK_API_BASE`、`EXTRACT_LINK_CDK`、`EXTRACT_LINK_TYPE`、`EXTRACT_LINK_REQUEST_TIMEOUT` 和 `EXTRACT_LINK_EVENT_TIMEOUT`，不另建重复配置键。配置页和提链工作台统一显示平台名“虾扯蛋链”，已有任务、配置键及 API 中的 `legacy` 标识继续兼容。新平台各自配置 API 地址、CDK、默认提链类型、请求超时、轮询间隔和事件超时。全局 CDK 配置加密保存在运行配置数据库中；虾扯蛋链提交前另将本单使用的提链及支付查询凭据保存在私有恢复记录中，配置 API、公开任务和配置快照不返回密钥内容。

「配置 → 提链 → 虾扯蛋链」中的“提链 CDK”（`EXTRACT_LINK_CDK`）用于创建提链任务，“虾扯蛋链支付扫码 CDK”（`EXTRACT_LINK_LEGACY_PAYMENT_CDK`）用于 UPI 自动支付扫码，两者分开保存。只有显式选择 `auto_payment` 模式、开启全局 `EXTRACT_LINK_AUTO_PAYMENT_ENABLED` 与平台 `EXTRACT_LINK_LEGACY_AUTO_PAYMENT_ENABLED`，并配置支付扫码 CDK 时才使用扫码凭据；仅提链和手动支付不使用该凭据。平台自动支付开关默认关闭，支付扫码 CDK 默认空字符串，加密保存在运行配置数据库中。支付平台返回 `submitted` 仅表示已建单，继续查询原单直到确认支付成功或明确失败；不能据此认定已经支付成功。

虾扯蛋链的首轮监控预算到期后，已创建的原单会进入同一次执行的定时续查；等待期间释放线程和账号租约，并与新任务交替调度。提链仍在执行或自动支付尚未返回明确终态时持续查询；暂时的网络、超时和证书错误保留最后有效结果并退避重试，最长查询间隔为 300 秒。总计 3600 秒、连续 900 秒没有业务进展、连续 12 次查询失败或连续 3 次 HTTP 404 后，结束本地自动续查并显示对应查询超时或响应错误，保留已支付等已知事实；重启或重复旧状态不重置预算，手动同步仍可只读查询一次。续查只读取原提链及支付订单，不重新提链或付款；服务中断后只自动恢复已保存续查标记的虾扯蛋链原单；旧的响应缺失任务需主动同步，已取消的续查不自动恢复。

虾扯蛋链原单续查使用建单时保存的凭据，补充或更换全局 CDK 只影响新单。已有精确支付订单 ID 时，直接只读查询固定支付平台的对应订单并核对订单号；支付完成后平台仍在核验订阅的，也在上述预算内继续读取。平台明确返回完成、核验通过、Plus/Pro、有效核验时间且未退款，才显示“支付平台已核验 Plus 到账”；`at_invalidated` 仅表示按平台规则确认支付，不能作为 Plus 到账证据。旧任务缺少原卡时，可通过鉴权接口 `POST /api/extract-workbench/tasks/{task_id}/payment-query-credential` 仅提交 `payment_cdk`，平台核对精确原单后补存查询凭据；该操作不修改全局配置或触发付款，再同步原单即可补齐结果。

提链成功后，卡片的“支付入口”按需显示平台返回的支付页面、支付链接、原生二维码图片及可复制的二维码内容；平台没有返回的字段会明确标注，不把普通网页链接生成付款码。平台支付状态、平台 Plus 状态与本地到账核验分别展示。旧任务未保存二维码时，可用“同步状态”读取原远端任务补齐，无需重新提链；打开支付入口本身仅读取本地已保存内容，不触发支付。任务中心按独立提链、支付状态展示结果，后续支付失败或缺少支付响应不会把已成功的提链写成失败。

接口契约以[流光文档](https://int31.space/public/checkout-api)和[幻光文档](https://chongyun-link.xiaoliai.shop/static/api-docs.html)为准。流光记录平台步骤、百分比、任务/步骤尝试次数及 `failureCode/failureType`；平台 Plus 验证不能代替本地套餐核验。幻光当前仅开放 UPI，默认类型为 `upi`；出链成功依据有效支付材料判断，顶层任务 `done` 本身不足以证明成功。

虾扯蛋链、流光、幻光的配置页各有“自动支付来源”（`EXTRACT_LINK_<平台>_AUTO_PAYMENT_SOURCE`），可选“平台自带”（`native`，默认）或“XXSYUN”（`xxsyun`）。全局和该提链平台的自动支付开关仍须开启；选择 XXSYUN 时，提链平台只负责提链，不携带其自带支付参数，也不要求它的支付 CDK。当前独立 XXSYUN 仅支持 UPI，流光平台自带自动支付仍按原接口支持 MOMO。只提链和手动支付不使用独立支付配置。

「配置 → 提链 → 独立支付」统一配置 XXSYUN API 地址、API Key、请求超时、轮询间隔和并发，对应 `EXTRACT_LINK_PAYMENT_XXSYUN_API_BASE`、`EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY`、`EXTRACT_LINK_PAYMENT_XXSYUN_REQUEST_TIMEOUT`、`EXTRACT_LINK_PAYMENT_XXSYUN_POLL_INTERVAL`、`EXTRACT_LINK_PAYMENT_XXSYUN_CONCURRENCY`。默认地址为 `https://upi.xxsyun.xyz/api/v1`，请求超时 30 秒、查询间隔 10 秒、共享并发 1。三个提链来源共同占用未结束的 XXSYUN 支付订单名额，等待期间释放本地线程，原订单结束后处理后续账号。

API Key 使用运行配置密钥机制加密保存；旁边的“查询积分”可查询已保存 Key 或当前非空草稿，不保存或覆盖配置。结果分别显示可用、预占、已用积分和每单价格，未知字段显示未知，零积分显示 0；积分不等同于剩余扫码次数。接口约定以[XXSYUN 官方文档](https://upi.xxsyun.xyz/employer/api/)为准，使用 Bearer API Key，无需复制浏览器 Cookie。已有“幻光超时后转 XXSYUN”及其 Key 仍用于幻光平台后台转单，与这里的独立支付配置分别生效。

独立支付使用账号 AT 与真实 Stripe UPI instructions 链接提交；普通展示页、checkout 页、短链、二维码图片或 `upi://` 原文不能直接当作已兼容的支付链接。提链已成功但缺少兼容材料时保留提链结果，并单独显示支付材料原因。批次、任务和 Run 在创建时冻结支付来源，已有任务缺少来源字段时按平台自带处理，后续更改配置不改派原单。

XXSYUN 提交前保存支付意图、原请求体与幂等键；请求超时或回执缺失时沿原键、原请求体恢复，不另建随机付款意图。整批重跑会按保存阶段继续提链、提交支付、查询原订单或核验套餐。HTTP 200 不等于全部建单成功，逐项处理 `created`、`duplicated`、`failed`，保存远端订单 ID 后查询同一原单；服务重启也恢复尚未结束的独立支付。扫码完成和 Plus 到账分别记录，本次订单提交前的历史套餐查询不能作为本次到账证据。

本地取消不会取消远端订单或补发支付请求。已取得远端订单 ID 时继续只读查询，远端结束后释放共享名额；尚未发送的预约直接释放。若请求已发送但回执未知，保留未知状态与名额，重跑时才以原幂等意图恢复，避免取消后意外补发新单。

幻光提链失败时，卡片优先显示平台返回的具体错误、失败阶段和原因；例如“提链 CDK 次数已用完，任务未执行”，不会被通用的“任务处理失败”覆盖。旧任务也会从已经保存的失败信息中补全显示，无需同步或重跑；没有具体记录时保留原错误，不推测原因。

幻光新提链执行前会只读检查提链 CDK 额度；自动支付还检查支付扫码 CDK。任一 CDK 次数耗尽、停用或额度暂无法确认时，原任务保留排队并显示等待原因，每 60 秒重新检查，不查 AT、不领取代理、不提交提链。补充额度或更新 CDK 后按原批次并发继续；已有原单的状态同步、支付和到账核验不受影响。正额度不缓存，本机并发提交也会先占用本地预算，避免同时使用最后一次；本地预算不代替平台实际扣次。提链平台明确关闭计次时放行，XXSYUN 备用扫码额度不能代替幻光主扫码额度。可通过只读 `GET /api/extract-link/huanguang/cdk-quota` 查询两种已配置 CDK 的可用次数，接口不返回密钥。配置页的提链 CDK、支付扫码 CDK 各有独立的“查询剩余次数”按钮，只查询已保存的值；修改 CDK 或 API 地址后应先保存再查询。对应单项只读接口为 `GET /api/extract-link/huanguang/cdk-quota/extraction` 和 `GET /api/extract-link/huanguang/cdk-quota/payment`，一项失败不影响另一项查询，次数未知不会显示为零。

幻光创建任务或批次时可在 `options.retry_count` 指定单个远端任务内部的提链尝试次数，接受 1 至 10 的整数。例如 `{"retry_count":3}` 表示每个账号在该远端任务中最多尝试 3 次；省略时沿用平台默认值。该参数随任务保存，重新创建提链时继续使用，不影响扫码订单提交次数或仅查询原任务的行为。

「配置 → 提链 → 幻光」中的“幻光提链 CDK”（`EXTRACT_LINK_HUANGUANG_CDK`）用于创建提链任务，“幻光支付扫码 CDK”（`EXTRACT_LINK_HUANGUANG_PAYMENT_CDK`）用于自动支付扫码，两者分开保存。只有明确选择 `auto_payment` 模式、开启全局 `EXTRACT_LINK_AUTO_PAYMENT_ENABLED` 与平台 `EXTRACT_LINK_HUANGUANG_AUTO_PAYMENT_ENABLED`，并已配置支付扫码 CDK 时，请求才携带 `chongyun_auto_submit: true` 和 `chongyun_cdk`。仅提链与手动支付均不携带这两个扫码参数，也不使用支付扫码 CDK。自动支付开关默认关闭，支付扫码 CDK 默认空字符串；密钥加密保存在运行配置数据库中，配置 API 和非敏感快照不返回内容。

同页可配置“XXSYUN API Key”（`EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY`）和“幻光超时后转 XXSYUN”（`EXTRACT_LINK_HUANGUANG_SCAN_FALLBACK_ENABLED`，默认关闭）。幻光平台本身已实现后台逻辑：先走幻光扫码，90 秒未接单后取消并确认退次，才转 XXSYUN。本客户端仅在新建自动支付任务时透传 `scan_fallback_enabled` 和 `fallback_xxsyun_api_key`，由平台执行后台转单；缺少 Key 时不启用转单，仍先走幻光扫码。

XXSYUN Key 下方的“查询剩余次数”单独查询备用扫码额度，不与两种幻光 CDK 额度混用；可读取已保存 Key 的次数，也可用尚未保存的非空输入查询；明确清空后查询会提示未配置，不会默用旧 Key。查询不会保存、清除或覆盖配置。剩余次数为零时显示 0，总次数和占用次数未返回时显示未知；剩余次数直接使用接口值，不再扣减占用次数。Key 属于密钥，加密保存在运行配置数据库中，不会进入非敏感快照或任务数据，查询接口不回显 Key；Key 无效或已失效、网络异常、平台限流和响应格式错误分别使用固定中文提示说明原因。

幻光入口和出口代理池可在「配置 → 提链 → 幻光」分别填写，对应 `EXTRACT_LINK_HUANGUANG_ENTRY_PROXIES`、`EXTRACT_LINK_HUANGUANG_EXIT_PROXIES`。每行一条完整代理 URL，支持 `http`、`https`、`socks5`、`socks5h` 和认证信息，每侧去重后最多 500 条。填写某侧后，提链请求向平台发送该侧完整候选列表；某侧留空时，才为该侧从统一代理池领取 IN 线路。请提供适用于 UPI 的 IN 代理。两项默认空列表，保存后热加载，对下一次执行或重跑生效；代理地址加密保存在运行配置数据库中，配置 API 和非敏感快照不返回内容。已配置时输入框留空不会覆盖旧值，使用“清除”可恢复该侧的统一代理池来源。

新平台的 `EVENT_TIMEOUT` 表示本次持续监控的等待预算，不包含前置查活和远端创建，也不是平台任务的最长执行时间。轮询间隔和单次请求均受剩余预算限制；状态/步骤变化会写入任务事件，无变化时每 30 秒记录等待摘要，查询失败按 10/20/30 秒退避。预算到期保留远端任务，可继续同步状态或重跑；同步读取不会重新创建远端任务。幻光轮询默认 10 秒，流光默认 3 秒，均可单独配置。

幻光在首轮预算到期后自动转为同一次执行的定时续查，每次有限查询后释放线程与账号租约，等待期间显示“等待平台同步”。续查与新任务交替调度，最多同时占两个执行槽，仍受平台、批次和共享并发限制；并发为一时两类任务轮换。短暂网络失败保留上次有效结果继续查询，重启后恢复仍在自动查询范围内的原单。平台自动重提的子任务沿原凭据追踪，父子付款材料各自保存；当前付款入口属于当前子任务。

「配置 → 提链 → 幻光」可设置自动续查总时限（`EXTRACT_LINK_HUANGUANG_RECONCILE_TIMEOUT`，默认 3600 秒）、无进展等待（`EXTRACT_LINK_HUANGUANG_NO_PROGRESS_TIMEOUT`，默认 900 秒）和连续查询失败上限（`EXTRACT_LINK_HUANGUANG_MAX_QUERY_FAILURES`，默认 12 次）。总预算从原单首次监控起计算，包含首轮监控，不包含尚未创建原单时等待 CDK 的时间；重复旧状态、查询失败或服务重启不重新开始预算。达到任一限额，或连续 3 次原单查询返回 HTTP 404，就停止本地自动续查，显示具体的停止原因，保留原单引用和已有付款材料，不推断远端失败或再次支付。手动“同步状态”仍可读取原单一次，但不会因读到旧状态而无限重启自动续查；“重跑”仍按现有入口执行，创建新提链时继续检查双 CDK 额度。

平台声明支持提交回执时，幻光单账号也使用单行批次提交，随机回执凭据在发送前保存到私有存储。提交超时或响应丢失后仅查询原回执，不重复提交。旧任务没有任务 ID 且未保存回执凭据、或登录结果尚未确认时，仍需依据原始记录处理。工作台“运行中”只统计本地实际执行，不把已经结束查询的旧远端快照算入并发。

### 提链批次

提链工作台通过“新建批次”按注册日期、邮箱来源、邮箱搜索、历史提链状态和套餐优惠筛选账号。套餐优惠可选全部（包含已确认有优惠和无优惠）、全部可提链优惠、Plus 免费试用、半价、其他折扣、其他优惠或无优惠；“无优惠”需单独选择，表示本地上次成功查询未发现 Plus 优惠，不代表当前没有优惠，提链结果以平台实际返回为准。未知、套餐待查及非 free 套餐不进入提链批次。新建批次只显示总匹配数与本批计划数，不展示账号明细预览或平台准入列表；平台可用性仍在平台选项中提示，无需逐个勾选。提交和执行前都会重新校验资格，排除归档、停用、没有 AT 或正在执行交互任务的账号；AT 过期的账号仍可进入批次，并按通用配置决定是否预检和刷新。新建批次可按所选平台选择提链类型，幻光当前仅支持 UPI。每批可设置并发账号数（1–50），默认值由配置项 `EXTRACT_LINK_BATCH_WORKERS` 控制。该值保存在批次中，任务重跑继续沿用；实际运行同时受全局、提链类型、本批并发和平台并发限制。旧批次没有单独并发值时保留平台约束，仍须遵守全局与提链类型上限。

候选预览和批次创建 API 的 `filters` 支持 `never_provider`（空值、`legacy`、`lumen_flow`、`huanguang` 或 `anguang`），筛选未在指定平台运行过的账号；该条件与全局 `extract_status` 同时生效。`promotion=all` 包含已知优惠和已确认无优惠，不包含优惠未知或套餐待查的账号。

“启用平台”只控制平台开关；新建批次还要求该平台配置有效 API 地址和 CDK。启用但缺少连接配置的平台会在平台选项中显示为不可用并说明缺项。

工作台通过顶部筛选查询平台、模式与批次，右侧提供刷新、导出和新建批次；任务每页 20 个，每条任务单行展示，列宽按内容展开，列表支持左右滚动。历史批次与任务分页固定在桌面工作台底部，列表独立滚动。列表、配置和批次导航独立加载，慢请求不会阻塞任务首屏；统计卡片移至侧栏独立的「提链统计」菜单，工作台不自动查询平台额度。状态栏采用下划线标签，按全部、排队中、进行中、扫码中、已暂停、已停止、已出链、扫码完成、失败排列，运行中的任务自动刷新。扫码中要求已有明确扫码进度、提交或订单记录；已暂停仅展示明确的暂停记录，不代表支持暂停操作。列表筛选限定在所选批次，重跑保留原批次归属；默认“全部任务”同时保留历史单独任务。创建请求使用持久提交标识，网络异常后重试会返回同一批次，避免重复选取下一批账号。

「提链统计」保留今日任务出链、今日任务 Plus 和当前待支付三项指标；可按近 7、30、90 天及平台筛选，展示任务总数、已出链、已支付、Plus 已确认、阶段成功率、平均成功运行耗时、每日趋势、平台对比、失败分类与模式分布。排除已删除任务，每个 Task 只按最新 Run 计一次，不按账号去重；日期以北京时间任务创建日归属。成功率分别使用「已出链 ÷（已出链 + 提链失败）」和「已支付 ÷（已支付 + 支付失败）」，未结束和已停止任务不计入失败分母，空分母显示破折号。当前待处理数量覆盖所选平台全部日期，不受统计日期影响。只读接口为 `GET /api/extract-workbench/analytics?days=30&provider_id=anguang`，`days` 仅允许 7、30、90，`provider_id` 可省略。原今日概览只读接口继续保留，具体口径如下：

| 指标 | 取数口径 |
| --- | --- |
| 今日任务出链 | 北京时间今日零点至次日零点前创建的任务，最新执行的提链状态为成功。不是今天发生出链的次数。 |
| 待支付 | 全部历史任务中，已经出链、自动续查未停止，且支付待完成；手动支付的未支付任务也计入。 |
| 今日任务 Plus | 北京时间今日创建的任务，最新执行已确认 Plus 到账。不是今天实际到账的次数。 |

工作台和总览不设置人工核对分类或提醒。历史任务继续按已保存的提链、支付和 Plus 结果展示；自动续查停止时显示“已停止查询”及具体原因，平台响应缺失时保留缺失原因，不推断远端成功或失败。历史接口保留 `needs_review` 兼容字段，界面不使用该字段。

列表状态标签按当前平台、模式、批次和搜索条件统计；“已出链”“扫码完成”“失败”等反映不同阶段的结果维度，数量可能重叠，不能相加代替“全部”。“扫码完成”仅表示支付成功，Plus 到账仍独立核验和统计。现有历史记录没有稳定的首次出链时间，任务更新时间也会被同步刷新，因此不以更新时间推测实际出链日或到账日。

选中具体批次后，可在批次选择框旁点击“取消批次”，确认后取消整批仍在排队的任务，包括等待 CDK 额度的任务，不受当前筛选和分页限制。“全部任务”视图不允许取消批次。已经运行或完成的任务继续保留；取消期间刚开始运行的任务会跳过。仍在入队的批次会提示等待入队结束。取消后同步解除账号的排队占用，保留已有提链结果及新任务状态。操作结束后显示取消、跳过和失败数量，并刷新批次与任务列表；存在失败项时可再次点击，补齐剩余取消和账号状态同步。取消仅终止本地排队，不会向平台发起退款或取消已提交的支付订单。

工作台重跑没有原单或提链已明确失败的任务时，沿用原运行模式和已保存的提链尝试次数，并重新检查该模式开关；自动支付任务继续使用自动支付，已有未失败原单则只同步原单状态。

创建新提链任务时，历史提链提交、支付处理中（`pending`）、支付结果未知（`unknown`）、支付成功（`succeeded`）记录及旧请求意向均不再单独阻止自动支付入队。账号当前仍有活动交互任务或提链占用时，继续避免同一账号并发执行；套餐优惠、AT 等当前资格仍正常校验。

支付回执和 Plus 到账分别显示。自动或手动支付任务已经出链、支付已确认，且任务创建后的独立套餐查询成功确认 Plus/Pro 时，列表会显示“Plus 已到账”，并计入“Plus 已确认”筛选；独立 XXSYUN 支付以本单提交时间作为套餐查询的新鲜度基准。任务开始前的历史查询、失败查询和仅提链任务不会因此被补记为本次到账。

幻光自动支付原单扫码已经完成、平台权益检测结束但仅给出推断结果时，可结合任务创建后成功的独立 Plus/Pro 套餐查询，确认支付成功；XXSYUN 已明确完成的原单也遵循这一核验规则。开启支付后套餐查询时，扫码完成即可触发独立查询，按支付后查活与刷新配置处理失效 AT，不必先等支付确认为成功。任务记录本地联合核验的来源与查询时间，保留平台原始推断标记；后续同步沿同一原单查询。扫码未完成、平台仍在查询或明确失败时，独立套餐结果不能单独把支付改成成功。

原提链任务结束后再独立查询套餐时，若查询成功确认 Plus/Pro，且查询时间晚于原单最后保存和任务结束时间，系统会依据已保存的扫码完成证据补齐支付成功、到账确认及任务成功状态，刷新工作台筛选和批次统计。服务启动时也会补齐符合条件的历史记录；有新 Run、取消请求或未确认的远端提交时保留原状态。补齐覆盖幻光完整扫码证据，以及虾扯蛋链、流光和幻光明确支付成功的原单，包括支付已成功但到账状态尚未补齐的任务；服务每分钟按已保存证据检查一次，补偿中断和临时写回失败。补齐过程只更新本地记录，不重新提链、查询平台或再次付款；平台原始推断标记、付款材料和历史事件继续保留。

该独立套餐查询在提链原任务内完成，沿用套餐查询的国家、代理和重试配置，不创建另一条账号任务。查询确认 Plus/Pro 后立即收口原单；查询成功但仍是免费套餐显示“未确认到账”，查询失败单独记录失败，均可点击“同步”重查原单。进程中断后会恢复尚未完成的套餐核验，不重新提链或再次付款。

点击“同步状态”后，新 Run 入队时即继承同一原单的公开状态与私有恢复凭据，排队期间仍保留已出链记录。旧单首次查询未再返回支付材料时保留该单已保存的材料；平台自动重提产生子单时，“已提链”保留历史成功事实，当前支付入口仍只使用当前单的材料。

### 配置保存后没生效？

WebUI 配置页保存后会热加载。Codex 补跑线程启动前也会重新热加载一次配置。

提链工作台的页面轮询可在「配置 → 提链」设置：活跃任务间隔 `EXTRACT_LINK_POLL_ACTIVE_SECONDS` 默认 3 秒，待支付间隔 `EXTRACT_LINK_POLL_IDLE_SECONDS` 默认 15 秒，读取失败后的退避上限 `EXTRACT_LINK_POLL_BACKOFF_MAX_SECONDS` 默认 300 秒。保存后刷新工作台页面生效；这些设置只控制页面读取，不改变平台查询和付款任务的执行间隔。

配置页分为「注册与账号、代理与网络、邮箱与验证码、浏览器、服务集成、提链、系统与维护」七组，常用参数优先展示，高级参数折叠。「注册与账号」内的查活、刷新 AT、补密码、补 2FA、邮箱换绑与查询套餐并列，各自集中维护相关参数。字段使用统一高度和对齐规则；枚举单选、国家和有序列表多选、数字范围校验复用统一交互。详细说明、配置键和来源收进可点击帮助，搜索仍可定位隐藏或高级配置。切换分类和保存失败时保留未保存值。

密钥只显示是否配置，留空未修改不会覆盖旧值，明确清除后才删除配置值。`EMAIL_SOURCE` 控制新任务可领取的邮箱来源：自动模式至少启用一个来源，手动模式可为空。邮箱资源页默认只显示已启用来源和收码依赖；iCloud 使用 `forward_butler` 时保留 Email Butler 入口，历史桥接开启时保留 iCloud 配置。邮箱资源页可通过“显示未启用”查看停用的服务。已注册账号的取码仍按账号保存的来源恢复。

「配置 → 邮箱 / OTP」提供通用邮箱 / OTP、iCloud 隐藏邮箱、Email Butler 和 Remail 四个配置分组。GPTMail、MailNest、MailCode、西瓜邮箱、CloudMail、Outlook 邮箱池、Cloudflare 临时邮箱和 Cloudflare 域名邮箱的专属字段已退出配置页。通用分组中的 CLI 默认邮箱顺序仍支持现有本地库存来源。

AT 刷新窗口、单轮上限、封号扫描首次延迟/回看天数和提链超时由 schema 和配置页统一维护。标记“需重启”的运行字段会写入数据库，但当前进程中的既有 worker 不会伪装成已切换，重启后才开始使用新值。

自动刷新 AT、刷新 Codex 凭证、封号邮件扫描和原始认证上下文清理在启动时关闭，也可以保存配置后启用；调度线程最长约 60 秒识别开关变化，实际执行仍遵循首次延迟、已保存的下次执行时间和扫描间隔。关闭开关会阻止下一轮执行，已经开始的任务继续完成。

配置页按实际执行范围校验重试次数、等待时间和每轮处理量。若历史配置超出范围，保存会指出具体键及允许范围，需要一起修正。`PLAN_CHECK_WORKERS`、`PLAN_CHECK_QUEUE_LIMIT` 仅保留历史环境变量兼容，已退出配置页；套餐查询等持久账号任务同时受 `GLOBAL_TASK_WORKERS` 和各独立类型上限约束，旧 `ACCOUNT_BATCH_WORKERS` 只供迁移参考。并发配置提交与准入使用同一数据库锁及 revision；下调不终止现有执行，等待占用回落后继续派发。

`config/schema.py` 统一维护可编辑配置默认值，`config/*.py` 导出对应模块常量。运行时配置通过 WebUI 配置页写入数据库并覆盖默认值；修改默认值源码后，已有 CLI 进程需要重启。

### Roxy 无头保存后仍弹窗口？

检查：

```python
ROXY_OPEN_HEADLESS = True
```

并确认 Roxy 版本支持 `/browser/open` 的 `headless` 参数。日志会打印实际传入的 `headless`。

### 出口 IP 不是日本时点到 Google 登录？

当前 Roxy 注册邮箱入口已改为只按 DOM 技术属性定位，并排除三方登录按钮。不会再靠按钮文字匹配“Continue”。

### Codex 显示 `Check your phone` 被误判失败？

已兼容：`Check your phone / Enter the verification code...` 会识别为手机验证码页，进入等待短信验证码流程。

### 手机 OTP 提交后日志曾显示失败，但后面成功？

已修复：提交手机 OTP 后会等待页面离开手机号流程或 callback，不再 3 秒后用旧页面文案误判失败。

### Codex 失败但注册成功怎么办？

账号会保存，Codex 状态会标记失败。可以在 WebUI 账号页点击补跑，或使用：

```bash
python tools/maintenance/test_codex_oauth.py --email <邮箱> --verbose
```

### 没有接码平台能注册吗？

可以。注册主流程不依赖接码。Codex OAuth 也可以在未配置接码平台时启动；若不希望使用手机接码，在「配置 → 邮箱与验证码 → 接码平台 → 通用接码」关闭：

```python
CODEX_PHONE_ENABLED = False
```

关闭后，不需要手机验证的 Codex OAuth 照常完成；遇到手机号或手机短信验证则明确报错退出。完全不需要注册后自动授权时，可另外设置 `ENABLE_CODEX_AUTO = False`。

---

## 项目结构

```text
.
├── main.py / web.py / webui.sh      # CLI、WebUI 与托管启动入口
├── config/                         # 配置默认值、环境覆盖、运行配置与热加载
├── contracts/                      # 无初始化副作用的操作选项、内核身份与能力绑定
├── core/
│   ├── kernels/                    # 内核 → 实现 → 操作的执行代码
│   │   ├── browser/roxy/           # 注册、AT、密码、2FA、Codex 与旧 AT probe
│   │   └── protocol/              # local/ 账号操作、protocol_oss_2/ 注册与上游源码
│   ├── registration/               # 注册公共编排、调试、检查点、恢复与后处理
│   │   ├── service.py / dispatcher.py / standalone.py
│   │   ├── roxy/ / protocol_oss_2/ # 两种领域生命周期与旧公开兼容入口
│   │   └── errors.py / driver_selection.py # 注册错误展示与历史驱动执行映射
│   ├── accounts/                   # 凭据、补全、导出、AT 刷新与认证上下文清理
│   │   └── liveness/ / plans/ / inspection/ / email_change/ / deactivation/
│   ├── codex/                      # OAuth、操作编排、重试与凭证刷新；roxy/、legacy/
│   ├── email/                      # 来源调度、库存、供给、派生地址、收件和 OTP
│   │   ├── outlook/ / generic_api/ / cloudflare_domain/ / cloudflare/
│   │   ├── email_butler/ / icloud_hide/ / gptmail/ / mailnest/
│   │   └── remail/ / mailcode/ / xigua/ / cloudmail/
│   ├── extract_link/               # 提链服务、查询、对账、支付确认与公共契约
│   │   └── legacy/ / lumen_flow/ / huanguang/ / anguang/ # 各平台客户端
│   ├── proxy/ / sms/               # 代理租约、库存、线路与接码生命周期
│   ├── operations/                 # 跨业务任务、执行池、进度、取消、日志与保留策略
│   ├── storage/                    # PostgreSQL 基础设施与按业务归组的仓储
│   │   ├── postgres.py / records.py / runtime_config.py / db_legacy.py
│   │   └── accounts/ / registration/ / email/ / codex/ / operations/ / extract_link/ / proxy/
│   ├── auth/                       # 注册、账号与 Codex 共用认证；browser/、protocol/
│   ├── browser/                    # 浏览器产品客户端、Profile、资源与流量；roxy/、legacy/
│   ├── network/ / runtime/ / integrations/ # 网络诊断、持久调度与外部集成
│   └── db.py / account_task_store.py / operation_task_store.py
│       roxy_registration.py           # 本地 Roxy 模块对象兼容入口
├── webui/
│   ├── app.py / blueprint.py       # Flask 装配与原 endpoint 兼容注册
│   ├── route_helpers.py / runtime.py / auth.py / config_editor.py
│   ├── routes/                     # 按业务分组的 Flask Blueprint
│   ├── templates/                  # 主页面 index.html、登录页 login.html
│   └── static/
│       ├── css/shell.css / css/shared/ / css/pages/
│       └── js/bootstrap.js / js/shared/ / js/pages/ # 按页面归组，保留 script 顺序
├── tests/                          # 按被保护业务分组，公共隔离与读取帮助文件留根部
├── tools/
│   ├── test_isolated.py / test_profiles.py / release.py / check_*.py
│   └── diagnostics/ / benchmarks/ / maintenance/ / migrations/
├── docs/                           # 现行架构、关键流程与开发维护说明
└── sentinel/                       # Sentinel Node.js 子进程与依赖
```

历史 `accounts/`、`codex_accounts/`、`logs/`、`.env` 和 `.venv/` 等是本地运行时数据或凭证目录，故意不列入代码结构，也不得提交。

公共逻辑放在所属业务目录根部，具体驱动、邮箱来源和提链平台放入各自子目录；跨业务认证和浏览器能力分别放在 `core/auth/`、`core/browser/`。此次采用整文件归位，尚未从混合模块中抽取独立实现的接码和代理提供方仍保留在 `sms/provider.py`、`proxy/provider.py`、`proxy/sources.py` 中。

工具的真实实现按用途放入子目录，已有 `python tools/<原脚本>.py` 命令保留为薄兼容入口；新代码和文档优先使用真实实现路径。保留的 core 兼容入口绑定同一模块对象，不复制全局状态。

完整文档入口见[文档导航](docs/README.md)；功能入口、实现和定向测试见[功能链路与测试影响地图](docs/architecture/functional-map.md)。

---

## 开发与验证

任务中心采用独立的 Vue 3 / TypeScript 前端工程，其他页面逐步迁移，详见[架构收敛与模块迁移](docs/architecture/convergence.md)。前端开发和构建要求 Node.js 22.12+（建议当前 22 LTS）；Python 服务继续同域提供 API 与静态资源，线上无需构建前端。Sentinel、protocol_oss_2 等业务模块仍遵守各自的 Node.js 运行依赖。

```bash
cd frontend
npm ci
npm run build
```

修改 `contracts/` 下已纳入生成脚本的 OpenAPI 后运行 `npm run generate:api`，Team 类型输出为 `frontend/src/api/teams-schema.d.ts`。`webui/static/task-center/` 的构建结果与源码、锁文件一起提交，适配现有不可变发布复制流程。部署服务器无需 npm。开发可运行 `npm run dev`，其 API 代理指向本机 8000 服务。发布前需要预览页面时可使用[合成预览](frontend/README.md)。

非重大架构调整只运行与本次改动直接相关的测试，按测试文件或用例选取。重大架构调整按受影响的模块和契约扩大范围。 不为常规验收专门构造 50 万级任务数据或运行相应基准；此类大规模造数与压测仅在用户明确要求时开展，不作为默认交付门槛。大多数 UI 改动在部署后使用真实浏览器验收对应页面和交互，涉及业务逻辑或接口契约时运行直接相关的测试。

Python 测试统一使用 `tools/test_isolated.py`。运行前在开发环境中提供独立测试库的 `DATABASE_URL`，入口负责隔离项目 dotenv 和业务环境配置。以下命令以配置默认值改动为例。

```bash
python tools/test_isolated.py --profile all -- tests/config/test_config_defaults.py -q
ruff check config/
```

`--profile all` 在指定路径内运行普通和扩展测试。profile、隔离要求和更多定向命令见[发布与验证](docs/development/release-verification.md)。

存储测试继承 `tests.support_pg.PostgresTestCase`，通过统一入口使用隔离的 PostgreSQL 测试 schema。详细存储约束见[存储架构](docs/architecture/storage-architecture.md)。

验证真实业务任务时，先验证单任务，再逐步增加并发。测试结论要区分静态测试、数据库状态、浏览器链路和实际服务运行状态。

Roxy 单任务重跑可通过 `POST /api/jobs/{id}/retry` 显式指定 `proxy_country: "JP"`（ISO 两位国家代码）。该参数仅支持 Roxy 注册、原身份续跑及账号配置补跑，只写入新子任务，不修改原任务或全局国家；账号配置补跑的套餐、浏览器及换线均使用指定国家。原账号 Profile 可用时，确认关闭、更新代理后重开；明确缺失时沿用原身份创建替代环境并更新绑定。已有其他国家的活动重跑任务时返回冲突，不中途切换线路。批量重跑接口不接受该参数。

---

## 使用建议

- 日常批量使用 WebUI，不建议直接同时开多个 CLI 进程。
- 注册线程数建议不超过可用代理数。
- 如果要复用账号环境，Roxy 一号一环境和账号环境复用建议保持开启，并关闭 `ROXY_DELETE_PROFILE_AFTER_RUN`；如果优先释放 Roxy Profile/窗口额度，则开启删除开关，但后续任务会重新创建环境，不能同时获得 Profile 复用和删除后的额度释放。
- 调试页面或接口问题时，在「发起注册」勾选「调试模式」，随后发起注册或重跑。该开关作用于本次提交的任务：Roxy 强制显示窗口，抓包按任务隔离；账号配置补跑也在登录前启动抓包，失败后在清理浏览器前保存现场。点击「释放现场」、停止任务或达到保留超时后继续自动清理。单任务重跑 API 可显式指定 `registration_driver=roxy` 和 `debug_enabled=true`，适用于完整注册、原身份续跑及账号配置补跑；仅新子任务保存覆盖设置，原任务和全局配置不变。账号配置补跑的显式 Roxy 模式使用浏览器登录和 2FA 设置，套餐查询仍沿用原查询实现。
- 原身份续跑进入页面提供的密码登录入口时，整体导航超时后会重新检查页面；同源密码页已有可用密码框且阶段预算尚有剩余时继续登录，仍为空白或没有可用密码框时保留失败。
- 本地 Roxy 认证在验证码页发现实际提供的同源登录或创建密码入口、且本地保存了 OpenAI 密码时，每轮认证会在原预算内最多选择一次密码入口并复用保存值，详见[账号密码说明](#账号密码说明)。密码结果与后续邮箱验证、MFA、Session 和 AT 分别记录；
- 账号配置从 ChatGPT 登录页重新登录时，与注册共用邮箱准备、提交及认证跳转预算和一次导航恢复。表单未就绪或提交未确认时保留原始错误，不再跳过登录直接读取 session；页面进度会显示加载、派发及确认阶段。
- Roxy 注册先保留自然捕获的权益快照（省流量模式在切换轻量页前读取，普通模式在首页观察后读取），Codex 和 2FA 结束后集中补查套餐与额度，「查询套餐」计时只覆盖这段处理。主动请求只允许在 ChatGPT 页面内发送，受浏览器内中止超时约束，结束后恢复原脚本超时；日志单独记录本轮查询耗时与来源。后台补查仍使用独立任务。
- 在任务日志的「网络调试」区域查看请求状态、阶段、耗时和错误，可选择同批成功任务自动对比，也可下载已经脱敏和限流的 HAR。Cookie、Token、密码、OTP、邮箱和 URL 查询值不会明文写入抓包。
- Roxy 注册进入邮箱验证码路由后，先确认输入框已挂载。持续空白 3 秒、出现 `400 Invalid content type: text/html` 或明确的 `5xx` Route Error 时，本次浏览器执行最多刷新一次，沿用原阶段预算；验证码提交后的刷新只观察原结果，不重复填写、提交或自动重发。
- 验证码页的认证初始化请求尚未结束、页面仍在加载或水合时，先在原预算内等待，不按空白时长提前刷新。原身份显式续跑在进入密码步骤前若确认认证会话失效，可在该步骤剩余预算内先切离失效文档、再重新登录一次，沿用原邮箱和密码，并按新登录的邮件时间收码；旧请求记录继续保留。
- 原身份续跑若页面仍明确提供创建密码入口，会进入该实际链接并使用保存的原密码。资料页准备和提交后确认分别计时；注册入口点击资料提交后最多等待 `90` 秒确认完整会话，保留有界刷新恢复时间，不重复提交资料。
- 登录页 GET 遇到隧道或连接重置错误时，最后一次导航可额外只读观察最多 `10` 秒；仅确认受信来源出现可用控件后继续，不追加 GET 或表单提交。同一任务换线后的每次调试失败均单独暂停，上一轮的结束调试不会自动释放下一轮现场。
- 注册验证码提交后若已回到 ChatGPT，使用剩余确认预算读取完整会话并匹配原邮箱，不再循环启动两秒 Token 探测。已核验会话供资料确认和 Token 保存复用；读取失败时仍只做有界页面恢复，不能凭首页 URL 或接口响应头判定账号成功。
- 邮箱验证码输入触发但被页面取消的表单事件，不再阻止首次点击「继续」。脚本会确认当前表单仍可用并点击一次；已观察到验证码请求、同表单 POST 或未取消的原生 POST 时继续等待原结果。日志只记录事件取消状态、请求次数与点击标记，不记录验证码。
- Roxy 失败任务已结束且浏览器仍保留时，重跑优先接管同一 Attempt 的原窗口。已经进入邮箱验证码或资料页且可继续时，从当前步骤继续；密码或验证码提交仍未知、重发结果未知，或认证页为空白/邮箱入口时，使用保存的原密码自动进入新的登录流程，服务器仍要求创建密码时也沿用原密码。新登录按新邮件时间收码，旧未知提交记录持续保留，不要求人工核对。缺少原邮件时间时不能使用旧页面开始收码。旧 worker 尚未退出或调试现场仍暂停时不能接管。保留窗口打开时即在 PostgreSQL 的 Attempt 私有上下文保存最小连接资料，失败收口时更新原邮件时间；进程重启后，账号尚未落库的任务也能恢复原窗口。有账号绑定的历史 Profile 仍支持恢复调试连接。原窗口已关闭或没有保存连接关联时，使用原邮箱、原密码继续认证。
- 原身份续跑遇到邮箱认证停滞时，可在共享总预算内通过新页面最多恢复一次登录；原提交事实继续保留。已保存密码的登录在刷新后确认同一邮箱的新密码表单，可补填原密码一次，两次提交共用最初截止时间。已进入验证码、资料或完整登录态时直接向后推进，不重复提交。OAuth 回调错误页、验证码页缺少可信原邮件时间时，沿用原身份重新登录；完整调试模式会保存刷新前的页面现场。
- 普通失败任务在同一日志面板显示「失败诊断」：分类、页面状态、失败请求和截图；普通模式不会保存成功请求或请求/响应正文。
- 保留时间、并发暂停数、单正文/单任务/全局容量、产物保留天数和异步队列长度在「配置 → 注册设置 → 注册调试」管理。调试抓包位于 `logs/debug/<job_uuid>/`，属于运行时私有数据，不得提交。
