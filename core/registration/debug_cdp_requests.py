"""CDP 请求创建、重定向与提交事实。"""
from __future__ import annotations

from core.registration.debug_bindings import api


class TargetRequestHandling:
    def _request_will_be_sent(self, params: dict) -> None:
        request_id = str(params.get("requestId") or "")
        if params.get("redirectResponse"):
            if request_id in self._requests:
                redirect = params.get("redirectResponse") or {}
                current = self._requests[request_id]
                current.update({
                    "status": redirect.get("status"),
                    "redirect": True,
                })
                if getattr(self.session, "summary_only", False):
                    self._merge_summary_response_headers(current, redirect.get("headers"))
                else:
                    current["response_headers"] = api._raw_headers(redirect.get("headers") or {})
                self._finish_request(request_id, body_unavailable="redirect")
            # 采集中途接入时也可能先看到新跳，不能把上一跳补充头配给它。
            self._redirect_seq[request_id] += 1
            self._summary_response_records.pop(request_id, None)
        request = params.get("request") or {}
        if getattr(self.session, "summary_only", False):
            post_data = request.get("postData")
            self._requests[request_id] = {
                "request_id": request_id,
                "target_id": self.target_id,
                "redirect_index": self._redirect_seq[request_id],
                "started_monotonic": params.get("timestamp"),
                "started_wall_time": params.get("wallTime"),
                "method": request.get("method"),
                "request_body_bytes": len(str(post_data).encode("utf-8")) if post_data is not None else 0,
                "url": api._raw_url(request.get("url")),
                "resource_type": params.get("type"),
            }
            pending_headers = self._summary_response_records.pop(request_id, None)
            if pending_headers and not pending_headers.get("url") and not self._redirect_seq[request_id]:
                self._requests[request_id].update(pending_headers)
            observe_submission = getattr(self.session, "_observe_submission", None)
            if callable(observe_submission):
                # 请求与响应复用相同的端点、方法与元数据白名单。
                observe_submission(self._requests[request_id])
            else:
                observer = getattr(self.session, "submission_observer", None)
                if not callable(observer):
                    return
                try:
                    endpoint_kind = api._submission_endpoint_kind(request.get("url"))
                    if not endpoint_kind:
                        return
                    http_method = str(request.get("method") or "").strip().upper()
                    expected_method = "GET" if endpoint_kind == "nextauth_csrf" else "POST"
                    if http_method != expected_method:
                        return
                    observer({
                        "endpoint_kind": endpoint_kind,
                        "http_method": http_method,
                        "request": True,
                        "request_id": request_id,
                        "target_id": self.target_id,
                        **({"started_wall_time": params.get("wallTime")}
                           if endpoint_kind == "password_submit" else {}),
                    })
                except Exception:
                    api.logger.debug("[Debug] 认证请求事实分发失败", exc_info=True)
            return
        post_body, post_truncated = api._raw_body(request.get("postData"), str((request.get("headers") or {}).get("content-type") or ""))
        self._requests[request_id] = {
            "capture_request_id": self._request_key(request_id),
            "target_id": self.target_id,
            "target_type": self.target_type,
            "stage": self.session.current_stage,
            "started_at": api._now_iso(),
            "started_monotonic": params.get("timestamp"),
            "method": request.get("method"),
            "url": api._raw_url(request.get("url")),
            "resource_type": params.get("type"),
            "request_headers": api._raw_headers(request.get("headers") or {}),
            "request_body": post_body,
            "request_body_truncated": post_truncated,
            "initiator": params.get("initiator") or {},
            "document_url": api._raw_url(params.get("documentURL")),
        }
        observe_delivery = getattr(self.session, "_observe_otp_delivery_request", None)
        if callable(observe_delivery):
            observe_delivery(self._requests[request_id], request_id=request_id, started_wall_time=params.get("wallTime"))
