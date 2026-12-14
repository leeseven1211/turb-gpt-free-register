"""单个 Roxy 目标的 CDP 连接与请求生命周期。"""
from __future__ import annotations

from collections import OrderedDict, defaultdict, deque

from core.registration.debug_bindings import api
from core.registration.debug_cdp import RoxyCDPCollector
from core.registration.debug_cdp_responses import TargetResponseHandling
from core.registration.debug_cdp_requests import TargetRequestHandling
from core.registration.debug_cdp_events import TargetEventHandling


class _RoxyTargetCollector(TargetResponseHandling, TargetRequestHandling, TargetEventHandling):
    def __init__(self, owner: "RoxyCDPCollector", target_id: str, ws_url: str, target_type: str):
        self.owner = owner
        self.session = owner.session
        self.target_id = target_id
        self.ws_url = ws_url
        self.target_type = target_type
        self._thread = api.threading.Thread(target=self._run, name=f"debug-cdp-{self.session.job_id}-{target_id[:6]}", daemon=True)
        self._stop = api.threading.Event()
        self._ws = None
        self._send_lock = api.threading.Lock()
        self._command_id = 0
        self._pending: dict[int, dict] = {}
        self._requests: dict[str, dict] = {}
        # 只保留有限条安全头及配对元数据，接住早到或请求结束后迟到的补充头。
        self._summary_response_records: OrderedDict[str, dict] = api.OrderedDict()
        self._redirect_seq: defaultdict[str, int] = api.defaultdict(int)
        self._coverage_ready = api.threading.Event()
        self._coverage_failed = False

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        if getattr(self.session, "js_coverage_enabled", False) and self._ws is not None and not self._coverage_failed:
            try:
                self._send("Profiler.takePreciseCoverage", pending={"traffic_coverage": True})
                coverage_deadline = getattr(self.owner, "_coverage_stop_deadline", api.time.monotonic() + 1.5)
                if not self._coverage_ready.wait(max(0.0, min(1.5, coverage_deadline - api.time.monotonic()))):
                    self.session.record_js_coverage({}, supported=False)
                self._send("Profiler.stopPreciseCoverage")
                self._send("Profiler.disable")
            except Exception:
                self.session.record_js_coverage({}, supported=False)
        self._stop.set()
        try:
            if self._ws is not None:
                self._ws.close()
        except Exception:
            pass
        self._thread.join(timeout=3)

    def _send(self, method: str, params: dict | None = None, pending: dict | None = None) -> None:
        if self._ws is None:
            return
        with self._send_lock:
            self._command_id += 1
            command_id = self._command_id
            if pending:
                self._pending[command_id] = pending
            self._ws.send(api.json.dumps({"id": command_id, "method": method, "params": params or {}}))

    def _run(self) -> None:
        try:
            import websocket
            self._ws = websocket.create_connection(self.ws_url, timeout=2, suppress_origin=True)
            self._ws.settimeout(1)
            self._send("Network.enable", {
                "maxTotalBufferSize": 100 * 1024 * 1024,
                "maxResourceBufferSize": 4 * 1024 * 1024,
                "maxPostDataSize": 1024 * 1024,
            })
            self._send("Runtime.enable")
            self._send("Log.enable")
            if getattr(self.session, "js_coverage_enabled", False):
                self.session.diagnostics.target_started()
                self._send("Profiler.enable", pending={"traffic_coverage_start": True})
                self._send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True}, pending={"traffic_coverage_start": True})
            while not self._stop.is_set():
                self._expire_auth_error_reads()
                try:
                    raw = self._ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if not raw:
                    break
                try:
                    self._handle(api.json.loads(raw))
                except Exception as exc:
                    self.session.record({"kind": "capture_warning", "target_id": self.target_id, "error": f"{type(exc).__name__}: {exc}"})
        except Exception as exc:
            if not self._stop.is_set():
                self.session.record({
                    "kind": "capture_warning",
                    "reason": "roxy_cdp_target_failed",
                    "target_id": self.target_id,
                    "target_type": self.target_type,
                    "error": f"{type(exc).__name__}: {exc}",
                })
        finally:
            self._finish_open_requests()

    def _finish_open_requests(self) -> None:
        for request_id, record in list(self._requests.items()):
            # 已 loadingFinished 的请求只缺诊断正文，窗口关闭不能改写成网络失败。
            failure = "" if record.get("_auth_error_body_pending") else "target_closed"
            self._finish_request(request_id, failure=failure, body_unavailable="target_closed")

    def _request_key(self, request_id: str) -> str:
        return f"{self.target_id}:{request_id}:{self._redirect_seq[request_id]}"

    def _remember_summary_response(self, request_id: str, record: dict) -> None:
        self._summary_response_records[request_id] = record
        self._summary_response_records.move_to_end(request_id)
        while len(self._summary_response_records) > 40:
            self._summary_response_records.popitem(last=False)

    @staticmethod
    def _merge_summary_response_headers(record: dict, headers: object) -> None:
        record["response_headers"] = {
            **record.get("response_headers", {}), **api.safe_response_headers(headers),
        }
        record["response_headers_observed"] = bool(
            record.get("response_headers_observed") or isinstance(headers, dict)
        )

    def _expire_auth_error_reads(self) -> None:
        """诊断正文最多等待两秒，CDP 不回包也不能拖延业务回执。"""
        for command_id, pending in list(self._pending.items()):
            if not pending.get("auth_error_only") or api.time.monotonic() < pending["deadline"]:
                continue
            self._pending.pop(command_id, None)
            request_id = pending["request_id"]
            record = self._requests.get(request_id)
            if record is not None and record.get("redirect_index", 0) == pending["redirect_index"]:
                self._finish_request(request_id, body_unavailable="auth_error_read_timeout")

    def _should_read_auth_error(self, record: dict) -> bool:
        if not getattr(self.session, "summary_only", False):
            return False
        session_diagnostic = api.is_auth_session_diagnostic(record.get("url"))
        observer = "auth_diagnostic_observer" if session_diagnostic else "submission_observer"
        if not callable(getattr(self.session, observer, None)):
            return False
        if record.get("method") != ("GET" if session_diagnostic else "POST"):
            return False
        if not session_diagnostic and not api.auth_submission_endpoint(record.get("url")):
            return False
        try:
            status, length = int(record.get("status") or 0), float(record.get("encoded_data_length") or 0)
        except (TypeError, ValueError, OverflowError):
            return False
        if session_diagnostic and status != 404:
            return False
        mime = record.get("response_headers", {}).get("content-type") or record.get("mime_type")
        # 重发只有明确 success:true 才能收口；共用已有的限时元数据读取，
        # 不开启正文抓包，也不改变业务请求、页面等待或重试。
        resend_success_candidate = (api.auth_submission_endpoint(record.get("url")) == "otp_resend"
                                    and 200 <= status < 300)
        return (400 <= status < 600 or resend_success_candidate) and 0 <= length <= 65536 and mime in {
            "application/json", "application/problem+json",
        }

    def _finish_request(self, request_id: str, *, failure: str = "", body_unavailable: str = "") -> None:
        record = self._requests.pop(str(request_id or ""), None)
        if not record:
            return
        # summary_only 也需要同一 target 内的 requestId 做提交请求/响应配对；
        # 该 ID 只存于本次 CDP 回调，不进入 traffic summary 或提交事实。
        record.setdefault("request_id", str(request_id or ""))
        record.setdefault("target_id", self.target_id)
        record.pop("_auth_error_body_pending", None)
        record.pop("started_monotonic", None)
        if failure:
            record["failure"] = str(failure)[:500]
        if body_unavailable and "response_body" not in record:
            record["response_body_omitted"] = body_unavailable
        cache = getattr(self.owner, "public_asset_cache", None)
        if cache is not None:
            try:
                source = cache.request_source(str(request_id), target_id=self.target_id)
                if source in {"local", "unknown"}:
                    record["cache_source"] = source
            except Exception:
                api.logger.debug("公共静态缓存来源识别失败", exc_info=True)
        if getattr(self.session, "summary_only", False):
            self._remember_summary_response(str(request_id), {
                key: record[key] for key in (
                    "request_id", "target_id", "redirect_index", "url", "method", "resource_type", "status",
                    "response_headers", "response_headers_observed", "duration_ms", "failure", "auth_error",
                ) if key in record
            })
        self.session.record_network(record)
