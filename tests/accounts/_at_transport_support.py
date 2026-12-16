"""AT 网络恢复的离线响应与异常替身。"""
from unittest.mock import Mock

import requests

URL = "https://auth.openai.com/api/accounts/password/verify?fixture=private"
PRIVATE = "fixture-private-token@example.test"


def response(status=200, body="{}"):
    result = requests.Response()
    result.status_code = status
    result._content = body.encode()
    result.close = Mock()
    return result


def _wreq_exc(cls, message: str, *, code: int | None = None, response=None):
    exc = cls(message)
    if code is not None:
        exc.code = code
    if response is not None:
        exc.response = response
    return exc
