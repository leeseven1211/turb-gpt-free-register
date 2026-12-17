"""注册驱动、作业快照和部署能力检查。"""

from config.operation_drivers import (
    operation_driver_aliases,
    operation_driver_options,
    registration_codex_driver,
)
from config.registration_drivers import get_registration_driver
from core.registration.driver_selection import (
    REGISTRATION_DRIVERS,
    normalize_registration_driver,
)
from core.registration.registration_country import (
    _registration_countries_from_config,
    _snapshot_registration_country,
)


def registration_driver_choices() -> list[dict[str, str]]:
    """返回注册页使用的 canonical driver 名称和标签。"""
    return [
        {"value": value, "label": label, "description": get_registration_driver(value).description}
        for value, label in operation_driver_options("registration")
    ]


def configured_registration_driver() -> str:
    """读取并归一化全局默认 driver，兼容历史别名。"""
    from config import roxybrowser as roxy_cfg

    raw = str(getattr(roxy_cfg, "REGISTRATION_DRIVER", "roxy") or "roxy").strip().lower()
    return normalize_registration_driver(raw)


def validate_registration_driver(value: object) -> str:
    """校验注册批次显式选择的 canonical driver。"""
    driver = str(value or "").strip().lower()
    if driver not in REGISTRATION_DRIVERS:
        raise ValueError("registration_driver 只能是 protocol_oss_2、roxy 或 sentinel_rs")
    return driver


def codex_driver_for_registration(options: dict | None = None) -> str:
    """按注册任务快照解析当前支持的 Codex OAuth 驱动。"""
    from config import codex as codex_cfg

    values = options if isinstance(options, dict) else {}
    driver = str(
        values.get("codex_driver")
        or getattr(codex_cfg, "CODEX_OAUTH_DRIVER", "same_as_registration")
        or "same_as_registration"
    ).strip().lower()
    if driver == "same_as_registration":
        registration_driver = str(
            values.get("registration_driver") or configured_registration_driver()
        ).strip().lower()
        registration_driver = normalize_registration_driver(registration_driver)
        driver = registration_codex_driver(registration_driver)
    driver = operation_driver_aliases("codex_oauth").get(driver, driver)
    if driver not in {"protocol", "roxy"}:
        raise ValueError(f"注册后的 Codex OAuth 不支持 driver {driver}")
    return driver


def _apply_registration_driver_snapshot(snapshot: dict[str, object], driver: str) -> dict[str, object]:
    """把所选注册驱动及其固有认证要求写入任务快照。"""
    canonical = normalize_registration_driver(driver)
    snapshot["registration_driver"] = canonical
    if canonical in REGISTRATION_DRIVERS and get_registration_driver(canonical).password_required:
        snapshot["password_enabled"] = True
        snapshot["password_mode"] = "password"
    return snapshot


def _normalize_proxy_wait_timeout(value: int | float | None) -> int:
    """Batch-level proxy wait budget; 0 means wait indefinitely."""
    if value is None:
        return 600
    try:
        seconds = int(float(value))
    except (TypeError, ValueError):
        return 600
    return max(0, min(86400, seconds))


def _job_proxy_wait_timeout(job: dict | None) -> int:
    snapshot = job.get("config_snapshot") if isinstance(job, dict) else None
    if not isinstance(snapshot, dict):
        data = job.get("data") if isinstance(job, dict) else None
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else None
    if not isinstance(snapshot, dict):
        return 600
    return _normalize_proxy_wait_timeout(snapshot.get("proxy_wait_timeout"))


