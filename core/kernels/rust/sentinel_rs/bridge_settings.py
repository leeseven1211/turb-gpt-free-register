"""Rust bridge_settings：沿用原协议、进程时序与门面依赖注入。"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from . import bridge


def configured_binary() -> str:
    """先取本进程部署固定路径，再读取运行配置（默认空 = 自动查找）。"""
    deployed = str(os.getenv("TURB_SENTINEL_RS_BIN") or "").strip()
    if deployed:
        return deployed
    try:
        from config import sentinel_rs as cfg

        return str(getattr(cfg, "SENTINEL_RS_BIN", "") or "").strip()
    except Exception:
        return str(os.getenv("SENTINEL_RS_BIN") or "").strip()



def configured_refresh_binary() -> str:
    """普通刷新可使用独立产物；部署固定值不受运行配置覆盖。"""
    deployed = str(os.getenv("TURB_SENTINEL_RS_REFRESH_BIN") or "").strip()
    if deployed:
        return deployed
    try:
        from config import sentinel_rs as cfg

        return str(getattr(cfg, "SENTINEL_RS_REFRESH_BIN", "") or "").strip()
    except Exception:
        return str(os.getenv("SENTINEL_RS_REFRESH_BIN") or "").strip()



def timeout_seconds() -> int:
    try:
        from config import sentinel_rs as cfg

        value = int(getattr(cfg, "SENTINEL_RS_TIMEOUT_SECONDS", 1200) or 1200)
    except Exception:
        value = 1200
    return max(60, value)



def log_level() -> str:
    try:
        from config import sentinel_rs as cfg

        value = str(getattr(cfg, "SENTINEL_RS_LOG_LEVEL", "info") or "info").strip().lower()
    except Exception:
        value = "info"
    return value if value in {"trace", "debug", "info", "warn", "error", "off"} else "info"



def resolve_binary() -> Path:
    """按显式配置、项目内、约定的外部构建目录、PATH 的顺序查找。"""
    explicit = bridge.configured_binary()
    if explicit:
        path = Path(explicit).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return path
        raise bridge.SentinelRsUnavailable(f"SENTINEL_RS_BIN 指向的文件不可执行: {explicit}")
    for candidate in bridge._DEFAULT_CANDIDATES:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    import shutil

    found = shutil.which("sentinel-rs")
    if found:
        return Path(found)
    raise bridge.SentinelRsUnavailable("未找到 sentinel-rs 二进制；请构建 native/sentinel-rs 或设置 SENTINEL_RS_BIN")



def resolve_refresh_binary() -> Path:
    """仅选择普通刷新的可选产物，留空时保持原二进制查找规则。"""
    explicit = bridge.configured_refresh_binary()
    if not explicit:
        return bridge.resolve_binary()
    path = Path(explicit).expanduser()
    if path.is_file() and os.access(path, os.X_OK):
        return path
    raise bridge.SentinelRsUnavailable(f"SENTINEL_RS_REFRESH_BIN 指向的文件不可执行: {explicit}")



def binary_status() -> tuple[bool, str]:
    """能力检查：只校验可执行和版本，不发网络请求。"""
    try:
        binary = bridge.resolve_binary()
    except bridge.SentinelRsUnavailable as exc:
        return False, str(exc)
    try:
        completed = subprocess.run(
            [str(binary), "--version"], capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"sentinel-rs 无法启动: {type(exc).__name__}"
    if completed.returncode != 0:
        return False, f"sentinel-rs --version 退出码 {completed.returncode}"
    return True, ""



def _otp_settings() -> tuple[int, int]:
    """与 Python 配置同源的验证码窗口/重发次数；缺省 300 秒、1 次。"""
    try:
        from config import email as email_cfg

        wait = int(getattr(email_cfg, "OTP_MAX_WAIT", 300) or 300)
        resend = int(getattr(email_cfg, "OTP_RESEND_COUNT", 1) or 0)
    except Exception:
        wait, resend = 300, 1
    return max(1, wait), max(0, resend)
