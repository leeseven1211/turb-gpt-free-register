"""Codex、集成和接码字段。"""

INTEGRATION_FIELDS = [
    # ---- Codex 配置 ----
    {
        "key": "CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "file": "codex.py", "type": "bool", "group": "Codex",
        "label": "授权后自动上传并启用 sub2api", "help": "新建 Codex OAuth 任务成功确认真实凭证后，自动上传并覆盖同账号、重置错误状态、开启调度；提交任务时固定开关，不主动扫描或发起重授权，不影响 Token 刷新后的同步设置",
    },
    {
        "key": "SUB2API_API_BASE", "file": "sub2api.py", "type": "str", "group": "Codex",
        "label": "sub2 API基址", "help": "sub2api 服务地址；用于 Codex OAuth 授权和凭证上传，例如 http://127.0.0.1:8080",
    },
    {
        "key": "SUB2API_API_KEY", "file": "sub2api.py", "type": "str", "group": "Codex",
        "label": "sub2 API Key", "help": "sub2api 管理接口 API Key；请求头使用 x-api-key；为空则不带鉴权头", "storage": "env", "secret": True,
    },
    {
        "key": "SUB2API_API_TIMEOUT", "file": "sub2api.py", "type": "int", "group": "Codex",
        "label": "sub2 超时", "help": "sub2api 请求超时秒数",
    },
    {
        "key": "C2A_API_BASE", "file": "c2a.py", "type": "str", "group": "C2A",
        "label": "C2A API 基址", "help": "ChatGPT2API/C2A 管理服务地址，例如 https://c2a.example.com。账号页同步按邮箱覆盖或新建账号，巡检按原管理 ID 更新既有账号。AT 更新前要求已关闭自动移除异常和限流账号。",
    },
    {
        "key": "C2A_API_KEY", "file": "c2a.py", "type": "str", "group": "C2A",
        "label": "C2A 管理员 Key", "help": "管理员 Key 保存在 .env（C2A_API_KEY）。首次配置、轮换或清除后，需重启该部署的 Worker 才会生效。", "storage": "env", "secret": True,
    },
    {
        "key": "C2A_API_TIMEOUT", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "C2A 超时", "help": "C2A 查询账号及更新 AT 的单次 HTTP 超时秒数。",
    },
    {
        "key": "C2A_MONITOR_ENABLED", "file": "c2a.py", "type": "bool", "group": "C2A",
        "label": "自动巡检 C2A 异常账号", "help": "发现 AT 已过期、失效或凭据异常的既有账号，修复后更新原账号。关闭时，已受理的修复继续处理。",
    },
    {
        "key": "C2A_MONITOR_INTERVAL_SECONDS", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "巡检间隔（秒）", "help": "两轮自动巡检的最短间隔，默认 300 秒。",
    },
    {
        "key": "C2A_MONITOR_COOLDOWN_SECONDS", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "失败重试冷却（秒）", "help": "同一修复失败后再次调度的最短间隔，默认 300 秒。",
    },
    {
        "key": "C2A_MONITOR_MAX_PER_CYCLE", "file": "c2a.py", "type": "int", "group": "C2A",
        "label": "每轮修复账号数上限", "help": "每轮最多调度 1–5000 个账号，默认 500。任务按已有并发限制执行。",
    },
    {"key": "SUB2API_UPLOAD_GROUP_IDS", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "目标分组 ID", "help": "新建账号或远端明确无分组时使用；已有远端分组保持不变。多个分组用逗号分隔，留空不指定；异常巡检范围在定时任务中单独配置"},
    {"key": "SUB2API_UPLOAD_PROXY_ID", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号代理 ID", "help": "填写 Sub2API 中的代理 ID；留空保留原代理"},
    {"key": "SUB2API_UPLOAD_CONCURRENCY", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "远端账号调度并发属性", "help": "这是上传到 Sub2API 账号的远端调度属性，不控制 Turb 本地上传 worker；本地上传上限在并发控制的 Sub2API 上传与同步中维护。正整数；留空保留已有账号配置，新账号采用后端默认值。"},
    {"key": "SUB2API_UPLOAD_PRIORITY", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号优先级", "help": "不小于 0 的整数；留空保留原配置"},
    {"key": "SUB2API_UPLOAD_LOAD_FACTOR", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号负载因子", "help": "大于 0 的整数；留空保留原配置"},
    {"key": "SUB2API_UPLOAD_MODELS", "file": "sub2api.py", "type": "str", "group": "Codex", "label": "上传账号允许模型", "help": "每行一个或逗号分隔；填写后更新模型映射，留空保留原映射"},
    {"key": "SUB2API_SYNC_RETRY_ENABLED", "file": "sub2api.py", "type": "bool", "group": "定时任务", "label": "自动补传 sub2api 凭据", "help": "默认关闭；同步失败后仅重传已保存凭据、清错并恢复调度，不重复登录"},
    {"key": "SUB2API_MONITOR_ENABLED", "file": "sub2api.py", "type": "bool", "group": "定时任务", "label": "自动巡检 sub2api 异常账号", "help": "默认关闭；发现所选分组的异常账号后直接进行 Codex 重授权，成功后同步回原远端账号；不会创建注册任务"},
    {"key": "SUB2API_MONITOR_GROUP_IDS", "file": "sub2api.py", "type": "str", "group": "定时任务", "label": "sub2api 巡检分组", "help": "留空扫描全部账号；可查询分组后选择，或填写多个逗号分隔的分组 ID。只影响异常扫描范围"},
    {"key": "SUB2API_MONITOR_INTERVAL_SECONDS", "file": "sub2api.py", "type": "int", "group": "定时任务", "label": "sub2api 巡检间隔（秒）", "help": "两轮检查的最短间隔，默认 300 秒"},
    {"key": "SUB2API_MONITOR_COOLDOWN_SECONDS", "file": "sub2api.py", "type": "int", "group": "定时任务", "label": "sub2api 修复冷却（秒）", "help": "同账号两次自动修复之间的最短间隔，默认 300 秒"},
    {"key": "SUB2API_MONITOR_MAX_PER_CYCLE", "file": "sub2api.py", "type": "int", "group": "定时任务", "label": "sub2api 每轮修复账号数", "help": "每轮最多调度的账号数量，默认 20"},
    # ---- 接码平台 ----
    # ---- Codex：基础 / CPA / sub2api 配置 ----
    {
        "key": "CODEX_AUTH_URL_SOURCE", "file": "codex.py", "type": "str", "group": "Codex",
        "label": "授权地址来源", "help": "cpa=CPA生成并上传CPA；sub2=sub2生成并上传sub2；local=本地PKCE",
    },
    {
        "key": "CPA_MANAGEMENT_URL", "file": "codex.py", "type": "str", "group": "Codex",
        "label": "CPA 管理地址", "help": "例如 http://localhost:8317/admin/oauth；程序会取 origin 调用 /v0/management/*",
    },
    {
        "key": "CPA_MANAGEMENT_KEY", "file": "codex.py", "type": "str", "group": "Codex",
        "label": "管理密钥", "help": "保存在 .env（CPA_MANAGEMENT_KEY），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "CPA_REQUEST_TIMEOUT", "file": "codex.py", "type": "int", "group": "Codex",
        "label": "CPA 超时(秒)", "help": "请求 CPA 管理接口的超时时间",
    },
    {
        "key": "CPA_CREDENTIAL_CONFIRM_TIMEOUT", "file": "codex.py", "type": "int", "group": "Codex",
        "label": "CPA 凭证确认等待(秒)", "help": "Callback 接收后等待 CPA 生成真实 auth JSON 的最长时间；超时则标记待确认。",
    },
    {
        "key": "CPA_SAVE_CALLBACK_RECEIPT", "file": "codex.py", "type": "bool", "group": "Codex",
        "label": "保存CPA回执", "help": "CPA/sub2 未返回完整授权文件时，在数据库单独保存 callback 回执，不作为可用凭证",
    },

    {
        "key": "CODEX_PHONE_ENABLED", "file": "codex.py", "type": "bool", "group": "接码平台",
        "label": "启用手机接码", "help": "默认开启；关闭后仍可启动 Codex OAuth，遇到手机号或手机短信验证时明确报错退出，不取号、不等短信。接码配置只在开启且实际需要手机验证时检查",
    },
    {
        "key": "SMS_PROVIDER", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "接码通道", "help": "grizzly / l / h；l 的接口约定见 README“本地 L 接码服务”，h 使用 H_API.md 定义的本地取号服务",
    },
    {
        "key": "SMS_COUNTRY", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "国家代码", "help": "传给接码平台的 country；GrizzlySMS 可用逗号填写有序备用列表（如 117,2,148），无号/超价时自动切换；H/L 通道填写单个国家",
    },
    {
        "key": "SMS_SERVICE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "服务/项目代码", "help": "GrizzlySMS/L 作为 service；H 通道作为 H_API.md 的 projectId",
    },
    {
        "key": "SMS_MAX_PRICE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "最高价格上限", "help": "这是允许购买的单号价格上限，不是固定成交价；留空表示不限，实际价格以平台返回为准",
    },
    {
        "key": "SMS_AUTO_SELECT_COUNTRY", "file": "codex.py", "type": "bool", "group": "接码平台",
        "label": "按成功率选国家", "help": "GrizzlySMS 每批次首次接码前，在价格上限内按短信成功率自动选国；同批次后续任务优先沿用",
    },
    {
        "key": "SMS_AUTO_COUNTRY_MIN_RATIO", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "成功率最低统计量", "help": "过滤成功率看似很高但统计量太少的国家；建议保持 25 或更高",
    },
    {
        "key": "SMS_MAX_RETRIES", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "换号重试次数", "help": "一个号收不到短信/被OpenAI拒时换下一个号，最多重试几次",
    },
    {
        "key": "SMS_CODE_WAIT", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "单号等短信上限(秒)", "help": "单个号码等待短信的硬上限；超时后后台取消，不再阻塞注册线程",
    },
    {
        "key": "CODEX_PHONE_TOTAL_TIMEOUT", "file": "codex.py", "type": "int", "group": "接码平台",
        "label": "手机验证总预算(秒)", "help": "整段手机验证的硬上限，包含取号、页面操作、等待短信和换号；建议 300",
    },
    {
        "key": "SMS_API_KEY", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "GrizzlySMS API密钥", "help": "GrizzlySMS 平台 API Key，保存在 .env（SMS_API_KEY），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "H_API_BASE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H API 地址", "help": "H 取号服务基础地址，例如 http://localhost:8788",
    },
    {
        "key": "H_ADMIN_AUTH_CODE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H 授权码", "help": "保存在 .env（H_ADMIN_AUTH_CODE），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "H_PHONE_PREFIX", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H 号码前缀", "help": "H 返回号码不含国家码时填写，例如美国 10 位本地号填 1；留空则不补",
    },
    {
        "key": "H_PHONE_ACQUIRE_MODE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "H 取号方式", "help": "reusable=优先复用历史可用号码；new=每次都取一个新号码",
    },
    {
        "key": "L_API_BASE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "L API 地址", "help": "L 取号服务基础地址，例如 http://localhost:8788",
    },
    {
        "key": "L_ADMIN_AUTH_CODE", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "L 授权码", "help": "保存在 .env（L_ADMIN_AUTH_CODE），不写回 config/*.py",
        "storage": "env", "secret": True,
    },
    {
        "key": "L_PHONE_PREFIX", "file": "codex.py", "type": "str", "group": "接码平台",
        "label": "L 号码前缀", "help": "L 返回号码不含国家码时填写，例如美国 10 位本地号填 1；留空则不补",
    },
]
