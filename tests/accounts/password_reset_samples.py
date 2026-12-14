"""账号用例共用样本与替身；不执行真实远端操作。"""
import json
from types import SimpleNamespace
from unittest.mock import Mock

class _Response:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self.text = json.dumps(payload) if payload is not None else ""
        self._payload = payload or {}

    def json(self):
        return self._payload

class _ResetSession:
    def __init__(self, post_responses):
        self.session = SimpleNamespace(cookies=SimpleNamespace(set=Mock()), close=Mock())
        self._post_responses = list(post_responses)

    def get_auth_headers(self, **_kwargs):
        return {}

    def get_auth_navigate_headers(self, **_kwargs):
        return {}

    def get(self, url, **_kwargs):
        response = _Response(200)
        response.url = url
        return response

    def post(self, *_args, **_kwargs):
        return self._post_responses.pop(0)
