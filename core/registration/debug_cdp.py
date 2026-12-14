"""Roxy 多目标 CDP 采集管理。"""
from __future__ import annotations

from core.registration.debug_bindings import api
from core.registration.debug_session import RegistrationDebugSession


class RoxyCDPCollector:
    """通过 Roxy debuggerAddress 旁路监听所有页面/worker Target。"""

    def __init__(self, session: RegistrationDebugSession, debugger_address: str):
        self.session = session
        self.data_saver = None
        self.public_asset_cache = None
        address = str(debugger_address or "").strip().rstrip("/")
        self.http_base = address if address.startswith(("http://", "https://")) else f"http://{address}"
        self._stop = api.threading.Event()
        self._thread = api.threading.Thread(target=self._poll_targets, name=f"debug-cdp-discovery-{session.job_id}", daemon=True)
        self._targets: dict[str, api._RoxyTargetCollector] = {}
        self._lock = api.threading.RLock()

    def start(self) -> None:
        self.session.record({"kind": "collector_started", "collector": "roxy_cdp", "endpoint": api._raw_url(self.http_base)})
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=3)
        with self._lock:
            targets = list(self._targets.values())
            self._targets.clear()
        self._coverage_stop_deadline = api.time.monotonic() + 3.0
        for target in targets:
            target.stop()

    def _load_targets(self) -> list[dict]:
        req = api.Request(f"{self.http_base}/json/list", headers={"Accept": "application/json"})
        with api.urlopen(req, timeout=2) as response:
            data = api.json.loads(response.read().decode("utf-8"))
        return data if isinstance(data, list) else []

    def _poll_targets(self) -> None:
        while not self._stop.is_set():
            try:
                items = self._load_targets()
                live_ids: set[str] = set()
                for item in items:
                    target_type = str(item.get("type") or "")
                    if target_type not in {"page", "iframe", "service_worker", "shared_worker", "worker"}:
                        continue
                    target_id = str(item.get("id") or "")
                    ws_url = str(item.get("webSocketDebuggerUrl") or "")
                    if not target_id or not ws_url:
                        continue
                    live_ids.add(target_id)
                    with self._lock:
                        if target_id not in self._targets:
                            collector = api._RoxyTargetCollector(self, target_id, ws_url, target_type)
                            self._targets[target_id] = collector
                            collector.start()
                with self._lock:
                    stale = [key for key in self._targets if key not in live_ids]
                    stale_collectors = [self._targets.pop(key) for key in stale]
                for collector in stale_collectors:
                    collector.stop()
            except Exception as exc:
                if not self._stop.is_set():
                    self.session.record({"kind": "capture_warning", "reason": "roxy_target_discovery_failed", "error": f"{type(exc).__name__}: {exc}"})
            self._stop.wait(0.5)
