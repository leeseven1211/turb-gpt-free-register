"""原诊断步骤的职责拆分；全部参数和替换点仍归原入口。"""
from __future__ import annotations
from tools.diagnostics import diagnose_roxy_auth_interface as api

class CdpNetworkProbe:
    """Collect allowlisted request paths and status codes without request bodies."""

    def __init__(self) -> None:
        self.ws = None
        self.stop_event = api.threading.Event()
        self.thread = None
        self.events: list[dict[str, api.Any]] = []
        self._pending: dict[int, api.queue.Queue] = {}
        self._pending_lock = api.threading.Lock()
        self._send_lock = api.threading.Lock()
        self._next_id = 1

    def attach(self, debugger_address: str) -> bool:
        try:
            base = str(debugger_address or "").strip()
            if not base:
                return False
            if not base.startswith("http"):
                base = f"http://{base}"
            tabs = api.requests.get(f"{base.rstrip('/')}/json/list", timeout=5).json()
            pages = [
                item
                for item in tabs
                if str(item.get("type") or "") == "page"
                and item.get("webSocketDebuggerUrl")
            ]
            if not pages:
                return False
            self.ws = api.websocket.create_connection(
                pages[0]["webSocketDebuggerUrl"],
                timeout=0.5,
                origin=None,
            )
            self.thread = api.threading.Thread(target=self._receive, daemon=True)
            self.thread.start()
            self.command("Network.enable", timeout=5)
            return True
        except Exception:
            self.close()
            return False

    def _receive(self) -> None:
        while not self.stop_event.is_set() and self.ws is not None:
            try:
                raw = self.ws.recv()
            except api.websocket.WebSocketTimeoutException:
                continue
            except Exception:
                return
            try:
                message = api.json.loads(raw)
            except Exception:
                continue
            command_id = message.get("id")
            if command_id is not None:
                with self._pending_lock:
                    target = self._pending.get(int(command_id))
                if target is not None:
                    target.put(message)
                continue
            self._record_event(message)

    def _record_event(self, message: dict[str, api.Any]) -> None:
        method = str(message.get("method") or "")
        params = message.get("params") or {}
        if method == "Network.requestWillBeSent":
            request = params.get("request") or {}
            path = api._path(request.get("url"))
            if api._INTERESTING_PATH.search(path):
                self.events.append(
                    {
                        "kind": "request",
                        "request_id": str(params.get("requestId") or ""),
                        "path": path,
                        "method": str(request.get("method") or ""),
                    }
                )
        elif method == "Network.responseReceived":
            response = params.get("response") or {}
            path = api._path(response.get("url"))
            if api._INTERESTING_PATH.search(path):
                self.events.append(
                    {
                        "kind": "response",
                        "request_id": str(params.get("requestId") or ""),
                        "path": path,
                        "status": int(response.get("status") or 0),
                    }
                )
        elif method == "Network.loadingFailed":
            self.events.append(
                {
                    "kind": "loading_failed",
                    "request_id": str(params.get("requestId") or ""),
                    "error": api._clean(params.get("errorText"), 80),
                }
            )
        if len(self.events) > 200:
            self.events = self.events[-200:]

    def command(
        self,
        method: str,
        params: dict[str, api.Any] | None = None,
        *,
        timeout: float = 5,
    ) -> dict[str, api.Any]:
        if self.ws is None:
            raise RuntimeError("cdp_not_attached")
        with self._pending_lock:
            command_id = self._next_id
            self._next_id += 1
            target: api.queue.Queue = api.queue.Queue(maxsize=1)
            self._pending[command_id] = target
        payload = {"id": command_id, "method": method, "params": params or {}}
        try:
            with self._send_lock:
                self.ws.send(api.json.dumps(payload))
            return target.get(timeout=timeout)
        finally:
            with self._pending_lock:
                self._pending.pop(command_id, None)

    def snapshot(self, start: int = 0) -> list[dict[str, api.Any]]:
        result = []
        for item in self.events[max(0, start) :]:
            safe = {key: value for key, value in item.items() if key != "request_id"}
            result.append(safe)
        return result[-50:]

    def close(self) -> None:
        self.stop_event.set()
        if self.ws is not None:
            try:
                self.ws.close()
            except Exception:
                pass
        self.ws = None
