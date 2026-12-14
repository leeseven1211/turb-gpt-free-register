"""CDP 正文读取回执与认证错误事实。"""
from __future__ import annotations

from core.registration.debug_bindings import api


class TargetResponseHandling:
    def _handle_response(self, message: dict) -> None:
        pending = self._pending.pop(int(message.get("id") or 0), None)
        if not pending:
            return
        if pending.get("traffic_coverage_start"):
            if message.get("error") and not self._coverage_failed:
                self._coverage_failed = True
                self.session.record_js_coverage({}, supported=False)
            return
        if pending.get("traffic_coverage"):
            self.session.record_js_coverage(message.get("result") or {}, supported=not bool(message.get("error")))
            self._coverage_ready.set()
            return
        request_id = str(pending.get("request_id") or "")
        record = self._requests.get(request_id)
        if pending.get("auth_error_only"):
            # 重定向会复用 requestId，旧正文不能归给后来的请求。
            if record is None or record.get("redirect_index", 0) != pending["redirect_index"]:
                return
            if api.time.monotonic() >= pending["deadline"]:
                self._finish_request(request_id, body_unavailable="auth_error_read_timeout")
                return
            result = message.get("result") or {}
            body = result.get("body")
            if not message.get("error") and isinstance(body, str):
                if result.get("base64Encoded"):
                    try:
                        body = api.base64.b64decode(body, validate=True) if len(body) <= 87384 else b""
                    except (ValueError, TypeError):
                        body = b""
                auth_error = api.auth_error_from_body(body)
                if auth_error:
                    record["auth_error"] = auth_error
                if (api.auth_submission_endpoint(record.get("url")) == "otp_resend"
                        and 200 <= int(record.get("status") or 0) < 300
                        and api.otp_resend_success_from_body(body)):
                    record["otp_resend_success"] = True
            self._finish_request(request_id, body_unavailable="auth_error_metadata_only")
            return
        result = message.get("result") or {}
        error = message.get("error")
        if error:
            self._finish_request(request_id, body_unavailable=str(error.get("message") or "cdp_error")[:300])
            return
        body = result.get("body")
        if result.get("base64Encoded") and body:
            try:
                body = api.base64.b64decode(body)
            except Exception:
                body = b""
        record = self._requests.get(request_id)
        if record is not None:
            # 复用已取得的正文补齐安全诊断；不新增读取或业务回执回调。
            session_diagnostic = api.is_auth_session_diagnostic(record.get("url"))
            status = record.get("status")
            eligible_status = (type(status) is int and 400 <= status < 600
                               and (not session_diagnostic or status == 404))
            resend_success_candidate = (
                api.auth_submission_endpoint(record.get("url")) == "otp_resend"
                and type(status) in {int, float} and 200 <= status < 300
            )
            mime = api.safe_response_headers({"content-type": record.get("mime_type")}).get("content-type")
            length = record.get("encoded_data_length")
            if (pending.get("capture_request_id") == record.get("capture_request_id")
                    and (eligible_status or resend_success_candidate)
                    and record.get("method") == ("GET" if session_diagnostic else "POST")
                    and (session_diagnostic or api.auth_submission_endpoint(record.get("url")))
                    and mime in {"application/json", "application/problem+json"}
                    and isinstance(length, (int, float)) and 0 <= length <= 65536):
                if eligible_status:
                    auth_error = api.auth_error_from_body(body)
                    if auth_error:
                        record["auth_error"] = auth_error
                if resend_success_candidate and api.otp_resend_success_from_body(body):
                    record["otp_resend_success"] = True
            safe_body, truncated = api._raw_body(body, str(record.get("mime_type") or ""))
            record["response_body"] = safe_body
            if truncated:
                record["response_body_truncated"] = True
        self._finish_request(request_id)
        return
