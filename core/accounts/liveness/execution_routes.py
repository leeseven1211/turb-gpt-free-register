"""查活执行期间的代理租约、线路快照和网络阶段。"""
from __future__ import annotations


class ExecutionRoutes:
    def __init__(
        self, entry, *, account_id, email, proxy, force_refresh, config_snapshot,
        proxy_source, operation_context, reporter, recovery,
    ):
        self.entry = entry
        self.account_id = account_id
        self.email = email
        self.proxy = proxy
        self.force_refresh = force_refresh
        self.config_snapshot = config_snapshot
        self.proxy_source = proxy_source
        self.operation_context = operation_context
        self.reporter = reporter
        self.recovery = recovery
        self.actor_scope = "external"
        self.refresh_country = None
        self.refresh_driver = None
        self.held = None
        self.view: dict = {}
        self.network_open = False
        self._network_started = False

    def bind_acquisition(self, acquire_proxy, *, refresh_country) -> None:
        self._acquire_proxy = acquire_proxy
        self.refresh_country = refresh_country

    def _begin_network_stage(self) -> None:
        self.network_open = True
        if not self._network_started:
            self.reporter.stage("network", "running", "正在申请查活网络线路")
            self._network_started = True

    def _source(self):
        return self.proxy_source or self.entry._snapshot_value(
            self.config_snapshot,
            "refresh_at_proxy_mode" if self.force_refresh else "live_check_proxy_mode",
        )

    def _own_route(self, purpose):
        from core.accounts.operation_results import own_account_route

        self.held = own_account_route(
            self.operation_context, self.held, purpose=purpose, actor_scope=self.actor_scope,
        )
        self.view = self.held.public_dict()

    def _finish_network_stage(self) -> None:
        self.network_open = False
        if self.force_refresh and self.refresh_driver != "browser_roxy":
            self.reporter.stage("authenticate", "running", "正在准备账号认证")

    def _report_acquisition_retry(self, next_attempt: int, retry_limit: int, error: Exception) -> None:
        message = f"申请账号动作线路失败，准备换线重试 ({next_attempt}/{retry_limit})"
        self.entry._append_log(self.email, f"[查活] {message}: {type(error).__name__}: {str(error)[:220]}")
        self.reporter.note(
            stage="network", level="WARNING", message=message,
            detail={"error": f"{type(error).__name__}: {str(error)[:300]}"},
        )

    def acquire_retry(self, attempt: int) -> str:
        """网络预检再次领取前先释放持有的租约。"""
        self._begin_network_stage()
        if self.held is not None:
            from core.accounts.operation_results import AccountRouteCleanup

            if isinstance(self.held, AccountRouteCleanup):
                self.held.record_cleanup_facts({
                    "operation_stage": "auth_preflight_rotation",
                    "completed_steps": [], "observed_steps": [],
                    "unexecuted_steps": ["next_auth_attempt"],
                })
            self.held.release(reason=f"live-check-{self.account_id}-preflight-rotate")
        self.held = None
        self.clear_view()
        purpose = "token-refresh" if self.force_refresh else "live-check"
        self.held = self.entry._acquire_account_proxy_with_retries(
            acquire_proxy=self._acquire_proxy,
            account_id=self.account_id,
            email=self.email,
            purpose=purpose,
            rotation_index=max(0, attempt - 1) + (self.recovery.route_retries * 4 if self.force_refresh else 0),
            retry_callback=self._report_acquisition_retry,
            config_snapshot=self.config_snapshot,
            source=self._source(),
            **({"region": self.refresh_country} if self.refresh_country else {}),
            **({"timeout": max(0, self.recovery.deadline - self.entry.time.monotonic())}
               if self.force_refresh and self.recovery.deadline is not None else {}),
        )
        self._own_route(purpose)
        self.entry._append_log(
            self.email,
            f"[查活] 查活线路 {attempt}/4 "
            f"network_route={self.view.get('network_route')} proxy_mode={self.view.get('proxy_mode')} "
            f"proxy_used={self.view.get('proxy_used') or '-'} "
            f"fallback_reason={self.view.get('proxy_fallback_reason') or '-'}",
        )
        self.reporter.resource(
            "resource.acquired", message=f"已选择查活线路（第 {attempt}/4 次）",
            stage="network", detail=self.view,
        )
        self.reporter.stage("network", "success", "网络线路已就绪", detail={
            key: self.view.get(key)
            for key in ("network_route", "proxy_mode", "proxy_provider", "proxy_region")
        })
        self._finish_network_stage()
        return self.held.proxy_url

    def acquire_explicit(self) -> str:
        """复用显式线路。旧调用方传空字符串时从统一代理池领取。"""
        if not str(self.proxy or "").strip():
            return self.acquire_retry(1)
        if self.held is None:
            self._begin_network_stage()
            purpose = "token-refresh" if self.force_refresh else "live-check"
            self.held = self._acquire_proxy(
                account_id=self.account_id, email=self.email, purpose=purpose,
                explicit_proxy=self.proxy, source=self._source(),
            )
            self._own_route(purpose)
            self.reporter.resource("resource.acquired", "已选择指定账号线路", stage="network", detail=self.view)
            self.reporter.stage("network", "success", "网络线路已就绪")
            self._finish_network_stage()
        return self.held.proxy_url

    def release_failed(self, attempt_result) -> None:
        if self.held is not None:
            from core.accounts.operation_results import AccountRouteCleanup

            if isinstance(self.held, AccountRouteCleanup):
                self.held.record_cleanup_facts({
                    "operation_stage": "auth_network_rotation",
                    "completed_steps": [],
                    "observed_steps": [{"step": "auth_attempt", "ok": bool(attempt_result.get("ok")),
                                        "local_business_writeback_confirmed": False}],
                    "unexecuted_steps": ["next_auth_attempt"],
                })
            self.held.release(reason=f"at-network-failure-{self.account_id}", fault=True)
            self.held = None

    def clear_view(self) -> None:
        self.view = {}

    def rotate_for_browser_fallback(self, result) -> None:
        if self.proxy is None and self.held is not None:
            from core.accounts.operation_results import AccountRouteCleanup

            if isinstance(self.held, AccountRouteCleanup):
                self.held.record_cleanup_facts({
                    "operation_stage": "auth_browser_fallback_rotation",
                    "completed_steps": [],
                    "observed_steps": [{"step": "protocol_auth", "ok": bool(result.get("ok")),
                                        "local_business_writeback_confirmed": False}],
                    "unexecuted_steps": ["browser_auth_fallback"],
                })
            reason = f"live-check-{self.account_id}-roxy-fallback-rotate"
            if self.entry._is_proxy_transport_failure(result):
                self.held.release(reason=reason, fault=True)
            else:
                self.held.release(reason=reason)
            self.held = None
            self.clear_view()

    def acquire_browser_fallback(self) -> str:
        if self.held is not None:
            return self.held.proxy_url
        if not str(self.proxy or "").strip():
            return self.acquire_retry(5)
        return self.acquire_explicit()
