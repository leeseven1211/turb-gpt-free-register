# -*- coding: utf-8 -*-
"""
代理池配置

独立库存负责后台检查和补货；业务任务领取独立租约，按用途决定是否允许共享。

协议说明：
    - http:// / https://   HTTP(S) 代理
    - socks5://            SOCKS5（DNS 本地解析，可能泄漏）
    - socks5h://           SOCKS5（DNS 在代理端解析，推荐，避免 DNS-IP 错配）
"""
from config.env_loader import apply_env_overrides
from config.schema import schema_default
import random


# 所有注册及账号动作统一领取代理池租约；平台配置只影响后续领取。
PROXY_POOL_SOURCE = schema_default("PROXY_POOL_SOURCE")
PROXY_POOL_DEFAULT_COUNTRY = schema_default("PROXY_POOL_DEFAULT_COUNTRY")
# 手动来源的完整地址；入池时仍检测真实出口国家和健康状态。
# 推荐使用 socks5h://（DNS 在代理端解析），避免本地 DNS 与出口 IP 地区错配。
PROXY_POOL = schema_default("PROXY_POOL")
# 只决定已启用来源的额外备货国家，不改变注册或套餐查询目标。
PROXY_POOL_COUNTRIES = schema_default("PROXY_POOL_COUNTRIES")
# 独立代理池生命周期策略：任务只领取已检测库存，不在任务线程内提取或校验。
# MIN_READY 是每个活跃配置的空闲底数，领取后后台补足；占用与检查中不计入。
PROXY_POOL_MIN_READY = schema_default("PROXY_POOL_MIN_READY")
PROXY_POOL_MAX_SIZE = schema_default("PROXY_POOL_MAX_SIZE")
# 0 表示代理不足时持续等待；正数限制领取总等待时间，后台补货预算独立。
PROXY_POOL_WAIT_TIMEOUT = schema_default("PROXY_POOL_WAIT_TIMEOUT")
PROXY_POOL_MIN_TTL = schema_default("PROXY_POOL_MIN_TTL")
PROXY_POOL_CHECK_INTERVAL = schema_default("PROXY_POOL_CHECK_INTERVAL")
PROXY_POOL_MAX_IDLE = schema_default("PROXY_POOL_MAX_IDLE")
PROXY_POOL_WORKERS = schema_default("PROXY_POOL_WORKERS")
PROXY_POOL_ENGINE = schema_default("PROXY_POOL_ENGINE")
PROXY_POOL_BATCH_SIZE = schema_default("PROXY_POOL_BATCH_SIZE")
PROXY_POOL_LOW_WATERMARK = schema_default("PROXY_POOL_LOW_WATERMARK")
# 队列里尚未检查的线路剩余寿命低于该值时丢弃，下一次缺口再申请新批次。
PROXY_POOL_PENDING_MIN_REMAINING = schema_default("PROXY_POOL_PENDING_MIN_REMAINING")
PROXY_POOL_PREFLIGHT_MODE = schema_default("PROXY_POOL_PREFLIGHT_MODE")
# 注册代理除 ipinfo 连通性/国家外，再用当前注册驱动做目标预检。
PROXY_POOL_REGISTRATION_PREFLIGHT_ENABLED = schema_default("PROXY_POOL_REGISTRATION_PREFLIGHT_ENABLED")
# 开启目标预检时只检查这些国家；留空表示全部国家。
PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES = schema_default("PROXY_POOL_REGISTRATION_PREFLIGHT_COUNTRIES")

# 旧字段只用于迁移；新业务统一使用 PROXY_POOL_SOURCE，不再允许直连。
REGISTRATION_PROXY_MODE = schema_default("REGISTRATION_PROXY_MODE")

