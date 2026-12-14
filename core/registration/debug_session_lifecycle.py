"""会话的失败暂停、释放与最终提交。"""
from __future__ import annotations

from typing import Any

from core.registration.debug_bindings import api


class SessionLifecycle:
    """会话的失败暂停、释放与最终提交。"""

    def pause_failure(self, driver: Any, reason: str) -> str:
        """在 Roxy 最终失败、进入 finally 清理之前保留现场。"""
        self.trigger_stage = api.normalize_stage(self.current_stage)
        self.failure_stage = api.normalize_stage(self.current_stage)
        self._refresh_terminal_context()
        if self.capture_mode == "failure_only":
            self.failure_captured = True
            error_info = self._classify_failure(reason)
            if driver is not None:
                self.capture_page_snapshot(driver, reason)
            else:
                # 协议驱动或浏览器尚未启动时仍落盘失败请求元数据和错误原因。
                self._start_capture()
                category = self._failure_category(
                    reason, {"failure_stage": self.failure_stage, "error_info": error_info or {}},
                    list(self._failure_network_seen),
                )
                self.failure_category = category
                self.record({
                    "kind": "failure_diagnostics",
                    "reason": str(reason or "")[:1000],
                    "failure_category": category,
                    "failure_category_label": self._failure_category_label(category),
                    "page_snapshot": False,
                    "network_error_observed": bool(self.network_error_observed),
                    "error_info": error_info or {},
                    "error": error_info or {"message": str(reason or "")[:1000]},
                    **self._context_fields(),
                })
            self.debug_state = "captured"
            self._patch_job(
                failure_diagnostics_state="captured",
                failure_diagnostics_failure_reason=str(reason or "")[:1000],
                failure_diagnostics_category=self.failure_category or "unknown",
                failure_diagnostics_category_label=self._failure_category_label(self.failure_category),
                failure_diagnostics_summary=self.summary(),
            )
            api.logger.info(
                "[Job %s][FailureDiagnostics] 已保存失败现场：category=%s artifact=%s",
                self.job_id,
                self.failure_category or "unknown",
                self.artifact_dir,
            )
            return self.debug_state
        self.capture_page_snapshot(driver, reason)
        if driver is None and not self._collectors:
            self.debug_state = "hold_skipped"
            self.record({"kind": "debug_hold_skipped", "reason": "no_browser_or_cdp_target"})
            self._patch_job(debug_state=self.debug_state, debug_pause_reason="失败时没有可保留的浏览器现场")
            return self.debug_state
        max_held = max(0, int(getattr(api._cfg, "REGISTRATION_DEBUG_MAX_HELD_SESSIONS", 16) or 16))
        timeout = max(1, int(getattr(api._cfg, "REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS", 1800) or 1800))
        deadline = api.datetime.now().astimezone() + api.timedelta(seconds=timeout)
        with api._ACTIVE_LOCK:
            held = sum(1 for session in api._ACTIVE.values() if session.debug_state == "paused")
            if max_held and held >= max_held:
                self.debug_state = "hold_skipped"
            else:
                # 在同一把锁内完成计数和占位，避免多并发任务同时越过现场上限。
                # 同一任务换线后可能再次失败，上一轮释放不能跳过新的失败现场。
                self._release_event.clear()
                self.release_action = ""
                self.debug_state = "paused"
        if self.debug_state == "hold_skipped":
            self.record({"kind": "debug_hold_skipped", "reason": "held_session_limit", "limit": max_held})
            self._patch_job(debug_state=self.debug_state, debug_pause_reason="保留现场数量已达上限")
            return self.debug_state
        self.pause_reason = str(reason or "")[:1000]
        self.paused_at = api._now_iso()
        self.hold_until = deadline.isoformat(timespec="seconds")
        self.record({"kind": "debug_paused", "captured_at": self.paused_at, "reason": self.pause_reason, "hold_until": self.hold_until})
        self._patch_job(
            debug_state="paused",
            debug_paused_at=self.paused_at,
            debug_pause_reason=self.pause_reason,
            debug_hold_until=self.hold_until,
            debug_capture_summary=self.summary(),
        )
        api.logger.warning(
            "[Job %s][Debug] 注册失败现场已暂停保留，最晚到 %s；可在 WebUI 结束调试或停止任务",
            self.job_id,
            self.hold_until,
        )

        from core.registration.admission import mark_execution_state

        mark_execution_state("debug_hold")
        try:
            while api.datetime.now().astimezone() < deadline:
                if self._release_event.wait(timeout=1.0):
                    break
                try:
                    from core.registration.service import is_stop_requested
                    if is_stop_requested(self.job_id):
                        self.release_action = "stop"
                        break
                except Exception:
                    pass
        finally:
            mark_execution_state("cleaning")

        if self.release_action == "stop":
            state = "stopped"
        elif self._release_event.is_set():
            state = "released"
        else:
            state = "expired"
        self.debug_state = state
        self.record({"kind": "debug_released", "action": self.release_action or state})
        self._patch_job(debug_state=state, debug_released_at=api._now_iso(), debug_capture_summary=self.summary())
        return state

    def release(self, action: str = "finish") -> dict:
        if self.debug_state != "paused":
            return {"ok": False, "error": "任务当前没有暂停中的调试现场", "state": self.debug_state}
        self.release_action = str(action or "finish")[:40]
        self._release_event.set()
        return {"ok": True, "job_id": self.job_id, "state": "releasing", "action": self.release_action}

    def summary(self) -> dict:
        return {
            "state": self.debug_state,
            "capture_mode": self.capture_mode,
            "captured": bool(self.capture_started),
            "request_count": int(self.request_count),
            "failed_count": int(self.failed_count),
            "http_error_count": int(self.http_error_count),
            "data_saver_blocked_count": int(self.data_saver_blocked_count),
            "websocket_frame_count": int(self.websocket_frame_count),
            "dropped_event_count": int(self.dropped_event_count),
            "body_bytes_saved": int(self.body_bytes_saved),
            "body_capture_enabled": bool(self.body_capture_enabled),
            "hold_until": self.hold_until,
            "artifact_dir": str(self.artifact_dir),
            "job_id": self.job_id,
            "attempt_id": self.attempt_id,
            "run_id": self.run_id,
            "execution_id": self.execution_id,
            "trigger_stage": self.trigger_stage,
            "last_confirmed_state": self.last_confirmed_state,
            "failure_stage": self.failure_stage,
            "network_error_observed": bool(self.network_error_observed),
            "email_evidence": self.email_evidence,
            "stage_timings": list(self._stage_timings),
            "error_info": self.error_info or {},
        }

    def finalize(self, status: str = "") -> None:
        if self._closed.is_set():
            return
        terminal_status = str(status or "").strip().lower()
        unknown_state = str(self.last_confirmed_state or self.job.get("last_confirmed_state") or "").upper() == "UNKNOWN"
        should_capture = terminal_status in {"failed", "partial_success", "unknown"} or unknown_state
        if should_capture:
            self._refresh_terminal_context()
        if self.capture_mode == "failure_only" and should_capture and not self.capture_started:
            # Core failure normally calls capture_current_failure first.  This
            # fallback covers partial_success, post-processing failure and an
            # UNKNOWN remote state that exits without an exception callback.
            self.failure_captured = True
            self.trigger_stage = api.normalize_stage(self.current_stage)
            self.failure_stage = api.normalize_stage(self.current_stage or self.job.get("progress_stage"))
            reason = self.job.get("error") or self.job.get("error_message") or terminal_status or "unknown"
            error_info = self._classify_failure(reason)
            self.failure_category = self._failure_category(
                str(reason), {"failure_stage": self.failure_stage, "error_info": error_info or {}},
                list(self._failure_network_seen),
            )
            self._start_capture()
            self.record({
                "kind": "failure_diagnostics",
                "reason": str(reason)[:1000],
                "failure_category": self.failure_category,
                "failure_category_label": self._failure_category_label(self.failure_category),
                "trigger": "terminal_status",
                "status": terminal_status,
                "network_error_observed": bool(self.network_error_observed),
                "error_info": error_info or {},
                "error": error_info or {"message": str(reason)[:1000]},
                **self._context_fields(),
            })
        if not self.capture_started:
            self._closed.set()
            with api._ACTIVE_LOCK:
                api._ACTIVE.pop(self.job_id, None)
            return
        for collector in self._collectors:
            try:
                collector.stop()
            except Exception:
                api.logger.exception("[Job %s][Debug] 停止抓包采集器失败", self.job_id)
        self._finish_stage(self.current_stage, state=getattr(self, "_stage_state", {}).get(self.current_stage, terminal_status or "success"))
        self.debug_state = "completed" if self.debug_state not in {"expired", "stopped"} else self.debug_state
        self.record({"kind": "capture_finished", "status": status, "summary": self.summary()})
        try:
            if self._writer is not None:
                self._queue.put(api._SENTINEL, timeout=2)
                self._writer.join(timeout=10)
        except Exception:
            api.logger.exception("[Job %s][Debug] 等待抓包写入完成失败", self.job_id)
        self._closed.set()
        summary = self.summary()
        manifest = {
            "job_id": self.job_id,
            "job_uuid": self.job_uuid,
            "batch_id": self.batch_id,
            "capture_mode": self.capture_mode,
            "started_at": self.started_at,
            "finished_at": api._now_iso(),
            "status": status,
            "failure_category": self.failure_category,
            **self._context_fields(),
            "summary": summary,
            "files": {
                "network": self.events_path.name if self.events_path.exists() else "",
                "screenshot": self.snapshot_path.name if self.snapshot_path.exists() else "",
                "page_state": self.page_state_path.name if self.page_state_path.exists() else "",
            },
        }
        try:
            self.manifest_path.write_text(api.json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            api.logger.exception("[Job %s][Debug] 写入 manifest 失败", self.job_id)
        self._patch_job(
            **(
                {
                    "debug_state": self.debug_state,
                    "debug_capture_completed_at": api._now_iso(),
                    "debug_capture_summary": summary,
                }
                if self.capture_mode == "full"
                else {
                    "failure_diagnostics_state": self.debug_state,
                    "failure_diagnostics_capture_completed_at": api._now_iso(),
                    "failure_diagnostics_summary": summary,
                }
            ),
        )
        with api._ACTIVE_LOCK:
            api._ACTIVE.pop(self.job_id, None)
