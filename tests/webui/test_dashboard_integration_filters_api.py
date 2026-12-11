# -*- coding: utf-8 -*-

from core import db
from core.storage import records as record_store
from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


class DashboardIntegrationFiltersApiTests(DashboardApiFixture, PostgresTestCase):
    def test_codex_column_filters_are_combined(self):
        db.save_codex_credential_record("codex-a@example.com-free.json", {
            "email": "a@example.com", "account_id": "acc-a", "access_token": "a",
            "expired": "2026-08-31T00:00:00Z",
        })
        db.save_codex_credential_record("codex-b@example.com-plus.json", {
            "email": "b@example.com", "account_id": "acc-b", "access_token": "b",
            "expired": "2026-09-30T00:00:00Z",
        })
        record_store.insert_row(record_store.ACCOUNTS, {
            "email": "b@example.com",
            "extra_json": '{"sub2api_account_id": 77}',
        })
        second = record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", "codex-b@example.com-plus.json")
        record_store.patch_row(record_store.CODEX_CREDENTIALS, second["id"], {"exported_count": 2})
        response = self.client.get(
            "/api/codex?paged=1&page=1&page_size=20&plan=plus&status=exported&account_id=acc-b&sub2api_id=77&expired_date=2026-09-30",
            headers=self.headers,
        )
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["accounts"][0]["email"], "b@example.com")
        self.assertEqual({item["value"] for item in payload["facets"]["plan"]}, {"free", "plus"})
        self.assertEqual({item["value"] for item in payload["facets"]["status"]}, {"unexported", "exported"})

    def test_outlook_column_filters_are_combined(self):
        self.seed(record_store.OUTLOOK_POOL, [
            {"email": "used@example.com", "status": "used", "access_token": "token", "imported_at": "2026-08-10T10:00:00", "used_at": "2026-08-11T09:00:00"},
            {"email": "free@example.com", "status": "available", "access_token": "", "imported_at": "2026-08-09T10:00:00"},
        ])
        response = self.client.get(
            "/api/outlook?paged=1&page=1&page_size=20&source=outlook&status=used&used_date=2026-08-11",
            headers=self.headers,
        )
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["email"], "used@example.com")
        self.assertEqual({item["value"] for item in payload["facets"]["status"]}, {"available", "used"})
        self.assertNotIn("token", payload["facets"])
        self.assertNotIn("has_access_token", payload["items"][0])
