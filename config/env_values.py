"""环境配置键和旧值类型转换。"""
from __future__ import annotations

# 这些多行列表字段允许用空值显式覆盖为 []。
# 例如 WebUI 清空代理池后会写入 PROXY_POOL="" / PROXY_POOL="[]"，不能再回退到源码默认本地代理。
EXPLICIT_EMPTY_LIST_ENV_KEYS = {"PROXY_POOL"}

# 统一管理：env key -> 说明（.env.example 用）
SECRET_ENV_KEYS: dict[str, str] = {
    "WEBUI_AUTH_CODE": "WebUI 登录授权码",
    "WEBUI_SESSION_SECRET": "WebUI Session Cookie 签名密钥",
    "ROXY_API_TOKEN": "RoxyBrowser 本地 API Token",
    "PLAN_CHECK_PROXY": "套餐查询专用代理（可能包含认证信息）",
    "PROXY_1024_API_URL": "1024Proxy 白名单提取 API URL",
    "QQ_IMAP_PASSWORD": "QQ 邮箱 IMAP 授权码（不是 QQ 密码）",
    "GPTMAIL_API_KEY": "GPTMail API Key",
    "EMAIL_BUTLER_API_KEY": "Email Butler API Key",
    "CLOUDFLARE_API_KEY": "Cloudflare Worker 临时邮箱 API Key / ADMIN_PASSWORD",
    "CLOUDFLARE_SIGNAL_API_KEY": "Cloudflare 封号邮件只读信号 API Key",
    "CLOUDFLARE_CUSTOM_AUTH": "Cloudflare Worker 全局密码 x-custom-auth",
    "MAIL_NEST_API_KEY": "MailNest API Key",
    "REMAIL_API_KEY": "Remail API Key",
    "MAILCODE_API_KEY": "MailCode API Key",
    "XIGUA_API_KEY": "西瓜 API Key",
    "CLOUDMAIL_AUTH_TOKEN": "CloudMail Authorization Token",
    "ICLOUD_HME_API_TOKEN": "iCloud HME 本地服务 API Token（可选）",
    "ICLOUD_HME_FORWARD_IMAP_PASSWORD": "隐藏邮箱转发目标的 IMAP 应用专用密码",
    "CPA_MANAGEMENT_KEY": "CPA 管理接口密钥",
    "SUB2API_API_KEY": "sub2api 管理接口 API Key",
    "SUB2API_API_TOKEN": "sub2api 管理接口鉴权 Token（旧配置名，兼容）",
    "C2A_API_KEY": "C2A（ChatGPT2API）管理员 Key",
    "SALES_LIANDONG_TOKEN": "链动小铺商户 Token",
    "SMS_API_KEY": "接码平台 API Key（如 GrizzlySMS）",
    "L_ADMIN_AUTH_CODE": "本地 L 接码服务 ADMIN_AUTH_CODE",
    "H_ADMIN_AUTH_CODE": "本地 H 接码服务 ADMIN_AUTH_CODE",
}


def _coerce_env_value(raw: str, default, vtype: str | None = None):
    if vtype is None:
        if isinstance(default, bool):
            vtype = "bool"
        elif isinstance(default, int) and not isinstance(default, bool):
            vtype = "int"
        elif isinstance(default, float):
            vtype = "float"
        elif isinstance(default, (list, tuple)):
            vtype = "list_str_multiline"
        else:
            vtype = "str"
    if vtype == "bool":
        return str(raw).strip().lower() in ("true", "1", "yes", "on", "y")
    if vtype == "int":
        return int(str(raw).strip())
    if vtype == "float":
        return float(str(raw).strip())
    if vtype == "list_str_multiline":
        text = str(raw)
        # 兼容旧值：PROXY_POOL='["http://..."]'
        try:
            import ast
            val = ast.literal_eval(text)
            if isinstance(val, (list, tuple)):
                return [str(x).strip() for x in val if str(x).strip()]
        except Exception:
            pass
        return [line.strip() for line in text.splitlines() if line.strip()]
    return str(raw).strip()
