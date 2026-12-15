"""Sub2API 上传与启用测试共用的离线响应和配置。"""
from unittest.mock import Mock, patch

from config import sub2api as sub2api_config
from core.integrations.sub2api import client as sub2api_client


class Sub2ApiUploadFixture:
    def setUp(self):
        self.auth = {"email": "codex@example.test", "refresh_token": "private-refresh-token"}
        self.enterContext(patch.multiple(
            sub2api_config,
            SUB2API_API_BASE="https://sub2.example",
            SUB2API_API_URL="",
            SUB2API_API_KEY="private-admin-key",
            SUB2API_API_TIMEOUT=12,
        ))
        self.enterContext(patch.object(sub2api_client.requests, "get", side_effect=self.read_account))

    @staticmethod
    def response(data, status=200):
        response = Mock(status_code=status, text="private-response-body")
        response.json.return_value = {"code": 0, "data": data}
        return response

    def read_account(self, url, **kwargs):
        if url.endswith("/accounts"):
            return self.response({"items": [], "pages": 1})
        return self.response({
            "id": int(url.rsplit("/", 1)[1]), "platform": "openai", "type": "oauth",
            "credentials": {"email": self.auth["email"]},
        })

    def imported(self, account_id=41):
        return self.response({
            "total": 1, "created": 1, "updated": 0, "failed": 0, "skipped": 0,
            "items": [{"index": 1, "name": "codex@example.test", "action": "created", "account_id": account_id}],
        })
