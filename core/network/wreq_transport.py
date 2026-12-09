# -*- coding: utf-8 -*-
"""基于 wreq 的统一协议 HTTP 传输层。

抹平 wreq 0.13.0 与传统 requests/Session 接口之间的差异，集中处理：
1. TLS / HTTP2 浏览器模拟档位（wreq.Emulation）解析与支持性校验；
2. 逐请求代理注入（含 socks5 -> socks5h / socks4 -> socks4a 归一化）；
3. params、data(form/body)、content、json、headers(None 删除头)、空写请求 Content-Length: 0；
4. 重定向策略、二元组超时、redirect history 与双向同步的标准 CookieJar；
5. wreq.exceptions.* 传输异常识别与稳定诊断码映射。
"""
from __future__ import annotations

import codecs
import copy
from datetime import datetime, timedelta, timezone
from email.message import Message
from http.cookiejar import Cookie, CookieJar, DefaultCookiePolicy
import json as _json
import re
from types import SimpleNamespace
from typing import Any, Mapping
from urllib.parse import urlencode
from urllib.request import Request as UrllibRequest

try:
    import wreq
    _HAS_WREQ = True
except ImportError:  # pragma: no cover - 仅当环境缺少 wreq 时触发
    wreq = None  # type: ignore[assignment]
    _HAS_WREQ = False


_DEFAULT_IMPERSONATE = "chrome152"
_DEFAULT_TIMEOUT = 30.0
_DEFAULT_MAX_REDIRECTS = 30

_ALIAS_PREFIXES = {
    "chrome": "Chrome",
    "chromium": "Chrome",
    "safari": "Safari",
    "ios_safari": "SafariIos",
    "safari_ios": "SafariIos",
    "firefox": "Firefox",
    "edge": "Edge",
    "opera": "Opera",
    "okhttp": "OkHttp",
}

_WREQ_TRANSPORT_EXCEPTION_NAMES = frozenset({
    "TimeoutError",
    "ConnectionError",
    "ConnectionResetError",
    "ProxyConnectionError",
    "TlsError",
    "BodyError",
    "DecodingError",
    "RequestError",
})

if _HAS_WREQ:
    # PyO3 导出的 wreq.exceptions.* 的 __module__ 为 'exceptions' 而非 'wreq.*'，
    # 必须基于真实类对象元组进行 isinstance 判断，不能依赖 __module__ 前缀。
    _WREQ_ALL_EXCEPTION_CLASSES = tuple(
        cls
        for _name in dir(wreq.exceptions)
        if not _name.startswith("_")
        and isinstance((cls := getattr(wreq.exceptions, _name)), type)
        and issubclass(cls, BaseException)
    )
    _WREQ_TRANSPORT_EXCEPTION_CLASSES = tuple(
        getattr(wreq.exceptions, _name)
        for _name in _WREQ_TRANSPORT_EXCEPTION_NAMES
        if hasattr(wreq.exceptions, _name)
    )
    _WREQ_PROXY_EXCEPTION_CLASSES = (
        (wreq.exceptions.ProxyConnectionError,)
        if hasattr(wreq.exceptions, "ProxyConnectionError")
        else ()
    )
else:  # pragma: no cover
    _WREQ_ALL_EXCEPTION_CLASSES = ()
    _WREQ_TRANSPORT_EXCEPTION_CLASSES = ()
    _WREQ_PROXY_EXCEPTION_CLASSES = ()


def _raw_emulation_members() -> dict[str, Any]:
    """返回 wreq.Emulation 枚举名 -> 枚举值映射。"""
    if not _HAS_WREQ:
        return {}
    members: dict[str, Any] = {}
    for name in dir(wreq.Emulation):
        if name and name[0].isupper():
            members[name] = getattr(wreq.Emulation, name)
    return members


def _canonical_impersonate_name(enum_name: str) -> str:
    """将 wreq 枚举名（如 Chrome152 / SafariIos18_0）转换为小写契约名。"""
    if enum_name.startswith("SafariIos"):
        return "ios_safari" + enum_name[len("SafariIos"):]
    return enum_name.lower()


def _match_exact_emulation(value: str | None) -> tuple[Any, str] | None:
    """精确匹配（不回退）一个 wreq.Emulation 档位，未命中返回 None。"""
    if not _HAS_WREQ:
        return None
    raw = str(value or "").strip()
    if not raw:
        return None
    cleaned = raw.removeprefix("Profile.").removeprefix("Emulation.")
    members = _raw_emulation_members()
    by_lower = {name.lower(): (enum_val, _canonical_impersonate_name(name)) for name, enum_val in members.items()}

    if cleaned in members:
        return members[cleaned], _canonical_impersonate_name(cleaned)
    if cleaned.lower() == "chrome":
        for candidate in ("Chrome152", "Chrome154", "Chrome149", "Chrome146"):
            if candidate in members:
                return members[candidate], _canonical_impersonate_name(candidate)
    if cleaned.lower() in by_lower:
        return by_lower[cleaned.lower()]

    match = re.fullmatch(r"([a-z_]+?)[-_]?(\d+)(?:[._](\d+))?([a-z])?", cleaned.lower())
    if match:
        family, major, minor, suffix = match.groups()
        prefix = _ALIAS_PREFIXES.get(family, family.title())
        candidates = []
        if minor is not None:
            candidates.append(f"{prefix}{major}_{minor}".lower())
        if suffix is not None:
            candidates.append(f"{prefix}{major}{suffix}".lower())
        candidates.append(f"{prefix}{major}".lower())
        for cand in candidates:
            if cand in by_lower:
                return by_lower[cand]
    return None


