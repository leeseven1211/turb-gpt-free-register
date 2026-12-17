"""校验注册子进程的握手，并按输出顺序将协议和进度交给任务线程。"""
from __future__ import annotations

import json

from . import bridge


class RegistrationProtocolIncompatible(bridge.SentinelRsUnavailable):
    """原生注册程序缺少本次任务需要的双向协议能力。"""

    cause_code = "sentinel_rs_protocol_incompatible"


def validate_ready(message: dict, env: dict[str, str], *, business: bool = True) -> None:
    """能力要求与实际传给 Rust 的环境保持一致，失败时不下发 start。"""
    data = message.get("data") if isinstance(message.get("data"), dict) else {}
    version = message.get("v", data.get("v"))
    versions = (version, data.get("v", version))
    if any(type(value) is not int or value != 1 for value in versions):
        raise RegistrationProtocolIncompatible("sentinel-rs 注册协议版本不兼容，需要 v1")

    # 无回调的底层调用保留旧版基础能力，业务入口校验会话与启用的后处理。
    required = {"checkpoint", "landing", "session"} if business else {"checkpoint", "landing"}
    enabled = {"1", "true", "yes", "on"}
    if business and env.get("SENTINEL_ENABLE_BOOTSTRAP", "").strip().lower() in enabled:
        required.add("bootstrap")
    if business and env.get("SENTINEL_ENABLE_PLAN_CHECK", "").strip().lower() in enabled:
        required.add("plan_check")
    if business and env.get("SENTINEL_ENABLE_2FA") == "1":
        required.add("totp_checkpoint")
    if business and env.get("SENTINEL_REGISTRATION_CHECKPOINTS") == "1":
        required.add("core_checkpoint")
        if "plan_check" in required:
            required.add("plan_slot")

    advertised = data.get("capabilities")
    supported = {item for item in advertised if isinstance(item, str)} if isinstance(advertised, list) else set()
    missing = sorted(required - supported)
    if missing:
        raise RegistrationProtocolIncompatible(
            "sentinel-rs 注册协议能力不兼容，缺少 " + ", ".join(missing)
        )


def read_registration_output(stream, incoming, raw_lines: list[str]) -> None:
    """只解析输出，不在读取线程调用业务回调。None 标记所有尾部事件已入队。"""
    try:
        for raw in stream:
            line = raw.rstrip("\n")
            # 远端文字用于步骤展示。内核尾部仍会参与历史故障和换线判定。
            diagnostic = bridge._protocol_line_for_diagnostics(line)
            raw_lines.append(diagnostic.partition("，远端说明=")[0])
            if len(raw_lines) > 400:
                del raw_lines[:100]
            text = line.strip()
            if text.startswith("{"):
                try:
                    message = json.loads(text)
                except ValueError:
                    continue
                if isinstance(message, dict):
                    incoming.put(message)
                continue
            for marker, stage, detail in bridge._STAGES:
                if marker in line:
                    incoming.put({
                        "type": "progress",
                        "data": {"stage": stage, "state": "running", "detail": detail},
                    })
                    break
    except Exception as exc:
        incoming.put(bridge.SentinelRsResultInvalid(f"注册协议读取失败（{type(exc).__name__}）"))
    finally:
        incoming.put(None)
