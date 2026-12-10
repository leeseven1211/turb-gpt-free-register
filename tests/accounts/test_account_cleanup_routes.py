# -*- coding: utf-8 -*-
"""清理已废账号保留独立路由与原视图范围参数。"""
from __future__ import annotations

import unittest
from unittest.mock import patch

from webui.app import create_app


class AccountCleanupRoutesTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(auth_code="cleanup-test")
        self.client = self.app.test_client()
        self.headers = {"X-Auth-Code": "cleanup-test"}

    def test_cleanup_requires_authentication_and_explicit_archived_scope(self):
        self.assertEqual(401, self.client.post("/api/accounts/delete-deactivated", json={"archived": "all"}).status_code)
        with patch("core.storage.accounts.cleanup.delete_deactivated") as delete:
            for body in (None, [], {}, {"plus_scope": "plus"}):
                with self.subTest(body=body):
                    response = self.client.post("/api/accounts/delete-deactivated", headers=self.headers, json=body)
                    self.assertEqual(400, response.status_code)
                    self.assertEqual({"ok": False, "error": "必须明确指定归档范围"}, response.get_json())
            delete.assert_not_called()

    def test_cleanup_keeps_original_default_and_explicit_view_scopes(self):
        cases = (
            ({"archived": "0"}, {"plus_scope": "all", "team_scope": "all"}),
            ({"archived": "only", "plus_scope": "non_plus", "team_scope": "non_team"},
             {"plus_scope": "non_plus", "team_scope": "non_team"}),
            ({"archived": "all", "plus_scope": "plus", "team_scope": "team"},
             {"plus_scope": "plus", "team_scope": "team"}),
        )
        for body, scopes in cases:
            with self.subTest(body=body), patch("core.storage.accounts.cleanup.delete_deactivated", return_value=2) as delete:
                response = self.client.post("/api/accounts/delete-deactivated", headers=self.headers, json=body)
                self.assertEqual(200, response.status_code)
                self.assertEqual({"ok": True, "deleted_count": 2}, response.get_json())
                delete.assert_called_once_with(body["archived"], **scopes)

    def test_cleanup_preserves_scope_validation_errors(self):
        for error in (ValueError("无效归档范围"), TypeError("无效套餐范围")):
            with self.subTest(error=error), patch("core.storage.accounts.cleanup.delete_deactivated", side_effect=error):
                response = self.client.post("/api/accounts/delete-deactivated", headers=self.headers,
                                            json={"archived": "unknown", "plus_scope": "unknown"})
                self.assertEqual(400, response.status_code)
                self.assertEqual({"ok": False, "error": str(error)}, response.get_json())

    def test_cleanup_route_survives_without_account_inspection_routes(self):
        routes = {str(rule) for rule in self.app.url_map.iter_rules()}
        self.assertIn("/api/accounts/delete-deactivated", routes)
        self.assertFalse(any("/api/accounts/inspections" in route for route in routes))