def supported_impersonate_names() -> set[str]:
    """返回当前 wreq 运行时精确支持的小写 TLS 画像集合。"""
    members = _raw_emulation_members()
    names = {_canonical_impersonate_name(name) for name in members}
    if any(name.startswith("Chrome") for name in members):
        names.add("chrome")
    return names


def is_impersonate_supported(value: str | None) -> bool:
    """判断给定 TLS 画像能否在当前 wreq 中精确构造（不做版本降级）。"""
    if not _HAS_WREQ:
        return True
    return _match_exact_emulation(value) is not None


def resolve_wreq_emulation(value: str | None = None) -> tuple[Any, str]:
    """把配置/设备画像中的 TLS 名称解析为 wreq.Emulation 枚举及规范小写名。"""
    configured = str(value or _DEFAULT_IMPERSONATE).strip() or _DEFAULT_IMPERSONATE
    if not _HAS_WREQ:
        return None, configured.lower()

    exact = _match_exact_emulation(configured)
    if exact is not None:
        return exact

    members = _raw_emulation_members()
    lower = configured.lower()
    if lower.startswith("chrome"):
        chrome_members = [
            (int(m.group(1)), name, val)
            for name, val in members.items()
            if (m := re.fullmatch(r"Chrome(\d+)", name))
        ]
        if chrome_members:
            _, best_name, best_val = max(chrome_members, key=lambda item: item[0])
            return best_val, _canonical_impersonate_name(best_name)

    default_exact = _match_exact_emulation(_DEFAULT_IMPERSONATE)
    if default_exact is not None:
        return default_exact
    raise ValueError(f"当前 wreq 运行时不识别 TLS 画像: {configured}")


def resolve_impersonate_name(value: str | None = None) -> str:
    """返回当前 wreq 解析后的规范 TLS 画像名。"""
    _, resolved_name = resolve_wreq_emulation(value)
    return resolved_name


def is_wreq_exception(exc: BaseException | None) -> bool:
    """判断异常是否来自 wreq 模块。"""
    return bool(exc is not None and _WREQ_ALL_EXCEPTION_CLASSES and isinstance(exc, _WREQ_ALL_EXCEPTION_CLASSES))


def is_wreq_proxy_error(exc: BaseException | None) -> bool:
    """判断异常是否为 wreq 代理隧道/代理连接失败。"""
    return bool(exc is not None and _WREQ_PROXY_EXCEPTION_CLASSES and isinstance(exc, _WREQ_PROXY_EXCEPTION_CLASSES))


def is_wreq_transport_error(exc: BaseException | None) -> bool:
    """判断异常是否为 wreq 网络/TLS/代理/响应体传输异常。"""
    return bool(exc is not None and _WREQ_TRANSPORT_EXCEPTION_CLASSES and isinstance(exc, _WREQ_TRANSPORT_EXCEPTION_CLASSES))


def synthetic_curl_code(exc: BaseException | None) -> int | None:
    """为诊断与恢复策略提供兼容旧 curl 错误码体系的稳定整型分类码。

    注意：wreq.exceptions.* 全部直接继承 Exception，既不是 builtin TimeoutError /
    ConnectionError 子类，也不带 .code 属性。这里按真实异常类型与错误特征词
    映射到项目统一诊断目录，避免出现“未分类”的传输错误。
    """
    if exc is None:
        return None
    existing = getattr(exc, "code", None)
    if isinstance(existing, int) and not isinstance(existing, bool) and 1 <= int(existing) <= 999:
        return int(existing)
    if not is_wreq_exception(exc):
        return None

    name = type(exc).__name__
    msg = str(exc).lower()

    if name == "TimeoutError":
        return 28
    if name == "ProxyConnectionError":
        if any(marker in msg for marker in ("resolve", "dns", "lookup", "getaddrinfo", "nodename nor servname")):
            return 5
        return 97
    if name == "TlsError":
        if any(marker in msg for marker in (
            "certificate", "cert", "verify", "unknown issuer", "self signed", "self-signed", "expired",
        )):
            return 60
        return 35
    if name == "ConnectionResetError":
        return 56
    if name in ("BodyError", "DecodingError"):
        return 18
    if name == "ConnectionError":
        if any(marker in msg for marker in ("proxy", "tunnel", "socks")):
            return 97
        if any(marker in msg for marker in ("resolve", "dns", "lookup", "getaddrinfo", "nodename nor servname")):
            return 6
        if any(marker in msg for marker in ("reset", "broken pipe", "unexpected eof", "aborted")):
            return 56
        return 7
    if name == "RequestError":
        if any(marker in msg for marker in ("timed out", "timeout")):
            return 28
        if any(marker in msg for marker in ("certificate", "cert", "verify")):
            return 60
        if any(marker in msg for marker in ("tls", "ssl", "handshake")):
            return 35
        if any(marker in msg for marker in ("proxy", "tunnel", "socks")):
            return 97
        if any(marker in msg for marker in ("resolve", "dns", "lookup", "getaddrinfo", "nodename nor servname")):
            return 6
        if any(marker in msg for marker in ("connect", "refused")):
            return 7
        return 56
    return None


