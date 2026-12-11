# -*- coding: utf-8 -*-
from types import SimpleNamespace
from unittest.mock import patch

from webui.app import create_app
from tests.support_pg import PostgresTestCase


class EmailButlerLeaseApiTests(PostgresTestCase):
    def setUp(self):
        self.app = create_app(auth_code="test-auth")
        self.client = self.app.test_client()
        self.headers = {"X-Auth-Code": "test-auth"}

    @patch("core.email.email_butler.client.active_mailbox_leases", return_value=[{"email": "lease@example.com", "mailbox_id": "m-1"}])
    def test_list_leases(self, _active):
        response = self.client.get("/api/email-butler/leases", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["items"][0]["email"], "lease@example.com")

    @patch("core.email.email_butler.client.active_mailbox_leases", return_value=[{"email": "lease@example.com", "mailbox_id": "m-1"}])
    @patch("core.email.email_butler.client.pick_local_account", return_value=SimpleNamespace(email="lease@example.com", mailbox_id="m-1"))
    def test_create_lease(self, _pick, _active):
        request_id = "fb4ae841-1745-4450-ae65-a73ec0f28f99"
        response = self.client.post("/api/email-butler/leases", json={"request_id": request_id}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["item"]["mailbox_id"], "m-1")
        self.assertEqual(response.get_json()["request_id"], request_id)
        self.assertFalse(response.get_json()["request_unknown"])
        _pick.assert_called_once_with(owner_kind="manual", owner_id=request_id, acquisition_id="manual:" + request_id)

    @patch("core.email.email_butler.client.pick_local_account")
    def test_create_lease_requires_browser_request_id_before_claim(self, pick):
        response = self.client.post("/api/email-butler/leases", json={}, headers=self.headers)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["code"], "invalid_request_id")
        self.assertFalse(response.get_json()["request_unknown"])
        pick.assert_not_called()

    @patch("core.email.email_butler.client.release_account")
    @patch("core.email.email_butler.client.get_account_context", return_value=SimpleNamespace(email="lease@example.com"))
    def test_release_lease(self, _context, release):
        response = self.client.post(
            "/api/email-butler/leases/release",
            json={"email": "lease@example.com", "status": "available"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        release.assert_called_once_with("lease@example.com", status="available", note="WebUI 手动释放")

    def test_release_rejects_invalid_email(self):
        response = self.client.post(
            "/api/email-butler/leases/release",
            json={"email": "not-an-email"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 400)
