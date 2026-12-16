"""密码重置单次执行的会话、回执事实与候选核验。"""

from __future__ import annotations

from contracts.operation_drivers import REFRESH_AT_LEGACY_ALIASES


class ResetExecutionState:
    def __init__(
        self,
        entry,
        *,
        email,
        account,
        owner,
        recovery,
        prior_request_unknown,
        proxy,
        proxy_supplier,
        checkpoint,
        report,
        replay_context,
        prime_login,
        new_password,
        refresh_before_reset,
        refresh_config_snapshot,
    ):
        self.entry = entry
        self.email = email
        self.account = account
        self.owner = owner
        self.recovery = recovery
        self.prior_request_unknown = prior_request_unknown
        self.proxy = proxy
        self.proxy_supplier = proxy_supplier
        self.checkpoint = checkpoint
        self.report = report
        self.replay_context = replay_context
        self.prime_login = prime_login
        self.new_password = new_password
        self.refresh_before_reset = refresh_before_reset
        self.refresh_config_snapshot = refresh_config_snapshot
        self.active_stage = "preflight"

    def load_materials(self):
        # 完整设备资料优先取设备表，其次取会话缓存；Cookie 仍从会话缓存恢复。
        from core.storage.accounts import device_profiles, protocol_sessions

        self.account_id = int(self.account.get("id") or 0)
        self.cached = {}
        try:
            self.cached = protocol_sessions.load_session(self.account_id, self.email) or {}
        except Exception:
            self.cached = {}
        remembered = {}
        try:
            remembered = device_profiles.load_profile(self.account_id, self.email) or {}
        except Exception:
            remembered = {}
        self.identity = self.entry._select_reset_identity(remembered, self.cached)

        self.session: self.entry.BrowserSession | None = None
        self.replay_snapshot = None
        self.replay_provenance = None
        self.remote_dispatched = False
        self.reset_response_accepted = False
        from core.accounts.liveness import service as live_service

        self.refresh_driver = live_service._resolve_refresh_driver(None, config_snapshot=self.refresh_config_snapshot)

    def note(self, stage: str, message: str, state: str = "running", **detail):
        self.active_stage = stage
        if callable(self.report):
            try:
                self.report(stage=stage, state=state, message=message, detail=detail or None)
            except (self.entry.CancellationRequested, self.entry.OperationCancelled, self.entry.OperationLeaseLost):
                raise
            except Exception:
                pass

    def persist_operation_evidence(self, observed) -> None:
        if not isinstance(observed, dict):
            return
        try:
            from core.accounts.device_capture import persist_captured_snapshot

            persist_captured_snapshot(self.account_id, self.email, observed)
        except (self.entry.CancellationRequested, self.entry.OperationCancelled, self.entry.OperationLeaseLost):
            raise
        except Exception as exc:
            # 证据保存失败不撤销已经确认的远端密码或替换原始业务错误。
            self.entry.logger.warning("[改密] 设备证据保存失败：type=%s", type(exc).__name__)

    def persist_error_evidence(self, exc) -> None:
        self.persist_operation_evidence(
            getattr(exc, "_device_operation_snapshot", None)
            or getattr(exc, "device_operation_snapshot", None)
            or getattr(exc, "device_snapshot", None)
        )

    def finish(self, auth: dict) -> dict:
        from core.storage.accounts import password_recovery as recovery_store

        self.entry._validate_reset_auth(self.account, self.email, auth)
        if self.recovery.checkpoint is None or self.recovery.checkpoint.state != "confirmed":
            password = self.recovery.checkpoint.password if self.recovery.checkpoint is not None else ""
            confirmed = self.recovery.confirm("password_change_response", completion_pending=True)
            if (
                confirmed != password
                or self.recovery.checkpoint is None
                or self.recovery.checkpoint.state != "confirmed"
            ):
                raise recovery_store.PasswordRecoveryError("confirmation_uncommitted")
            self.note(
                "login_password_result",
                "新密码已重新登录验证并写入本地",
                state="success",
                checkpoint="password_change_confirmed",
            )
        completed = self.entry._complete_reset(
            recovery=self.recovery,
            owner=self.owner,
            account=self.account,
            email=self.email,
            auth=auth,
            proxy=getattr(self.session, "proxy", None) or self.proxy,
            checkpoint=self.checkpoint,
            report=self.report,
        )
        return {
            **completed,
            "diagnostic": self.entry.reset_diagnostic(
                completed,
                submitted=self.remote_dispatched,
                accepted=self.reset_response_accepted,
            ),
        }

    def verify_candidate(self, password: str) -> dict:
        if self.replay_snapshot and self.replay_context["driver"] == "protocol_oss_2":
            from core.accounts.device_replay import authenticate_replayed_password

            self.note(
                "login_password",
                "正在使用原协议内核和候选新密码重新登录",
                driver="protocol_oss_2",
                checkpoint="password_change_verification",
            )
            verification = authenticate_replayed_password(
                self.email,
                password,
                account=self.account,
                snapshot=self.replay_snapshot,
                proxy=self.proxy,
                checkpoint=self.checkpoint,
            )
        else:
            selected_driver = "rust" if self.replay_snapshot else self.refresh_driver
            self.note(
                "login_password",
                "正在使用已保存的新密码重新登录",
                driver=REFRESH_AT_LEGACY_ALIASES.get(selected_driver, selected_driver),
                configured_driver=self.refresh_driver,
                checkpoint="password_change_verification",
            )
            verification = self.entry._run_password_verification(
                self.email,
                password,
                account=self.account,
                proxy=getattr(self.session, "proxy", None) or self.proxy,
                proxy_supplier=None if self.session is not None else self.proxy_supplier,
                identity={"device_snapshot": self.replay_snapshot} if self.replay_snapshot else self.identity,
                refresh_driver=selected_driver,
                checkpoint=self.checkpoint,
            )
        self.persist_operation_evidence(
            verification.get("_device_snapshot") or verification.get("_device_operation_snapshot")
            if isinstance(verification, dict)
            else None
        )
        return verification

    def mark_unknown(self) -> None:
        checkpoint_state = self.recovery.checkpoint
        if checkpoint_state is None or checkpoint_state.state != "started":
            return
        self.recovery.mark_unknown()

    def dispatched_fact(self) -> bool:
        """本 Run 的派发事实独立于此前候选的未知结果。"""
        return self.remote_dispatched

    def pending_unknown(self) -> bool:
        return self.prior_request_unknown

    def prepare_candidate(self, factory) -> str:
        return self.recovery.prepare(
            factory,
            **({"device_replay_provenance": self.replay_provenance} if self.replay_provenance is not None else {}),
        )

    def close(self):
        if self.session is not None:
            try:
                collector = getattr(self.session, "device_capture", None)
                if collector is not None:
                    self.persist_operation_evidence(
                        collector.snapshot(
                            device_id=self.session.device_id,
                            emulation=getattr(self.session, "replay_emulation", ""),
                            capture_kind="operation",
                            operation="password_reset",
                        )
                    )
            except Exception as exc:
                self.entry.logger.warning("[改密] 设备观察收尾失败：type=%s", type(exc).__name__)
            try:
                self.session.session.close()
            except Exception:
                pass
