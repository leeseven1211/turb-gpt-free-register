"""依据原驱动目录组装配置选项。"""

def build_options(_options, PROTOCOL_VERSION_OPTIONS, operation_driver_options):
    """使用 schema 的原选项类型和构造规则。"""
    return {
        "PROXY_POOL_SOURCE": _options(("1024proxy", "1024Proxy"), ("711proxy", "711Proxy"), ("manual", "手动地址")),
        "ROXY_RANDOM_OS_CHOICES": _options("Windows", "macOS", "Linux", "IOS", "Android"),
        "BROWSER_DATA_SAVER_AUTH_FLOWS": _options(
            ("token_refresh", "刷新 AT"), ("live_check", "账号查活"),
            ("codex_oauth", "Codex OAuth"), ("account_action", "其他账号动作"),
        ),
        "BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES": _options(
            ("image", "图片"), ("media", "音视频"), ("font", "字体"),
        ),
        "BROWSER_PUBLIC_ASSET_CACHE_MODE": _options(
            ("off", "关闭"), ("observe", "仅观察"), ("enabled", "启用本地复用"),
        ),
        "OPENAI_PROTOCOL_VERSION": _options(*PROTOCOL_VERSION_OPTIONS),
        "REGISTRATION_DRIVER": _options(*operation_driver_options("registration")),
        "SENTINEL_RS_LOG_LEVEL": _options(
            ("trace", "trace"), ("debug", "debug"), ("info", "info"),
            ("warn", "warn"), ("error", "error"), ("off", "off"),
        ),
        "REGISTRATION_AUTH_MODE": _options(
            ("password", "优先使用页面密码入口"),
        ),
        "ACCOUNT_PASSWORD_DRIVER": _options(*operation_driver_options("password_setup")),
        "ACCOUNT_PLAN_CHECK_DRIVER": _options(*operation_driver_options("plan_check")),
        "ACCOUNT_LIVE_CHECK_DRIVER": _options(*operation_driver_options("live_check")),
        "ACCOUNT_AT_REFRESH_DRIVER": _options(*operation_driver_options("refresh_at")),
        "ACCOUNT_AUTH_PROFILE_MODE": _options(
            ("device_profile", "账号长期设备档案（推荐）"),
            ("current", "当前会话画像（每会话随机）"),
            ("account_stable", "账号稳定 Protocol 画像（旧派生表）"),
        ),
        "ACCOUNT_EMAIL_CHANGE_PROXY_MODE": _options(
            ("registration", "跟随注册线路"),
            ("direct", "直连"),
            ("pool", "静态代理池"),
            ("provider:1024proxy", "1024Proxy 独立租约"),
        ),
        "ACCOUNT_PASSWORD_PROXY_MODE": _options(
            ("registration", "跟随注册线路"), ("direct", "直连"),
            ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
        ),
        "ACCOUNT_2FA_PROXY_MODE": _options(
            ("registration", "跟随注册线路"), ("direct", "直连"),
            ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
        ),
        "ACCOUNT_PLAN_CHECK_PROXY_MODE": _options(
            ("registration", "跟随注册线路"), ("direct", "直连"),
            ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
        ),
        "ACCOUNT_LIVE_CHECK_PROXY_MODE": _options(
            ("registration", "跟随注册线路"), ("direct", "直连"),
            ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
        ),
        "ACCOUNT_REFRESH_AT_PROXY_MODE": _options(
            ("registration", "跟随注册线路"), ("direct", "直连"),
            ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
        ),
        "ACCOUNT_CODEX_PROXY_MODE": _options(
            ("registration", "跟随注册线路"), ("direct", "直连"),
            ("pool", "静态代理池"), ("provider:1024proxy", "1024Proxy 独立租约"),
        ),
        "TWOFA_DRIVER": _options(*operation_driver_options("twofa")),
        "ACCOUNT_2FA_DRIVER": _options(*operation_driver_options("twofa")),
        "ACCOUNT_CODEX_DRIVER": _options(*operation_driver_options("codex_oauth")),
        "CODEX_OAUTH_DRIVER": _options(*operation_driver_options("codex_oauth")),
        "CLOUDFLARE_AUTH_MODE": _options(
            "none", "bearer", "x-api-key", "x-admin-auth", "query-key"
        ),
        "OUTLOOK_FETCH_MODE": _options(
            ("auto", "远端优先，失败切 Graph"),
            ("remote", "只用远端服务"),
            ("direct", "只用 Microsoft Graph"),
        ),
        "ICLOUD_HME_INBOX_MODE": _options(
            ("sidecar", "sidecar 读取 iCloud IMAP"),
            ("forward_imap", "本机读取 Gmail"),
            ("forward_butler", "Email Butler PG 收件"),
        ),
        "REGISTRATION_PROXY_MODE": _options(
            ("pool", "静态代理池"), ("1024", "1024Proxy 平台 API"), ("none", "直连")
        ),
        "PROXY_1024_PROTOCOL": _options("http", "https", "socks5", "socks5h"),
        "PROXY_711_PROTOCOL": _options("http", "socks5", "socks5h"),
        "PROXY_POOL_PREFLIGHT_MODE": _options(("light", "轻量预检"), ("rust", "Rust 原生预检"), ("off", "关闭目标预检")),
        "PLAN_CHECK_PROXY_MODE": _options("auto", "proxy", "direct"),
        "ACCOUNT_ACTION_PROXY_MODE": _options(
            ("registration", "跟随注册线路"),
            ("1024", "1024Proxy 独立租约"),
            ("pool", "静态代理池"),
            ("direct", "直连"),
        ),
        "CODEX_AUTH_URL_SOURCE": _options(
            ("cpa", "CPA"), ("sub2", "sub2api"), ("local", "本地 PKCE")
        ),
        "SMS_PROVIDER": _options("grizzly", "l", "h"),
        "H_PHONE_ACQUIRE_MODE": _options(
            ("reusable", "优先复用历史号码"), ("new", "每次取新号码")
        ),
        "BROWSER_LOCALE_PROFILE": _options(
            ("jp", "日本"), ("cn", "中国"), ("us", "美国"), ("sg", "新加坡"), ("vn", "越南")
        ),
        "PROXY_1024_REGION": _options(
            ("", "沿用 API URL"),
            ("US", "美国"), ("JP", "日本"), ("GB", "英国"), ("CA", "加拿大"),
            ("AU", "澳大利亚"), ("DE", "德国"), ("FR", "法国"), ("NL", "荷兰"),
            ("SG", "新加坡"), ("KR", "韩国"), ("HK", "中国香港"), ("TW", "中国台湾"),
            ("ES", "西班牙"), ("IT", "意大利"), ("CH", "瑞士"), ("SE", "瑞典"),
            ("NO", "挪威"), ("PL", "波兰"), ("BR", "巴西"), ("MX", "墨西哥"),
            ("IN", "印度"), ("ID", "印度尼西亚"), ("TH", "泰国"), ("VN", "越南"),
            ("PH", "菲律宾"), ("MY", "马来西亚"), ("AE", "阿联酋"), ("TR", "土耳其"),
            ("Rand", "随机地区"),
        ),
        "EMAIL_SOURCE": _options(
            ("outlook", "Outlook"), ("generic_api", "通用 API"),
            ("cloudflare_domain", "Cloudflare 域名邮箱"), ("cloudflare", "Cloudflare Worker"),
            ("email_butler", "Email Butler"), ("gptmail", "GPTMail"),
            ("mailnest", "MailNest"), ("remail", "Remail"), ("cloudmail", "CloudMail"),
            ("mailcode", "域名邮箱 MailCode"), ("xigua", "西瓜邮箱"),
            ("icloud_hide", "iCloud Hide My Email"),
        ),
        "EMAIL_DERIVATION_SOURCES": _options(("icloud_hide", "iCloud 隐藏邮箱"), ("outlook", "Outlook")),
        "REMAIL_SERVICE_MODE": _options(("purchase", "长效购买"), ("code", "短效接码")),
        "REMAIL_SUPPLY_POLICY": _options(("public_only", "只使用公开库存"), ("private_first", "优先自己的库存")),
    }
