"""sentinel-rs 原生进程桥接。

只负责一件事：把一个已经由本地任务分配的邮箱和代理交给内核自有进程，并把
进程写回的账号事实读成结构化结果。任务、Attempt/Run、邮箱/代理租约、账号保
存和后处理仍由注册领域持有。

进程边界用一次性静态邮箱行（``email----code_url``）交给原生端，不在 Python
和 Rust 之间复制 Cookie、密码或 OTP；原生端只写自己的临时 SQLite。当前版本
要求邮箱来源为 ``generic_api``，因为只有这种来源本身就提供取码 URL。
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable

from .reset_bridge import run_password_reset_protocol
from .device_bridge import SNAPSHOT_FILENAME, native_runtime_snapshot, read_device_snapshot

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[4]
_DEFAULT_CANDIDATES = (
    _REPO_ROOT / "native" / "sentinel-rs" / "target" / "release" / "sentinel-rs",
    Path("/srv/apps/sentinel-rs/target/release/sentinel-rs"),
    Path("/usr/local/bin/sentinel-rs"),
)

_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(token|password|passwd|secret|key|code)=([^&\s\"']+)"),
    re.compile(r"(?i)(authorization:\s*bearer\s+)(\S+)"),
)
_EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

_STAGES = (
    ("[1/10]", "authenticate", "Rust 内核预热会话"),
    ("[2/10]", "auth_redirect", "Rust 内核获取授权地址"),
    ("[3/10]", "auth_redirect", "Rust 内核建立认证会话"),
    ("[4/10]", "login_password", "Rust 内核创建密码"),
    ("[5/10]", "login_password", "Rust 内核账号已在服务端建立"),
    ("[6/10]", "email_otp", "Rust 内核已请求邮箱验证码"),
    ("[7/10]", "email_otp", "Rust 内核验证码已通过"),
    ("[8/10]", "profile", "Rust 内核提交流程资料"),
    ("[9/10]", "token", "Rust 内核建立登录态"),
    ("[10/10]", "token", "Rust 内核获取 Token"),
)


class SentinelRsUnavailable(RuntimeError):
    """原生二进制不存在或不可执行。"""

    cause_code = "sentinel_rs_binary_unavailable"


class SentinelRsEmailSourceUnsupported(RuntimeError):
    """所选邮箱来源没有当前原生交付模式所需的取码能力。"""

    cause_code = "sentinel_rs_email_source_unsupported"


class SentinelRsFailed(RuntimeError):
    """原生进程失败；消息只保留脱敏后的尾部诊断。"""

    cause_code = "sentinel_rs_registration_failed"

    def __init__(self, message: str, *, exit_code: int | None = None, diagnostics: str = ""):
        super().__init__(message)
        self.exit_code = exit_code
        self.diagnostics = diagnostics


class SentinelRsResultInvalid(RuntimeError):
    """进程退出但结果缺少可核验的账号事实。"""

    cause_code = "sentinel_rs_result_invalid"


def configured_binary() -> str:
    from .bridge_settings import configured_binary as execute
    return execute()


def configured_refresh_binary() -> str:
    from .bridge_settings import configured_refresh_binary as execute
    return execute()


def timeout_seconds() -> int:
    from .bridge_settings import timeout_seconds as execute
    return execute()


def log_level() -> str:
    from .bridge_settings import log_level as execute
    return execute()


def resolve_binary() -> Path:
    from .bridge_settings import resolve_binary as execute
    return execute()


def resolve_refresh_binary() -> Path:
    from .bridge_settings import resolve_refresh_binary as execute
    return execute()


def binary_status() -> tuple[bool, str]:
    from .bridge_settings import binary_status as execute
    return execute()


def _redact(line: str) -> str:
    text = _EMAIL_PATTERN.sub("<email>", str(line or ""))
    text = _SECRET_PATTERNS[0].sub(lambda m: f"{m.group(1)}=<redacted>", text)
    text = _SECRET_PATTERNS[1].sub(lambda m: f"{m.group(1)}<redacted>", text)
    return text.strip()[:300]


def _tail_diagnostics(lines: list[str]) -> str:
    return " | ".join(_redact(line) for line in lines[-12:] if str(line).strip())[:1800]


@dataclass(frozen=True)
class BridgeRequest:
    email: str
    proxy: str
    code_url: str
    binary: Path
    workdir: Path
    timeout_seconds: int
    log_level: str


@dataclass(frozen=True)
class BridgeAccount:
    email: str
    password: str
    access_token: str
    totp_secret: str
    cookies: str
    status: str
    account_id: int | None = None
    device_snapshot: dict | None = None
    native_session: dict | None = None
    native_cookies: tuple[dict, ...] = ()
    native_device_id: str = ""
    native_bootstrap: dict | None = None
    native_plan_check: dict | None = None
    native_twofa: dict | None = None
    native_progress_reported: tuple[str, ...] = ()


def _write_email_pool(request: BridgeRequest) -> Path:
    path = request.workdir / "email_pool.txt"
    line = f"{request.email}----{request.code_url}\n"
    path.write_text(line, encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return path


def _account_from_row(row: dict) -> BridgeAccount:
    return BridgeAccount(
        email=str(row["email"] or ""), password=str(row["password"] or ""),
        access_token=str(row["access_token"] or ""), totp_secret=str(row["totp_secret"] or ""),
        cookies=str(row["cookies"] or ""), status=str(row["status"] or ""),
        account_id=int(row["id"]) if row["id"] is not None else None,
    )


def read_accounts(db_path: Path) -> list[BridgeAccount]:
    """读取内核临时库里的全部账号行；失败路径也用它保住已生成的密码。"""
    from core.storage.native_delivery import read_accounts as read_delivery
    path = Path(db_path)
    rows = read_delivery(path)
    snapshot = read_device_snapshot(path.parent)
    return [replace(_account_from_row(row), device_snapshot=snapshot) for row in rows]


def _read_account(db_path: Path, email: str) -> BridgeAccount | None:
    matched = [
        account for account in read_accounts(db_path)
        if account.email.strip().lower() == str(email or "").strip().lower()
    ]
    return matched[-1] if matched else None


def protocol_enabled() -> bool:
    """无注册回调时的底层协议开关，业务注册始终使用双向协议。"""
    return os.getenv("SENTINEL_PROTOCOL", "").strip() == "1"


_SENSITIVE_PROTOCOL_FIELDS = ("password", "candidate", "code", "access_token", "cookies", "totp_secret", "secret", "session")


def _protocol_line_for_diagnostics(line: str) -> str:
    """协议消息只保留类型；密码/验证码/凭据绝不能进入诊断或任务错误。"""
    text = str(line or "").strip()
    if not text.startswith("{"):
        if "[http]" in text.lower():
            return "<http>"
        return line
    try:
        message = json.loads(text)
    except ValueError:
        return "<protocol-line>"
    if not isinstance(message, dict):
        return "<protocol-line>"
    kind = str(message.get("type") or "unknown")
    data = message.get("data")
    fields = []
    if isinstance(data, dict):
        fields = [key for key in data if key in _SENSITIVE_PROTOCOL_FIELDS]
    label = f"<protocol:{kind}>"
    if fields:
        label = f"<protocol:{kind}:{','.join(fields)}-redacted>"
    return label


def _otp_settings() -> tuple[int, int]:
    from .bridge_settings import _otp_settings as read
    return read()


def _protocol_send(stream, message: dict) -> None:
    stream.write(json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n")
    stream.flush()


def run_registration_protocol(
    request: BridgeRequest, *, on_progress: Callable[[str, str, str | None], None] | None = None,
    check_cancel: Callable[[], None] | None = None, hooks: dict | None = None,
    enable_2fa: bool = True, env_overrides: dict[str, str] | None = None,
) -> BridgeAccount:
    from .registration_protocol import run_registration_protocol as execute
    kwargs = {} if env_overrides is None else {"env_overrides": env_overrides}
    return execute(request, on_progress=on_progress, check_cancel=check_cancel, hooks=hooks, enable_2fa=enable_2fa, **kwargs)


@dataclass(frozen=True)
class RefreshBridgeRequest:
    """一次 AT 刷新交付给原生进程的全部事实（不含任何落库路径）。"""

    email: str
    binary: Path
    password: str = ""
    totp_secret: str = ""
    device_id: str = ""
    user_id: str = ""
    account_id: str = ""
    proxy: str = ""
    country: str = ""
    cookies: tuple[dict, ...] = ()
    timeout_seconds: int = 1200
    log_level: str = "info"
    fingerprint: dict | None = None
    strict_replay: bool = False
    strict_vm: dict | None = None
    strict_kernel_build: dict | None = None


def run_refresh_protocol(
    request: RefreshBridgeRequest, *, on_progress: Callable[[str, str, str | None], None] | None = None,
    check_cancel: Callable[[], None] | None = None, otp_wait_seconds: int | None = None, email_source: str | None = None,
) -> dict:
    from .refresh_protocol import run_refresh_protocol as execute
    return execute(request, on_progress=on_progress, check_cancel=check_cancel, otp_wait_seconds=otp_wait_seconds, email_source=email_source)


def run_registration(
    request: BridgeRequest, *, on_progress: Callable[[str, str, str | None], None] | None = None,
    check_cancel: Callable[[], None] | None = None, protocol_hooks: dict | None = None,
    enable_2fa: bool = True, env_overrides: dict[str, str] | None = None,
) -> BridgeAccount:
    from .registration_cli import run_registration as execute
    kwargs = {} if env_overrides is None else {"env_overrides": env_overrides}
    return execute(request, on_progress=on_progress, check_cancel=check_cancel, protocol_hooks=protocol_hooks, enable_2fa=enable_2fa, **kwargs)


__all__ = [
    "BridgeAccount", "BridgeRequest", "SentinelRsFailed", "SentinelRsResultInvalid",
    "SentinelRsUnavailable", "SentinelRsEmailSourceUnsupported",
    "binary_status", "protocol_enabled", "read_accounts",
    "resolve_binary", "run_registration", "run_registration_protocol",
    "run_password_reset_protocol", "timeout_seconds", "log_level",
]