def registration_config_snapshot(proxy_wait_timeout: int | float | None = None) -> dict[str, object]:
    """Return the non-sensitive registration choices captured per job.

    A registration task must keep the choices it was submitted with even if
    the WebUI configuration is changed while the worker is running.
    """
    from config import codex as codex_cfg
    from config import register as register_cfg
    from config import openai_protocol as protocol_cfg
    from config import roxybrowser as roxy_cfg
    from config import twofa as twofa_cfg
    from core.email.derivation import policy_snapshot

    auth_mode = "password"
    registration_driver = str(getattr(roxy_cfg, "REGISTRATION_DRIVER", "roxy") or "roxy").strip().lower()
    registration_countries = _registration_countries_from_config()
    snapshot = {
        "registration_driver": registration_driver,
        # 注册国家在入队时冻结；每个任务从候选中随机取一个国家，worker 只按
        # 该国家向统一池领取，不受代理池默认国家或排队期间配置修改的影响。
        "proxy_country": registration_countries[0],
        "proxy_countries": registration_countries,
        "password_enabled": auth_mode == "password",
        "password_mode": auth_mode,
        "twofa_enabled": bool(getattr(twofa_cfg, "ENABLE_2FA", False)),
        # Store the public normalized mode in the job snapshot.  Older .env
        # values such as protocol_direct remain accepted by config.twofa but
        # must not leak into downstream registration validators.
        "twofa_driver": twofa_cfg.get_twofa_mode(),
        "codex_enabled": bool(getattr(codex_cfg, "ENABLE_CODEX_AUTO", False)),
        "codex_driver": str(getattr(codex_cfg, "CODEX_OAUTH_DRIVER", "same_as_registration") or "same_as_registration").strip().lower(),
        "bootstrap_enabled": bool(protocol_cfg.CHATGPT_AUTH_BOOTSTRAP_ENABLED),
        "bootstrap_strict": bool(protocol_cfg.CHATGPT_BOOTSTRAP_STRICT),
        "plan_check_enabled": bool(getattr(register_cfg, "REGISTRATION_PLAN_CHECK_ENABLED", True)),
        "proxy_wait_timeout": _normalize_proxy_wait_timeout(proxy_wait_timeout),
        "email_derivation": policy_snapshot(),
    }
    return _apply_registration_driver_snapshot(snapshot, registration_driver)


def registration_deployment_unavailable(options: dict | None = None) -> dict | None:
    """在创建任务或领取资源前检查本次注册及启用的后处理能力。"""
    from core.registration import service

    from config.deployment import browser_enabled
    from core.runtime.capabilities import browser_operation_unavailable

    if browser_enabled():
        return None
    from config import codex as codex_cfg, twofa as twofa_cfg

    snapshot = options if isinstance(options, dict) else service.registration_config_snapshot()
    reg_driver = normalize_registration_driver(snapshot.get("registration_driver") or configured_registration_driver())
    unavailable = browser_operation_unavailable(reg_driver)
    if unavailable:
        return unavailable
    if reg_driver != "sentinel_rs" and bool(snapshot.get("twofa_enabled", twofa_cfg.ENABLE_2FA)):
        unavailable = browser_operation_unavailable(twofa_cfg.get_twofa_driver_for_options(snapshot))
        if unavailable:
            return unavailable
    if bool(snapshot.get("codex_enabled", codex_cfg.ENABLE_CODEX_AUTO)):
        return browser_operation_unavailable(codex_driver_for_registration(snapshot))
    return None


def require_registration_deployment(options: dict | None = None) -> None:
    """共用 Web/CLI 准入错误，拒绝时尚未创建任务或占用邮箱。"""
    from core.registration import service

    unavailable = service.registration_deployment_unavailable(options)
    if unavailable:
        from core.runtime.capabilities import BrowserUnavailableError

        raise BrowserUnavailableError(unavailable["error"])


def registration_options_for_job(job: dict | None) -> dict[str, object]:
    """Read a job snapshot, falling back to current config for old jobs."""
    from core.registration import service

    if isinstance(job, dict):
        snapshot = job.get("config_snapshot")
        if isinstance(snapshot, dict):
            options = dict(snapshot)
            # 旧任务的快照可能没有国家，但已有任务行记录实际出口；将该
            # 事实带入重跑子任务，避免重跑时误跟随新的池默认国家。
            if not _snapshot_registration_country(options):
                options["proxy_country"] = service._registration_proxy_country_for_job(job)
            return _apply_registration_driver_snapshot(options, str(options.get("registration_driver") or configured_registration_driver()))
        raw_data = job.get("data")
        if isinstance(raw_data, dict) and isinstance(raw_data.get("config_snapshot"), dict):
            options = dict(raw_data["config_snapshot"])
            if not _snapshot_registration_country(options):
                options["proxy_country"] = service._registration_proxy_country_for_job(job)
            return _apply_registration_driver_snapshot(options, str(options.get("registration_driver") or configured_registration_driver()))
    options = service.registration_config_snapshot()
    if isinstance(job, dict):
        options["proxy_country"] = service._registration_proxy_country_for_job(job)
    return _apply_registration_driver_snapshot(options, str(options.get("registration_driver") or configured_registration_driver()))