def _attach_synthetic_code(exc: BaseException) -> None:
    """在重抛 wreq 传输异常前补充兼容诊断 .code 属性。"""
    if not is_wreq_transport_error(exc):
        return
    if getattr(exc, "code", None) is not None:
        return
    code = synthetic_curl_code(exc)
    if code is not None:
        try:
            setattr(exc, "code", code)
        except Exception:
            pass


def _normalize_proxy_url(proxy: str | None) -> str | None:
    """SOCKS 代理统一走远端 DNS 解析，避免本地泄露或解析失败。"""
    raw = str(proxy or "").strip()
    if not raw:
        return None
    if raw.startswith("socks5://"):
        return "socks5h://" + raw[len("socks5://"):]
    if raw.startswith("socks4://"):
        return "socks4a://" + raw[len("socks4://"):]
    return raw


def _append_query_params(url: str, params: Any) -> str:
    """wreq 会忽略 params= 关键字参数，需显式编码并拼接到 URL。"""
    if not params:
        return url
    items = params.items() if hasattr(params, "items") else params
    pairs: list[tuple[str, str]] = []
    for k, v in items:
        if isinstance(v, (list, tuple)):
            for item in v:
                pairs.append((str(k), "" if item is None else str(item)))
        elif v is not None:
            pairs.append((str(k), str(v)))
    if not pairs:
        return url
    qs = urlencode(pairs)
    return f"{url}{'&' if '?' in url else '?'}{qs}"


class _HeaderMessageAdapter:
    """供 http.cookiejar.CookieJar.extract_cookies 使用的最小响应适配器。"""

    def __init__(self, set_cookie_headers: list[str]):
        msg = Message()
        for value in set_cookie_headers:
            msg.add_header("Set-Cookie", value)
        self._msg = msg

    def info(self) -> Message:
        return self._msg


class _SyncedCookieJar(CookieJar):
    """标准 Python CookieJar，并与 wreq 原生 Jar 双向保持一致。

    说明：wreq 原生 Jar 的 host-only Cookie 将 domain 暴露为 None；而系统里
    cookie 持久化/恢复/domain header 构造均要求保留准确域名与 domain_specified。
    """

    def __init__(self, owner: "WreqHttpSession | None" = None):
        super().__init__(
            policy=DefaultCookiePolicy(strict_ns_domain=DefaultCookiePolicy.DomainStrictNonDomain)
        )
        self._owner = owner
        self._suppress_native_sync = False

    def _native_jar(self):
        return self._owner._native_jar() if self._owner is not None else None

    def _push_to_native(self, cookie: Cookie) -> None:
        if not _HAS_WREQ or self._suppress_native_sync:
            return
        native_jar = self._native_jar()
        if native_jar is None:
            return
        domain_raw = str(getattr(cookie, "domain", "") or "").strip().lower()
        clean_host = domain_raw.lstrip(".") or "chatgpt.com"
        host_only = not bool(getattr(cookie, "domain_specified", bool(domain_raw)))
        wreq_domain = None if host_only else clean_host
        path = str(getattr(cookie, "path", "/") or "/")
        expires = getattr(cookie, "expires", None)
        wreq_expires = None
        if isinstance(expires, (int, float)) and not isinstance(expires, bool):
            try:
                wreq_expires = datetime.fromtimestamp(float(expires), tz=timezone.utc)
            except (OverflowError, OSError, ValueError):
                wreq_expires = None
        scheme = "https" if bool(getattr(cookie, "secure", False)) else "http"
        target_url = f"{scheme}://{clean_host}{path if path.startswith('/') else '/' + path}"
        try:
            native_jar.add(
                wreq.Cookie(
                    name=str(cookie.name),
                    value="" if cookie.value is None else str(cookie.value),
                    domain=wreq_domain,
                    path=path,
                    secure=bool(getattr(cookie, "secure", False)),
                    expires=wreq_expires,
                ),
                target_url,
            )
        except Exception:
            pass

    def set_cookie(self, cookie: Cookie) -> None:
        super().set_cookie(cookie)
        self._push_to_native(cookie)

    def clear(self, domain: str | None = None, path: str | None = None, name: str | None = None) -> None:
        super().clear(domain=domain, path=path, name=name)
        # 响应删除已由原生客户端处理，镜像期间不能清空其他域的登录 Cookie。
        if self._suppress_native_sync:
            return
        native_jar = self._native_jar()
        if native_jar is None:
            return
        try:
            native_jar.clear()
        except Exception:
            return
        if domain is not None or path is not None or name is not None:
            for item in list(self):
                self._push_to_native(item)

    def sync_all_to_native(self) -> None:
        native_jar = self._native_jar()
        if native_jar is None:
            return
        try:
            native_jar.clear()
        except Exception:
            pass
        for item in list(self):
            self._push_to_native(item)


