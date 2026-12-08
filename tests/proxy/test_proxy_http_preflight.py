from unittest.mock import patch

from core.proxy import preflight


class _Cookies(dict):
    pass


class _Response:
    def __init__(self, status_code: int):
        self.status_code = status_code


class _Session:
    instances = []
    home_status = 200
    csrf_status = 200

    def __init__(self, *args, **kwargs):
        self.cookies = _Cookies()
        self.calls = []
        self.__class__.instances.append(self)

    def get(self, url, **kwargs):
        self.calls.append(url)
        if url.endswith("chatgpt.com/"):
            return _Response(getattr(self, "home_status", 200))
        if url.endswith("/api/auth/csrf"):
            return _Response(getattr(self, "csrf_status", 200))
        return _Response(404)

    def close(self):
        pass


def _run(monkeypatch):
    with patch("core.network.wreq_transport.Session", _Session), patch(
        "config.browser.resolve_impersonate", return_value="chrome152"
    ):
        return preflight._http_preflight("http://127.0.0.1:8000", 5.0)


def test_light_preflight_passes_when_home_sets_oai_did():
    _Session.instances.clear()
    with patch.object(_Session, "home_status", 200):
        original_get = _Session.get

        def get(self, url, **kwargs):
            response = original_get(self, url, **kwargs)
            if url.endswith("chatgpt.com/"):
                self.cookies["oai-did"] = "did"
            return response

        with patch.object(_Session, "get", get):
            result = _run(None)
    assert result.ok is True
    assert result.code == "chatgpt_preflight_ok"


def test_light_preflight_rejects_home_403():
    _Session.instances.clear()
    with patch.object(_Session, "home_status", 403):
        result = _run(None)
    assert result.ok is False
    assert result.code == "chatgpt_preflight_warmup_403"


def test_light_preflight_falls_back_to_csrf_cookie():
    _Session.instances.clear()
    original_get = _Session.get

    def get(self, url, **kwargs):
        response = original_get(self, url, **kwargs)
        if url.endswith("/api/auth/csrf"):
            self.cookies["oai-did"] = "did"
        return response

    with patch.object(_Session, "get", get):
        result = _run(None)
    assert result.ok is True
    assert result.code == "chatgpt_preflight_ok"


def test_light_preflight_fails_without_cookie():
    _Session.instances.clear()
    result = _run(None)
    assert result.ok is False
    assert result.code == "chatgpt_preflight_warmup_failed"
