"""CodexTokenRefreshRequestBoundaryTests：submission 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from unittest.mock import Mock, patch
import requests
from core.codex import token_refresh_service as service


class CodexTokenRefreshDurableSubmissionCases:
    def test_transport_timeout_is_one_request_unknown_without_retry(self):
        with patch.object(service.requests, "post", side_effect=requests.Timeout("synthetic timeout")) as post:
            with self.assertRaises(service.TokenRefreshRequestUnknownError) as caught:
                service._request_refresh("synthetic-old-refresh")

        self.assertEqual(1, post.call_count)
        self.assertEqual(service.REQUEST_UNKNOWN, caught.exception.code)
        self.assertFalse(caught.exception.remote_response_received)


    def test_server_error_is_unknown_without_retry_or_sleep(self):
        response = Mock(status_code=503)
        response.json.return_value = {"error": "temporarily unavailable"}
        with patch.object(service.requests, "post", return_value=response) as post:
            with self.assertRaises(service.TokenRefreshRequestUnknownError) as caught:
                service._request_refresh("synthetic-old-refresh")

        self.assertEqual(1, post.call_count)
        self.assertEqual(service.REQUEST_UNKNOWN, caught.exception.code)
        self.assertTrue(caught.exception.remote_response_received)
