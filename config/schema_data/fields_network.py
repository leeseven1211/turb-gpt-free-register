"""浏览器地区画像、代理与套餐查询字段。"""

NETWORK_FIELDS = [
    # ---- 浏览器地区画像 ----
    {
        "key": "BROWSER_LOCALE_PROFILE", "file": "browser.py", "type": "str", "group": "浏览器画像",
        "label": "地区画像", "help": "仅用于 Python 协议模拟会话（BrowserSession）在 GeoIP 自动画像关闭或检测失败时的兜底地区；不影响 Roxy 指纹浏览器及 Rust/开源protocol-2 注册内核。可选 jp/cn/us/sg/vn，应尽量与代理出口地区一致",
    },

    {
        "key": "AUTO_BROWSER_LOCALE_FROM_IP", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "按出口IP自动画像", "help": "开启后每个 Python 协议模拟会话（BrowserSession）会用当前代理出口 IP 自动选择语言/时区；失败时回退到地区画像（不影响 Roxy 指纹浏览器及 Rust/开源protocol-2 注册内核）",
    },
    {
        "key": "IP_GEO_TIMEOUT", "file": "browser.py", "type": "float", "group": "浏览器画像",
        "label": "IP定位超时(秒)", "help": "出口 IP 地理信息接口的单次请求超时；接口失败会自动回退，不影响注册",
    },
    {
        "key": "BROWSER_DATA_SAVER_MODE", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "Roxy 本地浏览器省流量模式", "help": "注册核验并保存会话后使用轻量页面，跳过完整首页；需要浏览器设置 2FA 时恢复页面资源。登录认证期间只拦截可选资源和遥测，保留脚本、认证接口及 WebSocket",
    },
    {
        "key": "BROWSER_DATA_SAVER_AUTH_FLOWS", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "认证流程省流量范围", "help": "每行一个流程；默认 token_refresh、live_check、codex_oauth、account_action。注册流程始终跟随总开关",
    },
    {
        "key": "BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "省流量拦截类型", "help": "每行一种，默认 image、media；font 需单独验证页面稳定性；登录所需 script、stylesheet 自动放行；填 [] 可关闭类型拦截",
    },
    {
        "key": "BROWSER_DATA_SAVER_BLOCKED_URL_PATTERNS", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "省流量 URL 规则", "help": "每行一个 URL glob；内置规则仅含遥测/广告，旧配置中的登录脚本/样式拦截自动忽略；不要加入 session、sentinel 或注册接口；填 [] 可关闭 URL 规则",
    },
    {
        "key": "BROWSER_PUBLIC_ASSET_CACHE_MODE", "file": "browser.py", "type": "str", "group": "浏览器画像",
        "label": "公共静态资源缓存", "help": "off=关闭；observe=仅统计候选、不下载或回放；enabled=跨环境复用公开 JS/CSS。AT 刷新允许符合公共缓存响应规则的版本资源携带 Cookie，其他流程保持严格准入；认证接口和账号状态不缓存",
    },
    {
        "key": "BROWSER_PUBLIC_ASSET_CACHE_MAX_MB", "file": "browser.py", "type": "int", "group": "浏览器画像",
        "label": "公共静态缓存上限(MiB)", "help": "注册及账号认证流程共享的公共 JS/CSS 磁盘缓存上限，默认 256 MiB；达到上限后淘汰较少使用的资源",
    },

    # ---- 代理与网络 ----
    {
        "key": "BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS", "file": "browser.py", "type": "list_str_multiline", "group": "浏览器画像",
        "label": "省流量代理域名屏蔽", "help": "仅 Roxy 已领取线路的本机中继生效；连接供应商前拦截指定域名及子域名，默认 dl.google.com、gvt1.com；填 [] 关闭，不估算节省字节",
    },
    {
        "key": "BROWSER_TRAFFIC_DETAIL_LOG", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "资源流量明细日志", "help": "默认关闭；仅记录脱敏资源路径、类型和可观测字节，不保存请求头、正文或查询参数",
    },
    {
        "key": "BROWSER_TRAFFIC_DETAIL_MAX_ENTRIES", "file": "browser.py", "type": "int", "group": "浏览器画像",
        "label": "资源流量明细上限", "help": "每个浏览器任务保留并输出的资源明细上限，默认 2000",
    },
    {
        "key": "BROWSER_JS_COVERAGE_LOG", "file": "browser.py", "type": "bool", "group": "浏览器画像",
        "label": "JS 执行覆盖率", "help": "默认关闭；通过现有 Roxy CDP 连接采集各 target 的函数计数及代码范围，不读取源码、参数或返回值；未观察到执行不能证明脚本可安全拦截",
    },
    {
        "key": "BROWSER_JS_COVERAGE_MAX_ENTRIES", "file": "browser.py", "type": "int", "group": "浏览器画像",
        "label": "JS 覆盖率明细上限", "help": "每个浏览器任务的函数诊断记录上限，默认 1000；不支持 Profiler 时继续业务",
    },
    {
        "key": "PROXY_POOL_SOURCE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "代理来源", "help": "注册和账号动作统一从代理池领取；在此选择 1024Proxy、711Proxy 或手动地址。切换只影响后续领取，已发放租约保持到本轮结束",
    },
    {
        "key": "PROXY_POOL_DEFAULT_COUNTRY", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "默认国家", "help": "未指定国家的代理池请求及缺少历史国家的账号动作使用此国家；有历史国家的账号优先沿用，多国套餐查询按查询国家领取。新注册使用注册主链路的注册国家，手动地址也必须通过实际出口国家检测",
    },
    {
        "key": "REGISTRATION_PROXY_MODE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "注册代理来源", "help": "仅在新来源字段缺席时迁移旧 pool/1024 配置；新任务统一向代理池领取，不支持直连。",
    },
    {
        "key": "PROXY_1024_API_URL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "1024Proxy 供给 API", "help": "粘贴白名单 API 完整 URL；代理池按固定 region、time、num 参数补货，任务只领取已检测租约；time 不保证每次领取都是新会话或新 IP；仅保存到 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "PROXY_1024_PROTOCOL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "返回代理协议", "help": "通常填 http；也支持 https、socks5、socks5h，必须与 1024Proxy 生成接口时选择的协议一致",
    },
    {
        "key": "PROXY_1024_SESSION_MINUTES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "粘性时长(分钟)", "help": "默认 30，允许 1~120；延长时间本身不增加按 GB 套餐流量，作为预估的粘性会话窗口，实际可用期仍由供应商决定",
    },
    {
        "key": "PROXY_1024_API_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "API/检测超时(秒)", "help": "提取 API 和出口 IP 检测的单次超时，建议 10~20 秒",
    },
    {
        "key": "PROXY_1024_MAX_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "旧提取失败次数", "help": "仅用于供应商配置诊断的旧提取器；独立代理池每轮提取一次，由后台退避补货",
    },
    {
        "key": "PROXY_1024_ACQUIRE_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "后台补货预算(秒)", "help": "锁等待、节流、提取和出口检测共享的预算；在途网络请求受底层超时约束，任务领取等待另行设置",
    },
    {
        "key": "REGISTRATION_PROXY_RETRIES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "注册代理换线重试次数", "help": "注册与续跑关键请求的 HTTP 403 或明确传输故障共用这份换线额度，与供应商无关；保留原身份和已完成步骤，未知写入先恢复认证，不直接重发。",
    },
    {
        "key": "REGISTRATION_PROXY_RETRY_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "注册换线重试间隔(秒)", "help": "同一注册执行更换线路前的等待时间；新线路保持原国家并排除上一实际出口。",
    },
    {
        "key": "ACCOUNT_ACTION_PROXY_RETRIES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "查活/刷新 AT 换线次数", "help": "查活或刷新 AT 在申请代理阶段遇到重复租约时的额外换线次数；不重跑已提交的认证步骤",
    },
    {
        "key": "ACCOUNT_ACTION_PROXY_RETRY_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "查活/刷新 AT 换线间隔(秒)", "help": "查活或刷新 AT 申请新代理前等待的秒数，避免连续命中同一粘性代理窗口",
    },
    {
        "key": "PROXY_1024_VALIDATE", "file": "proxy.py", "type": "bool", "group": "代理与网络",
        "label": "旧提取出口检测", "help": "旧供应商诊断入口的检测开关；独立代理池始终检测候选及出口地区，仅向任务发放合格库存",
    },
    {
        "key": "PROXY_1024_VALIDATE_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "同端点检测次数", "help": "出口检测遇到超时、连接或 SSL 瞬时错误时，先重试同一代理；建议 2",
    },
    {
        "key": "PROXY_1024_RECENT_TTL", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "最近 IP 隔离(秒)", "help": "任务释放后多久内拒绝重复分配同一 IP；默认 1800，与 30 分钟粘性时间一致",
    },
    {
        "key": "PROXY_1024_ACQUIRE_INTERVAL", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "提取最小间隔(秒)", "help": "单个进程后台调用提取 API 的最小间隔，默认 0.6 秒，避免瞬间突发",
    },
    {
        "key": "PROXY_711_API_URL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "711Proxy 供给 API", "help": "粘贴动态住宅按流量套餐的提取 API 完整 URL；代理池固定使用粘性会话并关闭提前换 IP，按目标国家提取并检测；仅保存到 .env",
        "storage": "env", "secret": True,
    },
    {
        "key": "PROXY_711_PROTOCOL", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "返回代理协议", "help": "支持 http、socks5、socks5h；http 支持 HTTPS 目标访问，必须与 711Proxy 生成提取 API 时选择的协议一致",
    },
    {
        "key": "PROXY_711_SESSION_MINUTES", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "粘性时长(分钟)", "help": "默认 30，允许 1~180；代理池固定使用粘性会话并关闭提前换 IP，实际可用期仍由供应商决定",
    },
    {
        "key": "PROXY_711_API_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "API/检测超时(秒)", "help": "提取 API 和出口 IP 检测的单次超时，建议 10~20 秒",
    },
    {
        "key": "PROXY_711_ACQUIRE_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "后台补货预算(秒)", "help": "锁等待、节流、提取和出口检测共享的预算；在途网络请求受底层超时约束，任务领取等待另行设置",
    },
    {
        "key": "PROXY_711_VALIDATE_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "同端点检测次数", "help": "出口检测遇到超时、连接或 SSL 瞬时错误时，先重试同一代理；建议 2",
    },
    {
        "key": "PROXY_711_RECENT_TTL", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "最近 IP 隔离(秒)", "help": "任务释放后多久内拒绝重复分配同一 IP；默认 1800，与 30 分钟粘性时间一致",
    },
    {
        "key": "PROXY_711_ACQUIRE_INTERVAL", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "提取最小间隔(秒)", "help": "单个进程后台调用提取 API 的最小间隔，默认 0.6 秒，避免瞬间突发",
    },
    {
        "key": "PROXY_POOL", "file": "proxy.py", "type": "list_str_multiline", "group": "代理与网络",
        "label": "手动代理地址", "help": "每行一个完整代理 URL，支持 http、https、socks5、socks5h；地址进入代理池后统一检测国家和健康状态，列表为空时不能发放租约",
        "storage": "env", "secret": True,
    },
    {
        "key": "PROXY_POOL_COUNTRIES", "file": "proxy.py", "type": "list_str_multiline", "group": "代理与网络",
        "label": "代理池预热国家", "help": "已启用代理来源按此列表额外备货；支持换行、逗号或空格分隔 ISO 两位国家代码。留空不额外预热，不改变注册国家或独立查套餐国家；各国共享全池容量",
    },
    {
        "key": "PROXY_POOL_BATCH_SIZE", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "单次申请数量", "help": "producer 每次向供应商申请的候选数量；一次申请全部进入 pending 队列，用完再申请下一批",
    },
    {
        "key": "PROXY_POOL_LOW_WATERMARK", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "队列低水位", "help": "某国队列低于该数量且仍有缺口时，producer 才申请下一批",
    },
    {
        "key": "PROXY_POOL_PREFLIGHT_MODE", "file": "proxy.py", "type": "str", "group": "代理与网络",
        "label": "目标预检模式", "help": "light=wreq 轻量预检（默认）；rust=sentinel 原生预检（CPU 重）；off=只做 ipinfo",
    },
    {
        "key": "PROXY_POOL_MIN_READY", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "代理池最小可用库存", "help": "每个活跃来源/地区预留的空闲线路底数；设为 5 时，后台补足等待任务所需线路后仍以 5 条可立即领取的线路为目标。占用和提取中不计入可用库存；受供应商可用性和全池容量限制",
    },
    {
        "key": "PROXY_POOL_MAX_SIZE", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "代理池最大容量", "help": "全池提取、检测、可用、使用中及等待轮换的总容量上限；容量不足时优先回收无任务占用的等待轮换线路，冷却和历史状态不占容量",
    },
    {
        "key": "PROXY_POOL_WAIT_TIMEOUT", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "领取最长等待(秒)", "help": "默认 0：代理不足时持续等待补货或线路释放，可手动停止任务；设为正数时才在到期后返回等待超时",
    },
    {
        "key": "PROXY_POOL_MIN_TTL", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "领取最低剩余寿命(秒)", "help": "只有剩余寿命达到该值的库存才允许分配给任务",
    },
    {
        "key": "PROXY_POOL_MAX_IDLE", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "空闲库存回收时间(秒)", "help": "没有等待任务时，来源/地区 profile 长时间未使用后停止继续补充库存",
    },
    {
        "key": "PROXY_POOL_PENDING_MIN_REMAINING", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "队列最低剩余寿命(秒)", "help": "一次申请的线路在队列里等待时，剩余寿命低于该值就丢弃；下一次有缺口/worker 取用时再申请新一批",
    },
    {
        "key": "PROXY_POOL_WORKERS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "代理池后台 worker 数", "help": "单进程后台总预算；补货保留至少一半向上取整，复检最多一半向下取整。一个 worker 时交替处理；热加载后当前维护结束再调整",
        "restart": True,
    },
    {
        "key": "PLAN_CHECK_TIMEOUT", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐查询超时(秒)", "help": "查套餐的单次请求超时，建议 10-20 秒；独立于注册请求超时",
    },
    {
        "key": "PLAN_CHECK_MAX_ATTEMPTS", "file": "proxy.py", "type": "int", "group": "代理与网络",
        "label": "套餐查询最大尝试次数", "help": "查套餐遇到网络错误、429、5xx 等临时错误时的重试次数，建议 2 次",
    },
    {
        "key": "PLAN_CHECK_RETRY_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐查询重试间隔(秒)", "help": "查套餐的重试间隔，按尝试次数递增；服务端 Retry-After 优先",
    },
    {
        "key": "PLAN_CHECK_REGISTRATION_RECHECK_DELAY", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "新账号资格复查延迟(秒)", "help": "Python 协议注册首次查到 free 且无 Plus 优惠时延迟复查一次；Rust 注册在查套餐前等待该延迟后只查一次；0 表示不等待/关闭复查",
    },
    {
        "key": "PLAN_CHECK_MIN_INTERVAL", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐请求最小间隔(秒)", "help": "限制查套餐请求的启动频率，降低 429 风险",
    },
    {
        "key": "PLAN_CHECK_JITTER", "file": "proxy.py", "type": "float", "group": "代理与网络",
        "label": "套餐请求随机抖动(秒)", "help": "在查套餐请求的最小间隔上增加随机延迟，避免请求过于规律",
    },
]