class WreqCookies:
    """兼容 requests / curl_cffi Cookies 语义的 Cookie 容器。"""

    def __init__(self, owner: "WreqHttpSession | None" = None, *, jar: _SyncedCookieJar | None = None):
        self._owner = owner
        self._jar = jar if jar is not None else _SyncedCookieJar(owner)

    @property
    def jar(self) -> _SyncedCookieJar:
        return self._jar

    def set(
        self,
        name: str,
        value: str | None,
        domain: str = "",
        path: str = "/",
        secure: bool = False,
        expires: int | float | None = None,
        **_kwargs,
    ) -> None:
        if value is None:
            # 对齐 requests 语义：value=None 表示删除
            for item in list(self._jar):
                if item.name == str(name) and (not domain or item.domain.lstrip(".") == domain.lstrip(".")):
                    self._jar.clear(item.domain, item.path, item.name)
            return
        raw_domain = str(domain or "").strip().lower()
        domain_specified = bool(raw_domain)
        norm_domain = raw_domain if raw_domain else "chatgpt.com"
        expiry_int = int(expires) if isinstance(expires, (int, float)) and not isinstance(expires, bool) else None
        cookie = Cookie(
            version=0,
            name=str(name),
            value=str(value),
            port=None,
            port_specified=False,
            domain=norm_domain,
            domain_specified=domain_specified,
            domain_initial_dot=domain_specified and raw_domain.startswith("."),
            path=str(path or "/"),
            path_specified=True,
            secure=bool(secure),
            expires=expiry_int,
            discard=expiry_int is None,
            comment=None,
            comment_url=None,
            rest={},
            rfc2109=False,
        )
        self._jar.set_cookie(cookie)

    def _matching_cookies(self, domain: str | None = None, path: str | None = None) -> list[Cookie]:
        wanted_domain = domain.lower().lstrip(".") if domain else None
        out: list[Cookie] = []
        for item in self._jar:
            if wanted_domain and item.domain.lower().lstrip(".") != wanted_domain:
                continue
            if path and item.path != path:
                continue
            out.append(item)
        return out

    def get(self, name: str, default: Any = None, domain: str | None = None, path: str | None = None) -> Any:
        for item in self._matching_cookies(domain=domain, path=path):
            if item.name == str(name):
                return item.value
        return default

    def get_dict(self, domain: str | None = None, path: str | None = None) -> dict[str, str]:
        return {item.name: str(item.value or "") for item in self._matching_cookies(domain=domain, path=path)}

    def keys(self) -> list[str]:
        return [item.name for item in self._jar]

    def values(self) -> list[str]:
        return [str(item.value or "") for item in self._jar]

    def items(self) -> list[tuple[str, str]]:
        return [(item.name, str(item.value or "")) for item in self._jar]

    def update(self, other: Any) -> None:
        if isinstance(other, CookieJar):
            for item in other:
                self._jar.set_cookie(copy.copy(item))
        elif hasattr(other, "jar") and isinstance(other.jar, CookieJar):
            for item in other.jar:
                self._jar.set_cookie(copy.copy(item))
        elif hasattr(other, "items"):
            for k, v in other.items():
                self.set(str(k), "" if v is None else str(v))

    def copy(self) -> "WreqCookies":
        cloned = WreqCookies(owner=None)
        for item in self._jar:
            cloned._jar.set_cookie(copy.copy(item))
        return cloned

    def clear(self, domain: str | None = None, path: str | None = None, name: str | None = None) -> None:
        self._jar.clear(domain=domain, path=path, name=name)

    def __iter__(self):
        return iter(self.keys())

    def __len__(self) -> int:
        return len(self._jar)

    def __contains__(self, name: object) -> bool:
        target = str(name)
        return any(item.name == target for item in self._jar)

    def __getitem__(self, name: str) -> str:
        sentinel = object()
        val = self.get(name, sentinel)
        if val is sentinel:
            raise KeyError(name)
        return val

    def __setitem__(self, name: str, value: str) -> None:
        self.set(name, value)

    def __delitem__(self, name: str) -> None:
        target = str(name)
        found = False
        for item in list(self._jar):
            if item.name == target:
                self._jar.clear(item.domain, item.path, item.name)
                found = True
        if not found:
            raise KeyError(name)

    def __repr__(self) -> str:
        return f"<WreqCookies {self.get_dict()!r}>"


