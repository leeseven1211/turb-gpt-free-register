"""邮箱来源、OTP 和兼容邮箱服务字段。"""

EMAIL_FIELDS = [
    # ---- 邮箱 / OTP ----
    {
        "key": "USE_EMAIL_SERVICE", "file": "email.py", "type": "bool", "group": "邮箱 / OTP",
        "label": "自动取邮箱+收码", "help": "True=从邮箱池自动领邮箱并自动收 OTP；False=手动模式：用 REGISTER_EMAIL，OTP 在任务页手填",
    },
    {
        "key": "REGISTER_EMAIL", "file": "register.py", "type": "str", "group": "邮箱 / OTP",
        "label": "手动注册邮箱", "help": "USE_EMAIL_SERVICE=False 时必填。例如你的 outlook.com 地址；OTP 去网页邮箱看，再回任务页提交",
    },
    {
        "key": "REGISTER_NAME", "file": "register.py", "type": "str", "group": "注册主链路",
        "label": "显示名称", "help": "留空则自动生成英文名",
    },
    {
        "key": "OTP_MAX_WAIT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "OTP 最长等待(秒)", "help": "单轮等待验证码邮件的最长秒数；所有注册/登录/刷新共用。超时后按“重发次数”重发再等。",
    },
    {
        "key": "OTP_RESEND_COUNT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "OTP 重发次数", "help": "一轮等待超时后重发验证码的次数；0 表示只等一次不重发。总等待时长≈(1+重发次数)×最长等待，需小于任务卡死阈值。",
    },
    {
        "key": "OTP_POLL_INTERVAL", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "OTP 轮询间隔(秒)", "help": "每隔多少秒查一次新邮件",
    },
    {
        "key": "EMAIL_SOURCE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "CLI 默认本地邮箱顺序", "help": "仅 CLI 未指定来源时按此顺序领取本地库存；WebUI 注册需明确选择本地池。历史收码连接独立保留，不受此列表控制",
    },
    {
        "key": "EMAIL_BUTLER_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Email Butler API 地址", "help": "v2 租约 API 根地址，例如 https://email-butler.leeseven.com/v2；历史固定连接会规范到 v2",
        "storage": "env",
    },
    {
        "key": "EMAIL_BUTLER_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Email Butler API Key", "help": "客户端需授权 openai；读取需要 leases.read/codes.read，导入长租需要 leases.create/leases.long_term，退租需要 leases.release；密钥加密保存",
        "storage": "env", "secret": True,
    },
    {
        "key": "EMAIL_BUTLER_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Email Butler 请求超时(秒)", "help": "单次 HTTP 请求超时，默认 20 秒",
    },
    {
        "key": "GPTMAIL_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "GPTMail API Key", "help": "GPTMail 历史邮箱的取码密钥",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare API 地址", "help": "历史 Cloudflare Worker 邮箱取件与封号信号的 API 根地址，例如 https://mail.example.com",
        "storage": "env",
    },
    {
        "key": "CLOUDFLARE_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare API Key", "help": "匿名可空；admin 模式填 ADMIN_PASSWORD；保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_SIGNAL_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 封号信号 Key", "help": "仅用于查询封号邮件信号，不返回邮件正文；建议使用独立 Key",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_SIGNAL_PATH", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 封号信号路径", "help": "默认 /signals/scan",
    },
    {
        "key": "CLOUDFLARE_AUTH_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 鉴权模式", "help": "none / bearer / x-api-key / x-admin-auth / query-key",
    },
    {
        "key": "CLOUDFLARE_CUSTOM_AUTH", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 全局密码", "help": "Worker PASSWORDS，注入 x-custom-auth；保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "CLOUDFLARE_PATH_MESSAGES", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Cloudflare 邮件路径", "help": "默认 /api/mails",
    },
    {
        "key": "CLOUDFLARE_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Cloudflare 请求超时(秒)", "help": "HTTP 请求超时，默认 20",
    },
    {
        "key": "OUTLOOK_FETCH_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Outlook取件模式", "help": "auto=远端优先，远端 402/DEPLOYMENT_DISABLED 自动切 Graph 直连；direct=只用 Microsoft Graph 直连；remote=只用远端服务",
    },
    {
        "key": "OUTLOOK_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Outlook 远端取件地址", "help": "OUTLOOK_FETCH_MODE=remote/auto 时使用的 mail.chatai.codes API 根地址；改为自建兼容服务时填写完整地址",
        "storage": "env",
    },
    {
        "key": "EMAIL_DOMAIN", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "转发域名(cloudflare_domain)", "help": "仅 cloudflare_domain 使用：Email Routing 的域名，如 mydomain.com；与 EMAIL_SOURCE=cloudflare 无关",
    },
    {
        "key": "QQ_EMAIL", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "QQ 邮箱地址", "help": "仅 cloudflare_domain：接收 Email Routing 转发的 QQ 邮箱，如 123456@qq.com",
    },
    {
        "key": "QQ_IMAP_PASSWORD", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "QQ 邮箱 IMAP 授权码", "help": "仅 cloudflare_domain：QQ IMAP 授权码，保存在 .env，不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "MAIL_NEST_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "MailNest API Key", "help": "MailNest 历史邮箱的取码密钥",
        "storage": "env", "secret": True,
    },
    {
        "key": "MAILCODE_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "MailCode API Key", "help": "读取历史 MailCode 订单所需的 API Key；服务地址固定为官网",
        "storage": "env", "secret": True, "external_url": "https://mailcode.bzb.qzz.io", "external_label": "打开官网",
    },
    {
        "key": "MAILCODE_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "MailCode 请求超时(秒)", "help": "单次 API 请求超时，默认 20 秒",
    },
    {
        "key": "XIGUA_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "西瓜 API 地址", "help": "默认 https://xigua.dasiqo.com",
    },
    {
        "key": "XIGUA_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "西瓜 API Key", "help": "西瓜控制台密钥，仅保存在 .env",
        "storage": "env", "secret": True, "external_url": "https://xigua.dasiqo.com", "external_label": "打开官网",
    },
    {
        "key": "XIGUA_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "西瓜请求超时(秒)", "help": "单次 API 请求超时，默认 20 秒",
    },
    {
        "key": "XIGUA_POLL_ATTEMPTS", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "西瓜取码轮询次数", "help": "最多读取原订单的次数；验证码至少连续确认两次",
    },
    {
        "key": "XIGUA_POLL_INTERVAL", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "西瓜取码间隔(秒)", "help": "轮询默认间隔 5 秒；受 OTP 总等待时间和阶段预算限制",
    },
    {
        "key": "REMAIL_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail API 地址", "help": "开放 API 根地址，默认 https://remail.aishop6.com",
        "storage": "env",
    },
    {
        "key": "REMAIL_API_KEY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail API Key", "help": "选择 remail 邮箱来源时必填；控制台生成的 API Key，只保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "REMAIL_PROJECT_ID", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Remail 项目 ID", "help": "用于 ChatGPT/OpenAI 验证码的项目 ID，默认 2；以平台项目列表为准",
        "editable": False,
    },
    {
        "key": "REMAIL_EMAIL_SUFFIX", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail 邮箱后缀", "help": "项目下单使用的邮箱后缀，默认 outlook.com",
        "editable": False,
    },
    {
        "key": "REMAIL_SERVICE_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail 服务模式", "help": "purchase 为可重复收件的长效购买；code 为短效接码，后续登录收码受服务有效期限制",
        "editable": False,
    },
    {
        "key": "REMAIL_SUPPLY_POLICY", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Remail 库存策略", "help": "public_only 只使用公开库存；private_first 优先使用自己的库存",
        "editable": False,
    },
    {
        "key": "REMAIL_ORDER_WAIT_SECONDS", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Remail 订单等待(秒)", "help": "订单未立即返回收件凭证时，等待订单详情补齐凭证的最长时间，默认 30 秒",
        "editable": False,
    },
    {
        "key": "REMAIL_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "Remail 请求超时(秒)", "help": "单次 HTTP 请求超时，默认 20 秒",
    },
    {
        "key": "CLOUDMAIL_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "CloudMail API 地址", "help": "Cloud Mail Worker/API 地址，例如 https://mail.example.com",
    },
    {
        "key": "CLOUDMAIL_AUTH_TOKEN", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "CloudMail Token", "help": "CloudMail/Cloud Mail API Authorization Token；保存在 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "ICLOUD_HME_API_BASE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "iCloud HME 服务地址", "help": "本机 icloud-hme sidecar 地址，默认 http://127.0.0.1:8081",
        "storage": "env",
    },
    {
        "key": "ICLOUD_HME_ACCOUNT_ID", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "iCloud 固定账号 ID", "help": "sidecar 中的固定账号 ID；留空自动发现并同步全部 active 账号",
        "storage": "env",
        "editable": False,
    },
    {
        "key": "ICLOUD_HME_API_TOKEN", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "iCloud HME API Token", "help": "本地服务启用鉴权时填写；仅监听 127.0.0.1 时可留空",
        "storage": "env", "secret": True,
    },
    {
        "key": "ICLOUD_HME_REQUEST_TIMEOUT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "iCloud 收件请求超时(秒)", "help": "历史邮箱通过固定收件连接拉信的单次请求超时，默认 35",
    },
    {
        "key": "ICLOUD_HME_SYNC_TTL", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "iCloud 同步缓存(秒)", "help": "别名池自动同步的缓存时长，默认 300；连接测试会强制同步",
        "editable": False,
    },
    {
        "key": "ICLOUD_HME_INBOX_MODE", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "隐藏邮箱收件模式", "help": "sidecar=iCloud IMAP；forward_imap=本机直接读取 Gmail；forward_butler=Oracle 接收 Gmail 并从 Email Butler PG 缓存取码",
    },
    {
        "key": "ICLOUD_HME_BUTLER_BRIDGE_ENABLED", "file": "email.py", "type": "bool", "group": "邮箱 / OTP",
        "label": "历史隐藏邮箱桥接 Butler", "help": "显式启用后，历史 icloud_hide 地址通过 Butler 严格取码和上报结果；保留原完整地址及归属，不申请新租约。启用前先导入历史身份并迁移收件 profile；回滚须同时恢复原 profile",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_SERVER", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "转发 IMAP 服务器", "help": "Gmail 填 imap.gmail.com",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_PORT", "file": "email.py", "type": "int", "group": "邮箱 / OTP",
        "label": "转发 IMAP 端口", "help": "SSL IMAP 默认 993",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_EMAIL", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "隐藏邮箱最终收件箱", "help": "实际接收隐藏邮箱邮件的最终 Gmail；允许 Apple 先转发到中转邮箱，Butler 严格核对最终投递证据",
        "storage": "env",
    },
    {
        "key": "ICLOUD_HME_FORWARD_IMAP_PASSWORD", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "Gmail IMAP 应用密码", "help": "forward_imap 模式用于本机直接读取 Gmail；请填写 Gmail 应用专用密码",
        "storage": "env", "secret": True,
    },
    {
        "key": "ICLOUD_HME_AUTO_CREATE", "file": "email.py", "type": "bool", "group": "邮箱 / OTP",
        "label": "库存为空自动创建", "help": "关闭时仅使用已同步别名；开启后池为空会向 Apple 申请一个新隐藏邮箱",
        "editable": False,
    },
    {
        "key": "ICLOUD_HME_CREATE_LABEL_PREFIX", "file": "email.py", "type": "str", "group": "邮箱 / OTP",
        "label": "新别名标签前缀", "help": "自动创建新隐藏邮箱时使用的标签前缀，默认 turb",
        "editable": False,
    },
]
