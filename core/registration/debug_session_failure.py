"""会话的错误分类、OTP 观测与最终上下文。"""
from __future__ import annotations

from typing import Any

from core.registration.debug_bindings import api


class SessionFailureEvidence:
    """会话的错误分类、OTP 观测与最终上下文。"""

    def _classify_error(self, reason: Any, *, result_summary: dict | None = None) -> dict[str, Any] | None:
        """单条事件分类是纯查询，不改写任务最终错误。"""
        try:
            from core.operations.errors import classify_task_error

            return classify_task_error(
                reason,
                stage=self.failure_stage or self.current_stage,
                task_type=str(self.job.get("job_type") or "registration"),
                error_code=str(self.job.get("error_code") or ""),
                result_summary=result_summary,
            )
        except Exception:
            return None

    def _classify_failure(self, reason: Any, *, driver: Any = None) -> dict[str, Any] | None:
        info = self._classify_error(reason)
        cause = api._pending_auth_failure_cause(
            list(self._failure_network_seen), self.failure_stage or self.current_stage,
        )
        code = str((info or {}).get("code") or "")
        snapshot = self.job.get("config_snapshot")
        snapshot = snapshot if isinstance(snapshot, dict) else {}
        roxy_email_symptom = (
            code == "email_submit_unconfirmed" and self.capture_mode == "full"
            and self.job.get("debug_enabled") is True
            and self.job.get("job_type") in {"registration", "registration_resume"}
            and (snapshot.get("registration_driver") or self.job.get("registration_driver")) == "roxy"
            and (self.failure_stage or self.current_stage) in {"submit_email", "auth_redirect"}
        )
        transport_symptom = code in {
            "email_submit_unconfirmed", "browser_stage_timeout", "email_transition_timeout",
        } or code.endswith("_receipt_missing")
        otp_wait_symptom = (
            self.job.get("job_type") in {"registration", "registration_resume"}
            and (self.failure_stage or self.current_stage) == "email_otp"
            and (code in {"", "unknown.unclassified", "browser_stage_timeout", "email_submit_unconfirmed",
                          "email_otp_failure_diagnostics_missing"}
                 or code.endswith("_receipt_missing")
                 or (code == "external.email" and api.re.search(r"(?<![\w])otp_request_unconfirmed(?![\w])", str(reason))))
        )
        # 密码页文案可能使用未覆盖的语言。只在失败诊断中采用同阶段最新的
        # 结构化拒绝原因，不改变登录分支、提交回执或任务的远端结果状态。
        password_page_symptom = (
            (self.failure_stage or self.current_stage) == "login_password"
            and code in {"", "unknown.unclassified", "password_page_error", "login_password_failure_diagnostics_missing"}
        )
        if ((cause == "auth_cloudflare_challenge" and (api._challenge_explains_error(info) or roxy_email_symptom))
                or (cause == "roxy_proxy_tunnel_failed" and transport_symptom)
                or (cause == "email_otp_code_rejected" and otp_wait_symptom)
                or (cause == "password_change_required" and password_page_symptom)):
            info = self._classify_error(reason, result_summary={"cause_code": cause}) or info
        with self._lock:
            observed_delivery = self._otp_delivery_request
            delivery = dict(observed_delivery or {})
        paired = None
        if driver is not None:
            from core.auth.browser.browser_submission import BrowserSubmissionReceipt

            receipt = getattr(driver, "_browser_submission_receipt", None)
            context = getattr(driver, "_registration_fact_context", None)
            current_key = delivery.get("key", ())
            paired = bool(
                isinstance(receipt, BrowserSubmissionReceipt)
                and receipt.stage == receipt.endpoint_kind == "otp_resend"
                and receipt.phase == "confirmed" and receipt.result == "success"
                and receipt.http_method == "POST" and type(receipt.http_status) is int
                and 200 <= receipt.http_status < 300
                and len(current_key) == 3 and receipt.request_binding == receipt.response_binding == current_key[:2]
                and receipt.dispatch_target_id == current_key[0]
                and isinstance(context, dict)
                and (context.get("job_id"), context.get("run_id"), context.get("execution_id"))
                == (self.job_id, self.run_id, self.execution_id)
            )
        with self._lock:
            # 配对读取期间可能开始下一次重发或阶段推进；只用仍为当前代的证据，
            # 并把核验与展示更新放在同一把锁内，不能复用已作废的副本。
            delivery = self._otp_delivery_request if self._otp_delivery_request is observed_delivery else None
            if delivery is not None and paired is not None:
                delivery["submission_confirmed"] = paired
            if (
                code == "external.email"
                and api.re.search(r"(?<![\w])otp_request_unconfirmed:\s*验证码请求缺少页面或网络确认", str(reason))
                and self.capture_mode == "full" and self.job.get("debug_enabled") is True
                and self.job.get("job_type") in {"registration", "registration_resume"}
                and (snapshot.get("registration_driver") or self.job.get("registration_driver")) == "roxy"
                and self.current_stage == self.failure_stage == "email_otp"
                and type(self.run_id) is int and self.run_id > 0 and bool(self.execution_id)
                and delivery is not None
                and delivery.get("context") == (self.job_id, self.run_id, self.execution_id)
                and delivery.get("stage") == "email_otp" and delivery.get("accepted") is True
                and delivery.get("submission_confirmed") is True
            ):
                refined = self._classify_error(reason, result_summary={"cause_code": "email_otp_no_mail"})
                if refined is not None:
                    info = {**refined, "otp_request_accepted": True}
            self.error_info = info
            return self.error_info

    def _observe_otp_delivery_request(self, record: dict, *, request_id: str, started_wall_time: Any) -> None:
        """旁路记住本 Run 最后认证请求，绝不改写浏览器提交回执或派发动作。"""
        endpoint = api._submission_endpoint_kind(record.get("url"))
        if self.capture_mode != "full" or not endpoint:
            return
        valid_started = (
            type(started_wall_time) in {int, float}
            and self._capture_started_wall_time <= started_wall_time <= api.time.time() + 1.0
        )
        with self._lock:
            previous = self._otp_delivery_request or {}
            if (valid_started and previous.get("started_wall_time") is not None
                    and started_wall_time < previous["started_wall_time"]):
                return
            self._otp_delivery_request = {
                "key": (record.get("target_id"), request_id, record.get("capture_request_id")),
                "context": (self.job_id, self.run_id, self.execution_id),
                "stage": api.normalize_stage(record.get("stage") or self.current_stage),
                "endpoint": endpoint, "method": record.get("method"),
                "started_wall_time": started_wall_time if valid_started else None,
                "accepted": False,
            }

    def _observe_otp_delivery_response(self, record: dict) -> None:
        """只接纳同一请求的明确业务成功，不把 HTTP 200 当作邮件已送达。"""
        with self._lock:
            current = self._otp_delivery_request
            if not current or current.get("completed") or current.get("key") != (
                record.get("target_id"), record.get("request_id"), record.get("capture_request_id"),
            ):
                return
            current["completed"] = True
            status = record.get("status")
            current["accepted"] = bool(
                current.get("started_wall_time") is not None
                and current.get("context") == (self.job_id, self.run_id, self.execution_id)
                and current.get("stage") == "email_otp" and current.get("endpoint") == "otp_resend"
                and current.get("method") == record.get("method") == "POST"
                and type(status) in {int, float} and 200 <= status < 300
                and not record.get("failure") and record.get("otp_resend_success") is True
                and api.otp_resend_success_from_body(record.get("response_body"))
            )

    def _error_payload(self, message: Any, *, stage: str | None = None, status: int = 0) -> dict[str, Any]:
        info = self._classify_error(message) if message else None
        payload = dict(info or {})
        payload["message"] = str(message or "")[:1000]
        if stage:
            payload["stage"] = api.normalize_stage(stage)
        if status:
            payload["http_status"] = int(status)
        return payload

    def _refresh_terminal_context(self) -> None:
        """Pick up attempt/run/evidence fields written while the run was active."""
        try:
            from core import db

            latest = db.get_job(self.job_id) or {}
        except Exception:
            return
        if not isinstance(latest, dict):
            return
        self.job.update(latest)
        context = latest.get("diagnostic_context") if isinstance(latest.get("diagnostic_context"), dict) else {}
        attempt_id = latest.get("attempt_id") or latest.get("registration_attempt_id") or context.get("attempt_id") or self.attempt_id
        run_id = latest.get("run_id") or latest.get("registration_run_id") or latest.get("active_run_id") or latest.get("last_run_id") or context.get("run_id") or self.run_id
        execution_id = latest.get("execution_id") or context.get("execution_id") or self.execution_id
        # B creates the Run after the legacy job row and intentionally keeps
        # ``registration_jobs`` as a compatibility table.  Resolve the Run by
        # its durable Attempt/job link only when IDs are absent; failures are
        # ignored so diagnostics remain independent of database availability.
        if attempt_id and not run_id:
            try:
                from core.storage import registration

                runs = registration.list_runs(int(attempt_id), limit=100)
                matching = [
                    row for row in runs
                    if int(row.get("job_id") or 0) == self.job_id
                    or (execution_id and str(row.get("execution_id") or "") == str(execution_id))
                ]
                candidate = (matching or runs or [None])[0]
                if candidate:
                    run_id = candidate.get("id") or candidate.get("run_id")
            except Exception:
                api.logger.debug("[Job %s][Debug] 解析 RegistrationRun 失败，继续使用已有诊断上下文", self.job_id, exc_info=True)
        latest_evidence = api._email_evidence_from_job(latest, context)
        if isinstance(self.email_evidence, dict) and isinstance(latest_evidence, dict):
            # Compatibility job rows may not carry the richer evidence that
            # was collected in memory during this run.  A missing DB value is
            # not a signal to erase that evidence; only concrete terminal
            # values should refresh the in-memory context.
            latest_evidence = {
                **self.email_evidence,
                **{key: value for key, value in latest_evidence.items() if value is not None},
            }
        self.update_context(
            attempt_id=attempt_id,
            run_id=run_id,
            execution_id=execution_id,
            last_confirmed_state=latest.get("last_confirmed_state") or context.get("last_confirmed_state") or self.last_confirmed_state,
            email_evidence=latest_evidence,
        )