class WreqHeaders(Mapping[str, str]):
    """大小写不敏感的响应头视图，对齐 requests / curl_cffi 字典与多值接口。"""

    __slots__ = ("_raw", "_pairs_cache")

    def __init__(self, raw_headers: Any):
        self._raw = raw_headers
        self._pairs_cache: list[tuple[str, str]] | None = None

    @staticmethod
    def _decode(val: Any) -> str:
        if val is None:
            return ""
        if isinstance(val, (bytes, bytearray, memoryview)):
            return bytes(val).decode("utf-8", "replace")
        return str(val)

    def _pairs(self) -> list[tuple[str, str]]:
        if self._pairs_cache is not None:
            return self._pairs_cache
        pairs: list[tuple[str, str]] = []
        raw = self._raw
        if raw is not None:
            try:
                for item in list(raw):
                    if isinstance(item, tuple) and len(item) == 2:
                        pairs.append((self._decode(item[0]), self._decode(item[1])))
            except Exception:
                pairs = []
        self._pairs_cache = pairs
        return pairs

    def get(self, key: str, default: Any = None) -> Any:
        target = str(key).lower()
        for k, v in self._pairs():
            if k.lower() == target:
                return v
        return default

    def get_list(self, key: str, default: list[str] | None = None) -> list[str]:
        if self._raw is not None and hasattr(self._raw, "get_all"):
            try:
                vals = [self._decode(v) for v in self._raw.get_all(str(key))]
                if vals:
                    return vals
            except Exception:
                pass
        target = str(key).lower()
        matched = [v for k, v in self._pairs() if k.lower() == target]
        if matched:
            return matched
        return list(default) if default is not None else []

    getlist = get_list

    def items(self) -> list[tuple[str, str]]:
        return list(self._pairs())

    def keys(self) -> list[str]:
        return [k for k, _ in self._pairs()]

    def values(self) -> list[str]:
        return [v for _, v in self._pairs()]

    def to_dict(self) -> dict[str, str]:
        return {k: v for k, v in self._pairs()}

    def __getitem__(self, key: str) -> str:
        sentinel = object()
        val = self.get(key, sentinel)
        if val is sentinel:
            raise KeyError(key)
        return val

    def __contains__(self, key: object) -> bool:
        return self.get(str(key), None) is not None

    def __iter__(self):
        return iter(self.keys())

    def __len__(self) -> int:
        return len(self._pairs())

    def __repr__(self) -> str:
        return f"<WreqHeaders {self.to_dict()!r}>"


class _WreqHistoryHop:
    """封装 wreq redirect history 单跳记录，兼容 curl_cffi / requests history 接口。"""

    def __init__(self, hop: Any, method: str):
        self.status_code = int(getattr(hop, "status", 0) or 0)
        self.url = str(getattr(hop, "previous", None) or getattr(hop, "url", "") or "")
        self.next_url = str(getattr(hop, "url", "") or "")
        self.headers = WreqHeaders(getattr(hop, "headers", None))
        self.request = SimpleNamespace(method=str(method or "GET").upper())