# 1024Proxy 白名单 API。完整 URL 加密保存在运行配置数据库，源码默认留空。
# 代理池预热/补货使用 URL 与下方固定的 region、time、num 参数；任务只领取库存，不在业务线程内提取。
# time 是供应商的粘性窗口参数，不承诺每次领取都是新会话或新 IP。
PROXY_1024_API_URL = schema_default("PROXY_1024_API_URL")
# 兼容旧默认国家；新业务由代理池的目标国家统一控制，禁止随机国家绕过检查。
PROXY_1024_REGION = schema_default("PROXY_1024_REGION")
PROXY_1024_PROTOCOL = schema_default("PROXY_1024_PROTOCOL")
PROXY_1024_SESSION_MINUTES = schema_default("PROXY_1024_SESSION_MINUTES")
# 兼容旧配置项；独立代理池使用固定供给参数，不能通过改变 time 推断新会话或新 IP。
# 是否复用线路由代理池租约生命周期与供应商实际行为决定。
PROXY_1024_ROTATE_SESSION_TIME = schema_default("PROXY_1024_ROTATE_SESSION_TIME")
PROXY_1024_API_TIMEOUT = schema_default("PROXY_1024_API_TIMEOUT")
PROXY_1024_MAX_ATTEMPTS = schema_default("PROXY_1024_MAX_ATTEMPTS")
# 后台补货轮次预算；锁等待、节流、请求和出口检测共用。
PROXY_1024_ACQUIRE_TIMEOUT = schema_default("PROXY_1024_ACQUIRE_TIMEOUT")
PROXY_1024_VALIDATE = schema_default("PROXY_1024_VALIDATE")
# 同一代理出口检测遇到超时/连接/SSL 瞬时错误时，先原地重试次数。
PROXY_1024_VALIDATE_ATTEMPTS = schema_default("PROXY_1024_VALIDATE_ATTEMPTS")
PROXY_1024_RECENT_TTL = schema_default("PROXY_1024_RECENT_TTL")
PROXY_1024_ACQUIRE_INTERVAL = schema_default("PROXY_1024_ACQUIRE_INTERVAL")
# 旧提取器兼容项；独立代理池始终通过 PostgreSQL 协调库存和租约。
PROXY_1024_PERSIST_LEASES = True

# 711Proxy 动态住宅按流量提取 API。完整 URL 含密钥，加密保存在运行配置数据库。
# 代理池按目标国家使用粘性会话，并关闭供应商提前换 IP。
PROXY_711_API_URL = schema_default("PROXY_711_API_URL")
PROXY_711_PROTOCOL = schema_default("PROXY_711_PROTOCOL")
PROXY_711_SESSION_MINUTES = schema_default("PROXY_711_SESSION_MINUTES")
PROXY_711_API_TIMEOUT = schema_default("PROXY_711_API_TIMEOUT")
PROXY_711_ACQUIRE_TIMEOUT = schema_default("PROXY_711_ACQUIRE_TIMEOUT")
PROXY_711_VALIDATE_ATTEMPTS = schema_default("PROXY_711_VALIDATE_ATTEMPTS")
PROXY_711_RECENT_TTL = schema_default("PROXY_711_RECENT_TTL")
PROXY_711_ACQUIRE_INTERVAL = schema_default("PROXY_711_ACQUIRE_INTERVAL")

# 注册浏览器遇到明确的代理瞬时错误时，释放当前租约并换一条线路重试。
# 这里只控制额外重试次数，不改变注册线程池并发数。
REGISTRATION_PROXY_RETRIES = schema_default("REGISTRATION_PROXY_RETRIES")
REGISTRATION_PROXY_RETRY_DELAY = schema_default("REGISTRATION_PROXY_RETRY_DELAY")
# 查活/刷新 AT 在申请线路阶段遇到代理平台租约碰撞时，最多额外换线重试。
ACCOUNT_ACTION_PROXY_RETRIES = schema_default("ACCOUNT_ACTION_PROXY_RETRIES")
ACCOUNT_ACTION_PROXY_RETRY_DELAY = schema_default("ACCOUNT_ACTION_PROXY_RETRY_DELAY")

# 旧版网络策略仅兼容读取；CLI 与 WebUI 的新领取都经过统一代理池。
PLAN_CHECK_PROXY_MODE = schema_default("PLAN_CHECK_PROXY_MODE")

# 旧版套餐查询专用代理仅保留历史值；新手动地址统一写入 PROXY_POOL。
# 代理可能包含账号密码，因此 WebUI 会把它加密保存到运行配置数据库。
PLAN_CHECK_PROXY = schema_default("PLAN_CHECK_PROXY")

