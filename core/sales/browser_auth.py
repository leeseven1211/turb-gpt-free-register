"""按用户点击读取本机 Chrome 的链动凭据，核验后交给配置草稿。"""
from __future__ import annotations

import json
import subprocess
import sys
from urllib.parse import urlsplit

from . import service, store
from .adapters import LiandongAdapter, _validate_base_url
from .errors import SalesError

TOKEN_ENV = "SALES_LIANDONG_TOKEN"
_MAX_TOKEN_LENGTH = 16384


def _origin(base_url: str) -> str:
    parts = urlsplit(_validate_base_url(base_url, "shop_url_invalid"))
    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    port = parts.port
    suffix = f":{port}" if port and (parts.scheme, port) not in {("https", 443), ("http", 80)} else ""
    return f"{parts.scheme}://{host}{suffix}"


def _chrome_script(origins: list[str]) -> str:
    # 先按完整站点筛选标签，再在页面内复核 origin，防止读取期间的页面跳转串站。
    javascript = """(() => {
      const allowed = ORIGINS;
      if (!allowed.includes(location.origin)) return JSON.stringify({origin:'',tokens:[]});
      const tokens = [];
      const add = value => {
        if (typeof value !== 'string') return;
        value = value.trim();
        if (value && value.length <= 16384 && !tokens.includes(value)) tokens.push(value);
      };
      for (const item of document.cookie.split(';')) {
        const part = item.trim();
        if (part.startsWith('merchant-token=')) {
          try { add(decodeURIComponent(part.slice('merchant-token='.length))); }
          catch (_) { add(part.slice('merchant-token='.length)); }
        }
      }
      for (const storage of [localStorage, sessionStorage]) {
        for (const key of ['auth-token', 'merchant-token']) {
          const raw = storage.getItem(key);
          if (!raw) continue;
          try {
            const parsed = JSON.parse(raw);
            if (typeof parsed === 'string') add(parsed);
            else if (parsed && typeof parsed === 'object') {
              add(parsed.token); add(parsed.value); add(parsed['merchant-token']);
            }
          } catch (_) { add(raw); }
        }
      }
      return JSON.stringify({origin:location.origin,tokens});
    })()""".replace("ORIGINS", json.dumps(origins, ensure_ascii=False))
    return f'''tell application id "com.google.Chrome"
if not running then return "[]"
set allowedOrigins to {{{", ".join(json.dumps(value, ensure_ascii=False) for value in origins)}}}
set foundItems to {{}}
repeat with currentWindow in windows
repeat with currentTab in tabs of currentWindow
set currentUrl to URL of currentTab
repeat with targetOrigin in allowedOrigins
if currentUrl is (targetOrigin as text) or currentUrl starts with ((targetOrigin as text) & "/") then
set resultText to execute currentTab javascript {json.dumps(javascript, ensure_ascii=False)}
set end of foundItems to resultText
exit repeat
end if
end repeat
end repeat
end repeat
set AppleScript's text item delimiters to ","
return "[" & (foundItems as text) & "]"
end tell'''


def read_chrome_tokens(origins: list[str]) -> list[dict]:
    """仅捕获目标站点的两个已知凭据字段；不记录命令输出或异常原文。"""
    if sys.platform != "darwin":
        raise SalesError("sales_browser_unsupported", "当前部署无法读取本机 Chrome，请手动填写商户 Token。", 400)
    try:
        result = subprocess.run(
            ["/usr/bin/osascript", "-"], input=_chrome_script(origins),
            capture_output=True, text=True, timeout=15,
        )
    except subprocess.TimeoutExpired:
        raise SalesError("sales_browser_timeout", "读取 Chrome 超时，请确认浏览器权限提示后重试。", 504) from None
    except OSError:
        raise SalesError("sales_browser_unavailable", "无法连接 Chrome，请在本机打开 Chrome 后重试。", 503) from None
    if result.returncode:
        detail = str(result.stderr or "").lower()
        if "-1743" in detail or "-10004" in detail or (
            "javascript" in detail and any(value in detail for value in ("turned off", "disabled", "禁止", "关闭", "不允许"))
        ):
            raise SalesError(
                "sales_browser_permission_denied",
                "请允许系统自动化控制 Chrome，并在 Chrome「查看 → 开发者」中开启「允许来自 Apple 事件的 JavaScript」。",
                403,
            )
        raise SalesError("sales_browser_unavailable", "Chrome 读取未完成，请确认浏览器已打开后重试。", 503)
    try:
        rows = json.loads(result.stdout)
        if not isinstance(rows, list) or any(
            not isinstance(row, dict) or not isinstance(row.get("origin"), str) or not isinstance(row.get("tokens"), list)
            for row in rows
        ):
            raise ValueError
    except (ValueError, TypeError):
        raise SalesError("sales_browser_response_invalid", "Chrome 返回内容无效，请刷新链动页面后重试。", 502) from None
    if not rows:
        raise SalesError("sales_browser_tab_missing", "请先在本机 Chrome 打开链动小铺商户页面并登录。", 400)
    return rows


def get_browser_token() -> dict:
    """凭据仅返回本次已授权请求，不写环境变量、店铺或配置。"""
    owner = service.require_executor()
    shops = [shop for shop in store.list_shops()
             if shop["owner_id"] == owner and shop["platform"] == "liandong" and shop["token_env"] == TOKEN_ENV]
    if not shops:
        shops = [{"name": "链动小铺", "base_url": "https://wzyp.cn", "external_shop_id": ""}]
    targets: dict[str, list[dict]] = {}
    for shop in shops:
        targets.setdefault(_origin(shop["base_url"]), []).append(shop)
    bound_ids = {str(shop["external_shop_id"]) for shop in shops if shop.get("external_shop_id")}
    # 不同站点的数字商户 ID 可能相同，不能据此共用从其中一个站点取得的凭据。
    if len(targets) > 1 or len(bound_ids) > 1:
        raise SalesError("sales_browser_multiple_accounts", "此 Token 配置关联了不同站点或商户，请为各店铺分别配置 Token 环境变量。", 409)
    rows = read_chrome_tokens(list(targets))
    seen = set()
    verified = {}
    last_error = None
    for row in rows:
        matching = targets.get(row["origin"])
        if not matching:
            continue
        shop = matching[0]
        for token in row["tokens"]:
            if not isinstance(token, str):
                continue
            token = token.strip()
            candidate = (row["origin"], token)
            if not token or len(token) > _MAX_TOKEN_LENGTH or any(ord(char) < 32 for char in token) or candidate in seen:
                continue
            if len(seen) >= 8:
                break
            seen.add(candidate)
            try:
                info = LiandongAdapter(shop, token=token).check()
                merchant_id = str(info.get("external_shop_id") or "")
                if not merchant_id:
                    raise SalesError("shop_response_invalid", "链动商户身份响应缺少 ID", 502)
                if bound_ids and merchant_id not in bound_ids:
                    raise SalesError("shop_identity_mismatch", "浏览器登录商户与已绑定店铺不一致，请登录对应商户后重试。", 409)
            except SalesError as error:
                last_error = error
                continue
            result = {"token": token, "merchant_id": merchant_id, "shop_name": shop["name"]}
            if bound_ids:
                return result
            verified[merchant_id] = result
    if len(verified) > 1:
        raise SalesError("sales_browser_multiple_accounts", "Chrome 中存在多个链动商户，请保留要使用的商户登录页面后重试。", 409)
    if verified:
        return next(iter(verified.values()))
    if last_error:
        raise last_error
    raise SalesError("sales_browser_token_missing", "链动页面未找到商户 Token，请先登录商户后台后重试。", 400)