class WreqHttpResponse:
    """wreq 响应适配器，提供与 requests/curl_cffi 一致的只读接口与流量计数。"""

    def __init__(self, raw: Any, *, method: str = "GET", upload_size: int = 0, stream: bool = False):
        self._raw = raw
        self._method = str(method or "GET").upper()
        self._upload_size = int(max(0, upload_size))
        self._stream = bool(stream)
        self._headers: WreqHeaders | None = None
        self._content_cache: bytes | None = None
        self._history_cache: list[_WreqHistoryHop] | None = None
        self.infos: dict[Any, float] = {}

    @property
    def status_code(self) -> int:
        status = getattr(self._raw, "status", None)
        if status is None:
            return 0
        try:
            return int(status.as_int())
        except Exception:
            try:
                return int(str(status).split()[0])
            except Exception:
                return 0

    @property
    def content(self) -> bytes:
        if self._content_cache is not None:
            return self._content_cache
        raw_bytes = self._raw.bytes()
        data = bytes(raw_bytes) if raw_bytes is not None else b""
        if not self._stream:
            self._content_cache = data
        return data

    @property
    def text(self) -> str:
        if self._content_cache is not None:
            return self._content_cache.decode("utf-8", "replace")
        try:
            return self._raw.text() or ""
        except Exception:
            return self.content.decode("utf-8", "replace")

    def json(self, **kwargs) -> Any:
        return _json.loads(self.text, **kwargs)

    @property
    def headers(self) -> WreqHeaders:
        if self._headers is None:
            self._headers = WreqHeaders(getattr(self._raw, "headers", None))
        return self._headers

    @property
    def cookies(self) -> list[Any]:
        return list(getattr(self._raw, "cookies", None) or [])

    @property
    def url(self) -> str:
        return str(getattr(self._raw, "url", "") or "")

    @property
    def ok(self) -> bool:
        return self.status_code < 400

    @property
    def history(self) -> list[_WreqHistoryHop]:
        if self._history_cache is None:
            raw_hist = getattr(self._raw, "history", None) or []
            self._history_cache = [_WreqHistoryHop(hop, self._method) for hop in raw_hist]
        return self._history_cache

    @property
    def redirect_count(self) -> int:
        return len(self.history)

    @property
    def upload_size(self) -> int:
        return self._upload_size

    @property
    def download_size(self) -> int | None:
        # wreq 在开启 gzip/br 解压时会剥离压缩前 Content-Length（raw.content_length 为 None），
        # 为遵守“不得把解压后长度冒充传输字节”的契约，此时返回 None。
        raw_cl = getattr(self._raw, "content_length", None)
        if isinstance(raw_cl, int) and not isinstance(raw_cl, bool) and raw_cl >= 0:
            return int(raw_cl)
        return None

    @property
    def encoding(self) -> str:
        return "utf-8"

    @property
    def reason(self) -> str:
        try:
            text = str(self._raw.status)
            return text.split(" ", 1)[1] if " " in text else ""
        except Exception:
            return ""

    def iter_content(self, chunk_size: int = 8192):
        if self._content_cache is not None:
            data = self._content_cache
            for offset in range(0, len(data), max(1, int(chunk_size))):
                yield data[offset:offset + max(1, int(chunk_size))]
            return
        stream_fn = getattr(self._raw, "stream", None)
        if callable(stream_fn):
            for chunk in stream_fn():
                yield bytes(chunk)
            return
        yield self.content

    def iter_lines(self, chunk_size: int = 512, decode_unicode: bool = False, delimiter=None):
        """按行增量读取响应，保留跨分块的文本、UTF-8 字符与 CRLF 边界。"""
        decoder = codecs.getincrementaldecoder(self.encoding)(errors="replace") if decode_unicode else None
        empty = "" if decode_unicode else b""
        pending = empty
        line_endings = ("\n", "\r") if decode_unicode else (b"\n", b"\r")

        def split_lines(chunk, *, final=False):
            nonlocal pending
            data = pending + chunk
            pending = empty
            if delimiter is not None:
                if not data:
                    return
                lines = data.split(delimiter)
                if lines[-1]:
                    pending = lines.pop()
                yield from lines
                if final and pending:
                    yield pending
                    pending = empty
                return
            lines = data.splitlines(keepends=True)
            for index, line in enumerate(lines):
                if not final and index == len(lines) - 1 and (
                    line.endswith(line_endings[1]) or not line.endswith(line_endings)
                ):
                    # 尾部 CR 可能是下一分块 CRLF 的前半段，需等待下一个字节。
                    pending = line
                else:
                    yield line.rstrip("\r\n" if decode_unicode else b"\r\n")

        for chunk in self.iter_content(chunk_size=chunk_size):
            if chunk:
                yield from split_lines(decoder.decode(chunk) if decoder is not None else chunk)
        yield from split_lines(decoder.decode(b"", final=True) if decoder is not None else empty, final=True)

    def raise_for_status(self) -> None:
        if 400 <= self.status_code < 600:
            raise RuntimeError(f"HTTP {self.status_code}: {self.url}")

    def close(self) -> None:
        try:
            self._raw.close()
        except Exception:
            pass

    def __repr__(self) -> str:
        return f"<WreqHttpResponse {self.status_code} {self.url[:80]}>"