# 代理池来源的查套餐允许共享已检测库存；注册与认证任务保持独占租约。
PLAN_CHECK_PROXY_ALLOW_REUSE = schema_default("PLAN_CHECK_PROXY_ALLOW_REUSE")
# 开启复用时，同一实际出口 IP 在租约有效期内允许建立的套餐查询租约数；包含首次租用。
PLAN_CHECK_PROXY_REUSE_LIMIT = schema_default("PLAN_CHECK_PROXY_REUSE_LIMIT")
# 独立查套餐遇到 AT 缺失、过期或 HTTP 401 时，按刷新 AT 配置自动恢复一次。
PLAN_CHECK_AUTO_REFRESH_AT_ENABLED = schema_default("PLAN_CHECK_AUTO_REFRESH_AT_ENABLED")
# 独立查套餐是否额外预检 Plus 的支付方式和应付金额；默认只查询套餐优惠。
PLAN_CHECK_PAYMENT_METHODS_ENABLED = schema_default("PLAN_CHECK_PAYMENT_METHODS_ENABLED")
# 独立账号查套餐按此顺序冻结国家；空列表保持旧的注册国家单次查询路径。
PLAN_CHECK_COUNTRIES = schema_default("PLAN_CHECK_COUNTRIES")
PLAN_CHECK_COUNTRY_WAIT_TIMEOUT = schema_default("PLAN_CHECK_COUNTRY_WAIT_TIMEOUT")

# 账号动作旧来源和固定地址仅兼容读取，实际来源由 PROXY_POOL_SOURCE 决定。
# 第三方邮箱、短信、CPA/Sub2、提链服务和本地控制接口不使用这里的代理，避免浪费流量。
ACCOUNT_ACTION_PROXY_MODE = schema_default("ACCOUNT_ACTION_PROXY_MODE")
ACCOUNT_ACTION_PROXY = schema_default("ACCOUNT_ACTION_PROXY")

# 兼容旧版 token_refresh 的 Roxy 登录兜底开关。它不影响普通 live_check；
# 普通查活是否允许使用 Roxy 由 config.account 的独立开关控制。
LIVE_CHECK_ROXY_FALLBACK_ENABLED = schema_default("LIVE_CHECK_ROXY_FALLBACK_ENABLED")

# 查套餐使用独立的短超时和有限重试，避免后台任务长时间卡住。
PLAN_CHECK_TIMEOUT = schema_default("PLAN_CHECK_TIMEOUT")
PLAN_CHECK_MAX_ATTEMPTS = schema_default("PLAN_CHECK_MAX_ATTEMPTS")
PLAN_CHECK_RETRY_DELAY = schema_default("PLAN_CHECK_RETRY_DELAY")

# 新注册账号的权益可能存在短暂同步延迟。首次查询失败，或返回 free 且暂未发现
# Plus 试用资格时，等待该秒数后再复查一次；设为 0 可关闭复查。
PLAN_CHECK_REGISTRATION_RECHECK_DELAY = schema_default("PLAN_CHECK_REGISTRATION_RECHECK_DELAY")

# 旧套餐队列配置仅为历史 .env 和模块调用方保留，不参与当前任务调度。
# 独立套餐任务使用 ACCOUNT_BATCH_WORKERS；复用注册会话的查询随注册任务同步执行。
PLAN_CHECK_WORKERS = schema_default("PLAN_CHECK_WORKERS")
PLAN_CHECK_QUEUE_LIMIT = schema_default("PLAN_CHECK_QUEUE_LIMIT")
PLAN_CHECK_MIN_INTERVAL = schema_default("PLAN_CHECK_MIN_INTERVAL")
PLAN_CHECK_JITTER = schema_default("PLAN_CHECK_JITTER")


def pick_proxy() -> str:
    """从代理池中随机抽取一个代理 URL；池为空时返回空串（即不使用代理）。"""
    return random.choice(PROXY_POOL) if PROXY_POOL else ""


# 兼容入口：默认每次进程启动随机选一个，作为本次注册全程的固定代理
PROXY = pick_proxy()

# ---- 统一运行配置覆盖 ----
apply_env_overrides(globals())
PROXY = pick_proxy()
