"""账号用例共用样本与替身；不执行真实远端操作。"""

class _Response:
    def __init__(self, payload, status_code=200, headers=None):
        self._payload = payload
        self.status_code = status_code
        self.text = str(payload)
        self.headers = dict(headers or {})

    def json(self):
        return self._payload
