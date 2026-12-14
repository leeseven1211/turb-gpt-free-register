"""CDP 网络、WebSocket 与页面事件分发。"""
from __future__ import annotations

from core.registration.debug_bindings import api


class TargetEventHandling:
    def _handle(self, message: dict) -> None:
        if "id" in message:
            self._handle_response(message)
            return
        method = str(message.get("method") or "")
        params = message.get("params") or {}
        if method == "Network.requestWillBeSent":
            self._request_will_be_sent(params)
            return
        if method == "Network.requestWillBeSentExtraInfo":
            request_id = str(params.get("requestId") or "")
            if request_id in self._requests and not getattr(self.session, "summary_only", False):
                self._requests[request_id]["request_headers"] = api._raw_headers(params.get("headers") or {})
        elif method == "Network.responseReceived":
            request_id = str(params.get("requestId") or "")
            record = self._requests.get(request_id)
            if record is None:
                return
            response = params.get("response") or {}
            if response.get("fromDiskCache") or response.get("fromPrefetchCache"):
                record["cache_source"] = "native"
            if getattr(self.session, "summary_only", False):
                record["status"] = response.get("status", record.get("status"))
                self._merge_summary_response_headers(record, response.get("headers"))
                record["mime_type"] = api.safe_response_headers({"content-type": response.get("mimeType")}).get("content-type", "")
                # 响应头已到、响应体仍挂起时也留下观测，不能等 loadingFinished 才记录状态。
                observe = getattr(self.session, "_observe_auth_diagnostic", None)
                if callable(observe):
                    observe(record, phase="response")
                return
            record.update({
                "status": response.get("status"),
                "status_text": response.get("statusText"),
                "mime_type": response.get("mimeType"),
                "response_headers": api._raw_headers(response.get("headers") or {}),
                "protocol": response.get("protocol"),
                "remote_ip": response.get("remoteIPAddress"),
                "remote_port": response.get("remotePort"),
                "from_disk_cache": bool(response.get("fromDiskCache")),
                "from_service_worker": bool(response.get("fromServiceWorker")),
                "timing": response.get("timing") or {},
            })
        elif method == "Network.requestServedFromCache":
            record = self._requests.get(str(params.get("requestId") or ""))
            if record is not None:
                record["cache_source"] = "native"
        elif method == "Network.responseReceivedExtraInfo":
            request_id = str(params.get("requestId") or "")
            if getattr(self.session, "summary_only", False):
                # 重定向复用 requestId，迟到的头无法可靠归到某一跳。
                # 此时只采用各跳 responseReceived 自带的头，避免错误归因。
                if self._redirect_seq[request_id]:
                    return
                active = self._requests.get(request_id)
                record = active if active is not None else self._summary_response_records.get(request_id)
                if record is None:
                    record = {}
                self._merge_summary_response_headers(record, params.get("headers"))
                if record.get("status") is None:
                    record["status"] = params.get("statusCode")
                if active is None:
                    self._remember_summary_response(request_id, record)
                observe = getattr(self.session, "_observe_auth_diagnostic", None)
                if record.get("url") and callable(observe):
                    observe(record, phase="response" if active is not None else "complete")
            elif request_id in self._requests:
                self._requests[request_id]["response_headers"] = api._raw_headers(params.get("headers") or {})
        elif method == "Network.loadingFinished":
            request_id = str(params.get("requestId") or "")
            record = self._requests.get(request_id)
            if record is None:
                return
            record["encoded_data_length"] = params.get("encodedDataLength")
            started = record.get("started_monotonic")
            if started is not None and params.get("timestamp") is not None:
                record["duration_ms"] = round(max(0.0, float(params["timestamp"]) - float(started)) * 1000, 2)
            mime = str(record.get("mime_type") or "").lower()
            capture_body = any(marker in mime for marker in ("json", "text/", "html", "xml", "javascript", "x-www-form-urlencoded"))
            if self._should_read_auth_error(record):
                record["_auth_error_body_pending"] = True
                self._send("Network.getResponseBody", {"requestId": request_id}, {
                    "request_id": request_id, "auth_error_only": True,
                    "redirect_index": record.get("redirect_index", 0), "deadline": api.time.monotonic() + 2.0,
                })
            elif capture_body and self.session.body_capture_enabled:
                self._send("Network.getResponseBody", {"requestId": request_id}, {
                    "request_id": request_id, "capture_request_id": record.get("capture_request_id"),
                })
            else:
                self._finish_request(request_id, body_unavailable="binary_or_disabled")
        elif method == "Network.loadingFailed":
            request_id = str(params.get("requestId") or "")
            data_saver = getattr(self.owner, "data_saver", None)
            if data_saver is not None:
                try:
                    data_saver.observe_cdp_event(
                        method,
                        params,
                        self._requests.get(request_id) or {},
                    )
                except Exception:
                    api.logger.debug("Roxy 省流量拦截事件统计失败", exc_info=True)
            self._finish_request(
                request_id,
                failure=str(params.get("errorText") or "network_failed")[:500],
                body_unavailable="loading_failed",
            )
        elif method == "Network.webSocketCreated":
            self.session.record({"kind": "websocket_open", "target_id": self.target_id, "url": api._raw_url(params.get("url"))})
        elif method in {"Network.webSocketFrameSent", "Network.webSocketFrameReceived"}:
            response = params.get("response") or {}
            if getattr(self.session, "summary_only", False):
                payload_data = response.get("payloadData")
                self.session.websocket_frame_count += 1
                self.session.record({
                    "kind": "websocket_frame",
                    "direction": "sent" if method.endswith("Sent") else "received",
                    "payload_bytes": len(str(payload_data).encode("utf-8")) if payload_data is not None else 0,
                })
                return
            payload, truncated = api._raw_body(response.get("payloadData"), "text/plain")
            self.session.websocket_frame_count += 1
            self.session.record({
                "kind": "websocket_frame",
                "target_id": self.target_id,
                "direction": "sent" if method.endswith("Sent") else "received",
                "opcode": response.get("opcode"),
                "payload": payload,
                "truncated": truncated,
            })
        elif method == "Network.webSocketClosed":
            self.session.record({"kind": "websocket_close", "target_id": self.target_id})
        elif method == "Runtime.exceptionThrown":
            details = params.get("exceptionDetails") or {}
            self.session.record({
                "kind": "page_error",
                "target_id": self.target_id,
                "text": str(details.get("text") or "")[:2000],
                "url": api._raw_url(details.get("url")),
                "line": details.get("lineNumber"),
                "column": details.get("columnNumber"),
            })
        elif method == "Log.entryAdded":
            entry = params.get("entry") or {}
            if str(entry.get("level") or "").lower() in {"error", "warning"}:
                self.session.record({
                    "kind": "console",
                    "target_id": self.target_id,
                    "level": entry.get("level"),
                    "source": entry.get("source"),
                    "url": api._raw_url(entry.get("url")),
                    "text": str(entry.get("text") or "")[:4000],
                })