class WreqHttpSession:
    """兼容 curl_cffi.requests.Session / requests.Session 接口的 wreq 会话封装。"""

    def __init__(
        self,
        impersonate: str | None = None,
        *,
        proxies: Mapping[str, str] | str | None = None,
        proxy: str | None = None,
        headers: Mapping[str, str] | None = None,
        cookies: Any = None,
        timeout: Any = _DEFAULT_TIMEOUT,
        trust_env: bool = False,
        max_redirects: int = _DEFAULT_MAX_REDIRECTS,
        **_compat_kwargs,
    ):
        if not _HAS_WREQ:
            raise RuntimeError("wreq 依赖未安装，请先安装 wreq==0.13.0")
        requested_impersonate = str(impersonate or _DEFAULT_IMPERSONATE).strip() or _DEFAULT_IMPERSONATE
        self._emulation, self.resolved_impersonate = resolve_wreq_emulation(requested_impersonate)
        self.impersonate = requested_impersonate
        self.headers: dict[str, str] = dict(headers or {})
        self.timeout = timeout
        self.trust_env = bool(trust_env)
        self._max_redirects = max(1, int(max_redirects))
        self._proxies: dict[str, str] = {}
        self._proxy_url: str | None = None
        self._proxy_obj: Any = None
        self._client = wreq.blocking.Client(
            emulation=self._emulation,
            cookie_store=True,
            redirect=wreq.redirect.Policy.limited(self._max_redirects),
            no_proxy=not self.trust_env,
        )
        self._cookies = WreqCookies(self)
        if cookies is not None:
            self.cookies = cookies
        initial_proxies = proxies if proxies is not None else proxy
        if initial_proxies:
            self.proxies = initial_proxies

    def _native_jar(self):
        client = getattr(self, "_client", None)
        if client is None:
            return None
        try:
            return client.cookie_jar
        except Exception:
            return None

    @property
    def proxies(self) -> dict[str, str]:
        return dict(self._proxies)

    @proxies.setter
    def proxies(self, value: Mapping[str, str] | str | None) -> None:
        if isinstance(value, Mapping):
            self._proxies = {str(k): str(v) for k, v in value.items() if v}
            raw_proxy = value.get("https") or value.get("http") or ""
        elif isinstance(value, str):
            raw_proxy = value.strip()
            self._proxies = {"http": raw_proxy, "https": raw_proxy} if raw_proxy else {}
        else:
            raw_proxy = ""
            self._proxies = {}
        normalized = _normalize_proxy_url(raw_proxy)
        self._proxy_url = normalized
        self._proxy_obj = wreq.Proxy.all(normalized) if normalized else None

    @property
    def cookies(self) -> WreqCookies:
        return self._cookies

    @cookies.setter
    def cookies(self, value: Any) -> None:
        if isinstance(value, WreqCookies):
            new_jar = _SyncedCookieJar(self)
            for item in value.jar:
                new_jar.set_cookie(copy.copy(item))
            self._cookies = WreqCookies(self, jar=new_jar)
            new_jar.sync_all_to_native()
            return
        self._cookies.clear()
        if isinstance(value, CookieJar):
            for item in value:
                self._cookies.jar.set_cookie(copy.copy(item))
        elif hasattr(value, "jar") and isinstance(value.jar, CookieJar):
            for item in value.jar:
                self._cookies.jar.set_cookie(copy.copy(item))
        elif value is not None:
            self._cookies.update(value)

    def mount(self, *_args, **_kwargs) -> None:
        return None

    def close(self) -> None:
        client = getattr(self, "_client", None)
        if client is not None:
            try:
                client.close()
            except Exception:
                pass

    def __enter__(self) -> "WreqHttpSession":
        return self

    def __exit__(self, *_exc) -> bool:
        self.close()
        return False

    @staticmethod
    def _merge_headers(session_headers: Mapping[str, Any], extra_headers: Mapping[str, Any] | None) -> dict[str, str]:
        """大小写不敏感合并请求头；显式传 None 时删除对应头。"""
        merged: list[tuple[str, str]] = []
        index_by_lower: dict[str, int] = {}

        def apply_pair(key: Any, val: Any) -> None:
            key_str = str(key)
            lower = key_str.lower()
            if val is None:
                if lower in index_by_lower:
                    idx = index_by_lower.pop(lower)
                    merged[idx] = ("", "")
                return
            entry = (key_str, str(val))
            if lower in index_by_lower:
                merged[index_by_lower[lower]] = entry
            else:
                index_by_lower[lower] = len(merged)
                merged.append(entry)

        for k, v in (session_headers or {}).items():
            apply_pair(k, v)
        if extra_headers:
            for k, v in dict(extra_headers).items():
                apply_pair(k, v)
        return {k: v for k, v in merged if k}

    def _prepare_request(self, method: str, url: str, kwargs: dict[str, Any]) -> tuple[str, dict[str, Any], int, bool]:
        kw = dict(kwargs)
        params = kw.pop("params", None)
        if params:
            url = _append_query_params(url, params)

        allow_redirects = kw.pop("allow_redirects", True)
        kw["redirect"] = (
            wreq.redirect.Policy.limited(self._max_redirects)
            if allow_redirects
            else wreq.redirect.Policy.none()
        )

        # 剥离 curl_cffi / requests 遗留但 wreq 不认识的参数
        kw.pop("verify", None)
        kw.pop("cert", None)
        kw.pop("files", None)
        kw.pop("curl_options", None)
        kw.pop("curl_infos", None)

        req_proxies = kw.pop("proxies", None)
        if req_proxies is not None:
            if isinstance(req_proxies, Mapping):
                p_str = _normalize_proxy_url(req_proxies.get("https") or req_proxies.get("http") or "")
            else:
                p_str = _normalize_proxy_url(str(req_proxies))
            if p_str:
                kw["proxy"] = wreq.Proxy.all(p_str)
        elif self._proxy_obj is not None:
            kw["proxy"] = self._proxy_obj

        upload_size = 0
        has_body = False
        if "data" in kw:
            data = kw.pop("data")
            if data is None:
                pass
            elif isinstance(data, Mapping):
                form_pairs = [(str(k), "" if v is None else str(v)) for k, v in data.items()]
                kw["form"] = form_pairs
                upload_size = len(urlencode(form_pairs).encode("utf-8"))
                has_body = True
            elif isinstance(data, (list, tuple)) and data and all(
                isinstance(item, tuple) and len(item) == 2 for item in data
            ):
                form_pairs = [(str(k), "" if v is None else str(v)) for k, v in data]
                kw["form"] = form_pairs
                upload_size = len(urlencode(form_pairs).encode("utf-8"))
                has_body = True
            else:
                raw_body = data.encode("utf-8") if isinstance(data, str) else bytes(data)
                kw["body"] = raw_body
                upload_size = len(raw_body)
                has_body = True

        if "content" in kw:
            content = kw.pop("content")
            if content is not None:
                raw_body = content.encode("utf-8") if isinstance(content, str) else bytes(content)
                kw["body"] = raw_body
                upload_size = len(raw_body)
                has_body = True

        if "json" in kw:
            if kw["json"] is None:
                kw.pop("json")
            else:
                upload_size = len(
                    _json.dumps(kw["json"], separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                )
                has_body = True

        merged_headers = self._merge_headers(self.headers, kw.pop("headers", None))
        if method.upper() in {"POST", "PUT", "PATCH"} and not has_body:
            if not any(k.lower() == "content-length" for k in merged_headers):
                merged_headers["content-length"] = "0"
        if merged_headers:
            kw["headers"] = merged_headers

        timeout_val = kw.pop("timeout", self.timeout)
        if isinstance(timeout_val, (tuple, list)) and len(timeout_val) == 2:
            conn_t, read_t = float(timeout_val[0] or 0.0), float(timeout_val[1] or 0.0)
            total_t = conn_t + read_t
            if total_t > 0:
                kw["timeout"] = timedelta(seconds=max(0.001, total_t))
            if read_t > 0:
                kw["read_timeout"] = timedelta(seconds=max(0.001, read_t))
        elif timeout_val is not None:
            if isinstance(timeout_val, timedelta):
                kw["timeout"] = timeout_val
            else:
                sec = float(timeout_val)
                if sec > 0:
                    kw["timeout"] = timedelta(seconds=max(0.001, sec))

        stream_flag = bool(kw.get("stream", False))
        return url, kw, upload_size, stream_flag

    def _sync_response_cookies(self, raw: Any) -> None:
        """从重定向链路与最终响应的 Set-Cookie 同步标准 Cookie 属性到 CookieJar。"""
        jar = self._cookies.jar
        jar._suppress_native_sync = True
        try:
            for hop in getattr(raw, "history", None) or []:
                origin_url = str(getattr(hop, "previous", None) or getattr(hop, "url", "") or "")
                hop_headers = getattr(hop, "headers", None)
                if origin_url and hop_headers is not None:
                    set_cookies = WreqHeaders(hop_headers).get_list("set-cookie")
                    if set_cookies:
                        jar.extract_cookies(_HeaderMessageAdapter(set_cookies), UrllibRequest(origin_url))

            final_url = str(getattr(raw, "url", "") or "")
            raw_headers = getattr(raw, "headers", None)
            if final_url and raw_headers is not None:
                set_cookies = WreqHeaders(raw_headers).get_list("set-cookie")
                if set_cookies:
                    jar.extract_cookies(_HeaderMessageAdapter(set_cookies), UrllibRequest(final_url))
        finally:
            jar._suppress_native_sync = False

    def request(self, method: str, url: str, **kwargs) -> WreqHttpResponse:
        method_upper = str(method or "GET").upper()
        method_attr = method_upper.lower()
        target_url, req_kw, upload_size, stream_flag = self._prepare_request(method_upper, str(url), kwargs)
        try:
            fn = getattr(self._client, method_attr, None)
            if callable(fn):
                raw = fn(target_url, **req_kw)
            else:
                wreq_method = getattr(wreq.Method, method_upper)
                raw = self._client.request(wreq_method, target_url, **req_kw)
        except Exception as exc:
            _attach_synthetic_code(exc)
            raise
        self._sync_response_cookies(raw)
        return WreqHttpResponse(raw, method=method_upper, upload_size=upload_size, stream=stream_flag)

    def get(self, url: str, **kwargs) -> WreqHttpResponse:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> WreqHttpResponse:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs) -> WreqHttpResponse:
        return self.request("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs) -> WreqHttpResponse:
        return self.request("DELETE", url, **kwargs)

    def head(self, url: str, **kwargs) -> WreqHttpResponse:
        return self.request("HEAD", url, **kwargs)

    def patch(self, url: str, **kwargs) -> WreqHttpResponse:
        return self.request("PATCH", url, **kwargs)

    def options(self, url: str, **kwargs) -> WreqHttpResponse:
        return self.request("OPTIONS", url, **kwargs)


def request(method: str, url: str, **kwargs) -> WreqHttpResponse:
    """一次性请求辅助入口，对齐 requests.request / curl_cffi.requests.request。"""
    impersonate = kwargs.pop("impersonate", None)
    proxies = kwargs.pop("proxies", None)
    proxy = kwargs.pop("proxy", None)
    trust_env = kwargs.pop("trust_env", False)
    with WreqHttpSession(
        impersonate=impersonate,
        proxies=proxies,
        proxy=proxy,
        trust_env=trust_env,
    ) as session:
        return session.request(method, url, **kwargs)


Session = WreqHttpSession
Cookies = WreqCookies
