"""会话的页面状态与浏览器失败快照。"""
from __future__ import annotations

from typing import Any

from core.registration.debug_bindings import api


class SessionPageSnapshot:
    """会话的页面状态与浏览器失败快照。"""

    @staticmethod
    def _failure_category(reason: str, state: dict, network: list[dict] | None = None) -> str:
        """把失败现场归到稳定的排查分类，原始异常仍保留在任务日志中。"""
        text = str(reason or "").lower()
        url = str(state.get("url") or "").lower()
        dom = state.get("dom") if isinstance(state.get("dom"), dict) else {}
        meaningful_network = [item for item in (network or []) if not api._is_expected_data_saver_failure(item)]
        if api._pending_auth_failure_cause(meaningful_network, str(state.get("failure_stage") or "")) == "auth_cloudflare_challenge":
            info = state.get("error_info")
            if not isinstance(info, dict) or not info:
                from core.operations.errors import classify_task_error

                info = classify_task_error(reason, task_type="registration")
            if api._challenge_explains_error(info) or (info or {}).get("code") == "auth_cloudflare_challenge":
                return "challenge_or_captcha"
        if any(item.get("failure") for item in meaningful_network) or any(
            marker in text for marker in ("proxy", "tunnel", "connection", "chrome-error")
        ):
            return "network_or_proxy"
        if "cloudflare" in text or "challenge" in text or "captcha" in text:
            return "challenge_or_captcha"
        if "chatgpt.com/auth" in url and not int(dom.get("input_count") or 0) and not int(dom.get("action_count") or 0):
            return "page_not_hydrated"
        if "找不到" in str(reason or "") or "not found" in text or "missing" in text:
            return "element_not_found"
        if any(int(item.get("status") or 0) >= 400 for item in meaningful_network):
            return "upstream_http_error"
        if "sentinelrs" in text or "sentinel-rs" in text:
            # 内核失败已经有自己的固定原因码；分类只标注证据来源。
            info = state.get("error_info")
            info = info if isinstance(info, dict) else {}
            if info.get("cause_code") == "sentinel_rs_otp_timeout":
                return "otp_not_received"
            return "kernel_failure"
        return "unknown"

    @staticmethod
    def _failure_category_label(category: str) -> str:
        return api._FAILURE_CATEGORY_LABELS.get(str(category or ""), api._FAILURE_CATEGORY_LABELS["unknown"])

    @staticmethod
    def _browser_logs(driver: Any) -> list[dict]:
        if driver is None or not hasattr(driver, "get_log"):
            return []
        try:
            rows = driver.get_log("browser") or []
        except Exception:
            return []
        out = []
        for row in rows[:100]:
            if isinstance(row, dict):
                out.append({
                    "level": str(row.get("level") or "")[:40],
                    "message": str(row.get("message") or "")[:2000],
                    "timestamp": row.get("timestamp"),
                })
            else:
                out.append({"message": str(row)[:2000]})
        return out

    def capture_page_snapshot(self, driver: Any, reason: str) -> None:
        if driver is None:
            return
        self._start_capture()
        try:
            driver.save_screenshot(str(self.snapshot_path))
        except Exception as exc:
            self.record({"kind": "snapshot_error", "operation": "screenshot", "error": f"{type(exc).__name__}: {exc}"})
        try:
            raw = driver.execute_script(
                """return (function() {
                  const visible = el => {
                    if (!el) return false;
                    const style = window.getComputedStyle(el);
                    const rect = el.getBoundingClientRect();
                    return style.display !== 'none' && style.visibility !== 'hidden' &&
                      rect.width > 0 && rect.height > 0;
                  };
                  const text = el => String(el.innerText || el.value || el.getAttribute('aria-label') || '').trim().slice(0, 240);
                  const describe = el => {
                    const type = el.getAttribute('type') || '';
                    const autocomplete = String(el.getAttribute('autocomplete') || '').toLowerCase();
                    const secretInput = type.toLowerCase() === 'password' || autocomplete.includes('password');
                    return ({
                    tag: el.tagName || '',
                    type,
                    name: el.getAttribute('name') || '',
                    id: el.id || '',
                    placeholder: el.getAttribute('placeholder') || '',
                    aria: el.getAttribute('aria-label') || '',
                    text: secretInput ? '<redacted:password>' : text(el),
                    disabled: !!el.disabled,
                  });};
                  const inputs = Array.from(document.querySelectorAll('input,textarea,select')).filter(visible);
                  const actions = Array.from(document.querySelectorAll('button,a,[role="button"],input[type="submit"]')).filter(visible);
                  const resources = (performance.getEntriesByType('resource') || []).map(entry => ({
                    name: entry.name || '',
                    initiatorType: entry.initiatorType || '',
                    duration: entry.duration || 0,
                    transferSize: entry.transferSize || 0,
                    encodedBodySize: entry.encodedBodySize || 0,
                    decodedBodySize: entry.decodedBodySize || 0,
                    responseStatus: entry.responseStatus || 0,
                  }));
                  const navigation = performance.getEntriesByType('navigation')[0] || {};
                  return {
                    url: location.href,
                    title: document.title || '',
                    readyState: document.readyState || '',
                    bodyText: (document.body && document.body.innerText || '').slice(0, 50000),
                    htmlLength: (document.documentElement && document.documentElement.outerHTML || '').length,
                    dom: {
                      input_count: inputs.length,
                      inputs: inputs.slice(0, 50).map(describe),
                      action_count: actions.length,
                      actions: actions.slice(0, 80).map(describe),
                    },
                    resources: resources,
                    navigation: {
                      domContentLoaded: navigation.domContentLoadedEventEnd || 0,
                      loadEventEnd: navigation.loadEventEnd || 0,
                      responseEnd: navigation.responseEnd || 0,
                      transferSize: navigation.transferSize || 0,
                    },
                  };
                })();"""
            ) or {}
            raw_dom = raw.get("dom") if isinstance(raw.get("dom"), dict) else {}
            inputs = []
            for item in (raw_dom.get("inputs") or [])[:50]:
                if not isinstance(item, dict):
                    continue
                sanitized = dict(item)
                input_type = str(sanitized.get("type") or "").lower()
                autocomplete = str(sanitized.get("autocomplete") or "").lower()
                if input_type == "password" or "password" in autocomplete:
                    sanitized["text"] = "<redacted:password>"
                    sanitized.pop("value", None)
                inputs.append(sanitized)
            dom = {
                "input_count": int(raw_dom.get("input_count") or 0),
                "inputs": inputs,
                "action_count": int(raw_dom.get("action_count") or 0),
                "actions": list((raw_dom.get("actions") or [])[:80]),
            }
            resource_limit = max(1, int(getattr(api._cfg, "REGISTRATION_FAILURE_DIAGNOSTICS_RESOURCE_LIMIT", 80) or 80))
            resources = []
            for item in (raw.get("resources") or [])[-resource_limit:]:
                if not isinstance(item, dict):
                    continue
                resources.append({
                    "url": api._raw_url(item.get("name")),
                    "initiator_type": str(item.get("initiatorType") or "")[:60],
                    "duration_ms": round(float(item.get("duration") or 0), 2),
                    "transfer_size": int(item.get("transferSize") or 0),
                    "encoded_body_size": int(item.get("encodedBodySize") or 0),
                    "decoded_body_size": int(item.get("decodedBodySize") or 0),
                    "response_status": int(item.get("responseStatus") or 0),
                })
            text_limit = max(1, int(getattr(api._cfg, "REGISTRATION_FAILURE_DIAGNOSTICS_TEXT_MAX_KB", 32) or 32)) * 1024
            error_info = self._classify_failure(reason, driver=driver)
            state = {
                "captured_at": api._now_iso(),
                "reason": str(reason or "")[:1000],
                "url": api._raw_url(raw.get("url")),
                "title": str(raw.get("title") or "")[:500],
                "ready_state": raw.get("readyState"),
                "body_text": str(raw.get("bodyText") or "")[:text_limit],
                "html_length": raw.get("htmlLength"),
                "dom": dom,
                "resources": resources,
                "navigation": dict(raw.get("navigation") or {}) if isinstance(raw.get("navigation"), dict) else {},
                "browser_logs": self._browser_logs(driver),
                **self._context_fields(),
                "stage_timings": list(self._stage_timings),
                "network_error_observed": bool(self.network_error_observed),
                "error_info": error_info or {},
                "error": error_info or {"message": str(reason or "")[:1000]},
            }
            self.failure_category = self._failure_category(reason, state, list(self._failure_network_seen))
            state["failure_category"] = self.failure_category
            state["failure_category_label"] = self._failure_category_label(self.failure_category)
            self.page_state_path.write_text(api.json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            self.record({"kind": "page_snapshot", **state})
        except Exception as exc:
            self.record({"kind": "snapshot_error", "operation": "page_state", "error": f"{type(exc).__name__}: {exc}"})
