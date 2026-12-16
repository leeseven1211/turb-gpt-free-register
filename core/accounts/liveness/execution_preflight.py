"""查活执行的驱动预检、阶段状态及浏览器调试激活。"""
from __future__ import annotations

from types import ModuleType


class ExecutionPreflight:
    def __init__(self, entry: ModuleType, reporter, operation_context, config_snapshot):
        self.entry = entry
        self.reporter = reporter
        self.operation_context = operation_context
        self.config_snapshot = config_snapshot
        self.open = True
        self.debug_activation = None

    def prepare(self, *, account_id, email, proxy, force_refresh, driver, refresh_driver, routes):
        entry = self.entry
        reporter = self.reporter
        operation_context = self.operation_context
        config_snapshot = self.config_snapshot
        if force_refresh and operation_context is not None:
            from core.accounts.liveness.settings import retired_refresh_snapshot

            run = getattr(operation_context, "run", None)
            data = run.get("data") if isinstance(run, dict) else None
            raw = data.get("config_snapshot") if isinstance(data, dict) else None
            frozen_driver = data.get("refresh_driver") if isinstance(data, dict) else None
            if (retired_refresh_snapshot(raw, frozen_driver)
                    or retired_refresh_snapshot(config_snapshot, refresh_driver)):
                raise ValueError("旧任务冻结的刷新协议已退役，请创建新任务")
        reporter.start(message="开始刷新账号 AT" if force_refresh else "开始验证账号 accessToken")
        # 入队时已经解析并冻结了 driver；直接调用 worker 的旧测试/兼容入口
        # 没有传值时才在这里读取当前配置，避免任务排队期间热改配置导致中途换路。
        selected_live_check_driver = None if force_refresh else (
            driver
            or entry._snapshot_value(config_snapshot, "live_check_driver")
            or entry.resolve_driver()
        )
        selected_refresh_driver = entry._resolve_refresh_driver(
            refresh_driver, config_snapshot=config_snapshot,
        ) if force_refresh else None
        # 浏览器兜底可能在 worker 退出后仍占用线路，仅明确使用协议的流程可按进程持有。
        if not force_refresh and selected_live_check_driver == "protocol_current":
            routes.actor_scope = "owner_process"
        elif (
            force_refresh
            and selected_refresh_driver in {"protocol", "rust"}
            and entry._snapshot_value(config_snapshot, "roxy_fallback_enabled") is False
        ):
            routes.actor_scope = "owner_process"
        if selected_refresh_driver == "browser_roxy" and operation_context is not None:
            from config import account as account_config

            if bool(entry._snapshot_value(
                config_snapshot, "refresh_roxy_debug_enabled",
                getattr(account_config, "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED", False),
            )):
                from core.operations import debug as operation_debug

                self.debug_activation = operation_debug.activate(operation_context)
        reporter.stage("preflight", "success", "查活配置预检通过", detail={
            "force_refresh": bool(force_refresh),
            "live_check_driver": selected_live_check_driver,
            "refresh_driver": selected_refresh_driver,
        })
        self.open = False
        if selected_live_check_driver:
            reporter.note(
                stage="access_token",
                message=f"普通查活驱动：{selected_live_check_driver}",
                detail={"live_check_driver": selected_live_check_driver},
            )
        if selected_refresh_driver:
            reporter.note(
                stage="preflight",
                message=("刷新 AT 使用 Roxy 浏览器登录" if selected_refresh_driver == "browser_roxy"
                         else "刷新 AT 使用 Rust sentinel-rs 内核" if selected_refresh_driver == "rust"
                         else "刷新 AT 使用统一 Python 协议登录"),
                detail={
                    "token_refresh_driver": selected_refresh_driver,
                },
            )
        from core.proxy.account_routes import acquire_account_proxy

        # 显式线路来自同一认证链，必须继续复用；普通查活仍按原入口自行解析国家。
        routes.bind_acquisition(
            acquire_account_proxy,
            refresh_country=entry._resolve_at_refresh_country(
                account_id=account_id, email=email, config_snapshot=config_snapshot,
            ) if force_refresh and not str(proxy or "").strip() else None,
        )
        return selected_live_check_driver, selected_refresh_driver

    def activate_fallback_debug(self):
        if self.debug_activation is None and self.operation_context is not None:
            from config import account as account_config
            from core.operations import debug as operation_debug

            if bool(self.entry._snapshot_value(
                self.config_snapshot, "refresh_roxy_debug_enabled",
                getattr(account_config, "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED", False),
            )):
                self.debug_activation = operation_debug.activate(self.operation_context)
