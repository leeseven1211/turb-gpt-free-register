"""注册主链路、账号配置与任务中心字段。"""

REGISTRATION_FIELDS = [
    # ---- 注册主链路 ----
    {
        "key": "OPENAI_CF_PREFLIGHT_ENABLED", "file": "openai_protocol.py", "type": "bool", "group": "注册主链路",
        "label": "协议登录预检挑战恢复（实验）", "help": "默认关闭；仅处理提交邮箱前的匿名登录页，每会话最多一次。缺少依赖或隔离环境时保留原预检结果，不重放密码或验证码。",
    },
    {
        "key": "ENABLE_CODEX_AUTO", "file": "codex.py", "type": "bool", "group": "注册主链路",
        "label": "启用 Codex OAuth", "help": "注册成功后自动跑 Codex 授权，凭证保存到数据库；手机验证按接码开关处理",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "刷新 AT 驱动", "help": "protocol 使用所选协议版本刷新；browser_roxy 直接使用 Roxy 指纹浏览器重新登录；rust 使用 sentinel-rs 原生内核（先复用会话，再按挑战重登）。普通查活保持独立。",
    },
    {
        "key": "SENTINEL_RS_REFRESH_BIN", "file": "sentinel_rs.py", "type": "str", "group": "账号补全",
        "label": "Rust 刷新专用二进制", "help": "可选，仅供普通 Rust 刷新 AT 使用；留空沿用原产物。注册、原生改密命令和严格设备回放仍使用原产物，不改变已有快照的构建绑定。部署固定路径优先。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_COUNTRY", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "刷新 AT 国家", "help": "留空跟随账号注册国家；也可指定本次刷新使用的国家。协议与 Roxy 刷新共用，任务入队后固定本次策略，登录开始前选定国家和线路；普通查活及注册使用各自国家策略。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_NETWORK_RETRIES", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "AT 网络故障换线次数", "help": "明确网络故障先尽可能沿原线路恢复一次，仍失败时换线重新登录；默认最多换线 2 次。0 表示仅原线路恢复。收件超时、验签失败、凭据拒绝及 403/429 限制不触发换线。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "AT 网络恢复总时限（秒）", "help": "首次 AT 登录及自动恢复共用的时间预算，默认 900 秒；包含原线路恢复、换线等待和重新登录。达到时限后保留具体错误及全部尝试记录，可继续手动重跑。",
    },
    {
        "key": "OPENAI_PROTOCOL_VERSION", "file": "openai_protocol.py", "type": "str", "group": "账号补全",
        "label": "刷新 AT 协议版本", "help": "v1 使用邮箱认证；v2 支持密码和 MFA；v3 优先复用已验证会话并增强 MFA、工作区兼容。仅影响协议刷新 AT；Roxy、注册、2FA、套餐和普通查活不读取此配置。",
    },
    {
        "key": "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "Roxy 刷新调试", "help": "实际使用 Roxy 刷新 AT 时，以有头浏览器全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。网络恢复或总时限耗尽时会关闭本次窗口。仅影响 Roxy 刷新，默认关闭。",
    },
    {
        "key": "REGISTRATION_AUTO_RETRY_ENABLED", "file": "register.py", "type": "bool", "group": "注册主链路",
        "label": "失败自动重试",
        "help": "注册任务失败后按原身份自动重试；身份验证等不可自动重试的失败会直接跳过。",
    },
    {
        "key": "REGISTRATION_AUTO_RETRY_MAX_ATTEMPTS", "file": "register.py", "type": "int", "group": "注册主链路",
        "label": "自动重试上限", "help": "每个失败任务最多自动重试几次；达到上限后停止。",
    },
    {
        "key": "REGISTRATION_AUTO_RETRY_DELAY_SECONDS", "file": "register.py", "type": "int", "group": "注册主链路",
        "label": "自动重试延迟(秒)", "help": "任务失败后等待多少秒再自动触发重试，避免与收尾清理冲突。",
    },
    {
        "key": "REGISTRATION_DRIVER", "file": "roxybrowser.py", "type": "str", "group": "注册主链路",
        "label": "注册主流程驱动", "help": "选择注册实现：roxy=本地 Roxy，protocol_oss_2=开源protocol-2，sentinel_rs=Rust 原生内核；历史驱动自动映射到现行实现",
    },
    {
        "key": "SENTINEL_RS_BIN", "file": "sentinel_rs.py", "type": "str", "group": "注册主链路",
        "label": "sentinel-rs 二进制", "help": "留空时自动查找 native/sentinel-rs/target/release/sentinel-rs、/srv/apps/sentinel-rs/target/release/sentinel-rs 或 PATH 中的 sentinel-rs",
    },
    {
        "key": "SENTINEL_RS_TIMEOUT_SECONDS", "file": "sentinel_rs.py", "type": "int", "group": "注册主链路",
        "label": "Rust 注册总时限（秒）", "help": "单次 sentinel-rs 原生进程的总时限，包含取码等待和回调；默认 1200 秒",
    },
    {
        "key": "SENTINEL_RS_LOG_LEVEL", "file": "sentinel_rs.py", "type": "str", "group": "注册主链路",
        "label": "sentinel-rs 日志级别", "help": "传给原生进程的日志级别；Turb 只保留脱敏后的失败尾部诊断，不转发正文",
    },
    {
        "key": "REGISTRATION_COUNTRY", "file": "register.py", "type": "str", "group": "注册主链路",
        "label": "注册国家", "help": "可多选；每个新任务从所选国家中随机取一个国家向统一代理池申请线路，与代理池默认国家独立。任务入队后固定本次国家，缺少此配置时兼容迁移原有效默认国家",
    },
    {
        "key": "REGISTRATION_AUTH_MODE", "file": "register.py", "type": "str", "group": "注册主链路",
        "label": "注册密码策略", "help": "当前页面提供登录或创建密码入口时优先使用；没有密码入口时继续邮箱验证码。取得匹配邮箱的 Token 且有本轮密码证据后才确认密码生效",
    },
    {
        "key": "REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS", "file": "register.py", "type": "int", "group": "注册主链路",
        "label": "密码提交跳转等待(秒)", "help": "从点击创建密码页的继续按钮后独立计时；默认 60 秒，避免慢代理下页面迟到进入邮箱验证码页却被提前判失败",
    },
    {
        "key": "REGISTRATION_PLAN_CHECK_ENABLED", "file": "register.py", "type": "bool", "group": "注册主链路",
        "label": "注册后自动查套餐", "help": "注册核心保存后独立查询套餐；关闭后不影响账号落库，之后可在账号管理中手动查询或补全",
    },
    # ---- 账号补全策略 ----
    {
        "key": "ACCOUNT_COMPLETION_PASSWORD_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全账号密码", "help": "“补全账号”发现账号缺少登录密码时补充；关闭后不会处理密码",
    },
    {
        "key": "ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全套餐状态", "help": "“补全账号”发现套餐未成功确认时补查；关闭后不会处理套餐",
    },
    {
        "key": "ACCOUNT_COMPLETION_2FA_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全 Authenticator 2FA", "help": "“补全账号”发现账号缺少 Authenticator 2FA 时启用；关闭后不会处理 2FA",
    },
    {
        "key": "ACCOUNT_COMPLETION_CODEX_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全 Codex", "help": "“补全账号”发现 Codex 未完成时提交 Codex OAuth；关闭后不会处理 Codex",
    },
    {
        "key": "ACCOUNT_COMPLETION_REFRESH_AT_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "补全时允许刷新 AT", "help": "默认关闭。开启后仅对已完成注册但缺少/无法使用 AT 的账号允许刷新；注册尚未完成的账号会优先继续原注册任务，不会刷新 AT",
    },
    {
        "key": "ACCOUNT_PASSWORD_RESET_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "允许邮箱重置账号密码", "help": "默认关闭。开启后，账号补全登录时若本地没有 OpenAI 密码，会点击忘记密码、读取邮箱验证码并设置新密码；只影响账号补全，不影响注册、查活和刷新 AT",
    },
    {
        "key": "ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "改密前先刷新 AT",
        "help": "协议改密时，若账号 AT 已过期或缺失，先跑一次刷新 AT，再进入重置流程；关闭后只支持会话仍有效的账号。",
    },
    {
        "key": "ACCOUNT_PASSWORD_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "密码补全驱动", "help": "roxy=RoxyBrowser（默认）；protocol=纯协议添加密码或显式修改密码，无需浏览器。补密码保留原添加流程；修改密码使用邮箱验证码重置并验证新密码",
    },
    {
        "key": "ACCOUNT_EMAIL_CHANGE_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "启用协议邮箱换绑", "help": "只通过 BrowserSession HTTP 协议执行邮箱换绑；远端结果不确定时不会自动打开浏览器兜底",
    },
    {
        "key": "ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "邮箱换绑最小账号年龄（小时）", "help": "默认 24。低于该账号年龄时在提交前拒绝，避免租用邮箱后被远端以账号过新拒绝；设为 0 可关闭门槛。",
    },
    {
        "key": "ACCOUNT_PLAN_CHECK_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "套餐补全驱动", "help": "当前唯一实现为纯协议，暂不可切换",
    },
    {
        "key": "PLAN_CHECK_PROXY_ALLOW_REUSE", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "查询套餐允许复用 IP", "help": "仅影响使用代理池的查套餐；开启后允许复用已检测 IP，各供应商及手动地址仍验证出口国家和健康状态。关闭后查套餐恢复严格独占和冷却，注册及认证任务继续使用独占租约。",
    },
    {
        "key": "PLAN_CHECK_PROXY_REUSE_LIMIT", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "查询套餐同一 IP 租用次数上限", "help": "仅影响使用代理池的查套餐；按实际出口 IP 在租约有效期内累计，包含首次租用。释放或进程重启不会清零，达到上限后换线；各供应商及手动地址仍验证出口国家和健康状态。仅在允许复用 IP 开启时生效。",
    },
    {
        "key": "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "AT 失效时自动刷新", "help": "默认开启。独立查套餐遇到 AT 缺失、本地过期或接口返回 HTTP 401 时，按“刷新 AT”配置自动刷新一次，保存成功后补查失败国家；成功国家保留结果。每次执行最多自动刷新一次，失败仍可手动重跑；不影响注册查套餐。新任务保存配置快照，缺少此项的历史任务重跑时读取当前开关。",
    },
    {
        "key": "PLAN_CHECK_PAYMENT_METHODS_ENABLED", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "查询支付方式", "help": "默认关闭。开启后独立查套餐会额外预检 Plus 活动的应付金额、结账会话和可用支付方式，耗时更长且可能因网络失败。关闭时只查套餐和优惠，不创建结账会话；不影响注册查套餐。新任务入队时生效，重跑沿用原任务设置。",
    },
    {
        "key": "PLAN_CHECK_COUNTRIES", "file": "proxy.py", "type": "list_str_multiline", "group": "代理与网络",
        "label": "独立查套餐国家列表", "help": "账号页独立查套餐按此顺序查询；支持换行、逗号或空格分隔，自动大写去重。留空沿用账号注册国家的单次查询路径；不影响注册查套餐。",
    },
    {
        "key": "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "查套餐单国线路等待（秒）", "help": "独立查套餐每个国家领取已验证线路的最长等待时间，范围 5-300 秒；某国缺货超时后继续后续国家。",
    },
    {
        "key": "ACCOUNT_LIVE_CHECK_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "普通查活驱动", "help": "可选 protocol_current 或 browser_roxy；browser_roxy 只验证已有 AT，不登录、不发 OTP、不刷新 AT；全局协议版本设置不影响普通查活",
    },
    {
        "key": "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "开放 Roxy 普通查活", "help": "灰度开关，默认关闭；开启后才允许将普通查活驱动设为 browser_roxy，且仍只验证已有 AT",
    },
    {
        "key": "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "密码错误后邮箱兜底", "help": "默认关闭；开启后仅在新认证会话由远端明确进入邮箱验证码 challenge 时继续，不从密码页盲发 OTP；结果仍保留 password_rejected，不重试密码",
    },
    {
        "key": "ACCOUNT_AUTH_PROFILE_MODE", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "Protocol 设备画像", "help": "device_profile（默认）优先复用账号长期设备档案，无档时按规则懒回填；current 为新会话生成随机设备画像；account_stable 在 v2/v3 协议刷新时按旧派生表懒创建。已冻结历史任务沿用原选择，不影响注册、普通查活和 v1。",
    },
    {
        "key": "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "保存认证原始上下文", "help": "默认关闭；开启后为支持的 v2/v3 或 Roxy 认证运行按白名单保存设备 ID、session 标识和代理上下文到私有表。v3 的加密会话缓存独立于此诊断开关。",
    },
    {
        "key": "ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS", "file": "account.py", "type": "int", "group": "账号补全",
        "label": "认证上下文保留天数", "help": "原始认证上下文的自动清理周期，默认 30 天；设置为 0 表示不自动清理，仍可手工逐行清理",
    },
    {
        "key": "TASK_CENTER_RETENTION_DAYS", "file": "operations.py", "type": "int", "group": "任务中心",
        "label": "任务历史保留天数", "help": "每天自动归档并清理超过此天数的终态任务；默认 7 天，设置为 0 关闭自动清理",
    },
    {
        "key": "TASK_CENTER_ARCHIVE_RETENTION_DAYS", "file": "operations.py", "type": "int", "group": "任务中心",
        "label": "清理归档保留天数", "help": "清理前生成的脱敏本地归档保留天数；默认 30 天，设置为 0 表示永久保留归档",
    },
    {
        "key": "LIVE_CHECK_ROXY_FALLBACK_ENABLED", "file": "proxy.py", "type": "bool", "group": "账号补全",
        "label": "刷新 Roxy 兜底", "help": "控制协议刷新 AT 失败后是否使用 Roxy 登录兜底，v2/v3 明确无新验证码邮件或 Butler 收件请求发生临时网络故障时也会尝试一次；来源验签、收件地址不匹配及凭据拒绝保留原错误。直接选择 Roxy 刷新时不读取此开关，普通查活不登录、不发码。",
    },
    {
        "key": "ACCOUNT_2FA_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "2FA 补全驱动", "help": "auto=自动选择（优先复用有效 AT，需要时协议重认证；组合补密码时复用对应驱动取得的新 AT）；protocol=协议开通并按配置回退浏览器；browser=直接浏览器",
    },
    {
        "key": "ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "2FA 协议失败后浏览器兜底", "help": "仅用于账号补全；auto/protocol 失败后是否允许打开 Roxy 安全设置页面，默认开启",
    },
    {
        "key": "ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED", "file": "account.py", "type": "bool", "group": "账号补全",
        "label": "2FA 需要时协议重认证", "help": "仅用于 auto/protocol；没有可复用 AT 或旧 AT 被 MFA 接口要求近期认证时，先走协议邮箱 OTP 换新 AT，再继续开通；默认开启",
    },
    {
        "key": "ACCOUNT_CODEX_DRIVER", "file": "account.py", "type": "str", "group": "账号补全",
        "label": "Codex 补全驱动", "help": "可选纯协议、RoxyBrowser 或跟随注册主流程；三种路由都由 Codex OAuth 执行器处理",
    },
]
