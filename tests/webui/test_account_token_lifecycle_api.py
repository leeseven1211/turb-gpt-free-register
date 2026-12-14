"""当前凭据状态在账号列表、轮询及批量查询中保持同一口径。"""
import base64
import json

from core.storage import admin_repository
from tests.storage_support import credential_lifecycle_facts
from tests.storage_support import record_fixtures
from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


def token(label, *, expires=4070908800):
    payload = base64.urlsafe_b64encode(json.dumps({"exp": expires, "fixture": label}).encode()).decode().rstrip("=")
    return f"e30.{payload}.fixture"


class AccountTokenLifecycleApiTests(DashboardApiFixture, PostgresTestCase):
    def setUp(self):
        super().setUp()
        from core.storage import registration
        registration.init()

    def test_current_state_matches_list_polling_facets_and_batch_query_count(self):
        expected = {}
        for name, outcome, status, expired in (
            ("verified", "verified", 200, False),
            ("unverified", None, None, False),
            ("expired", "verified", 200, True),
            ("rejected", "rejected", 401, False),
            ("blocked", "inconclusive", 403, False),
        ):
            account_id = record_fixtures.create_account({
                "email": f"{name}@example.test", "live_check_status": "failed",
                "live_check_error": "legacy_failure", "live_check_http_status": 401,
            })
            credential_lifecycle_facts.seed_account_session(account_id, token(name, expires=1 if expired else 4070908800))
            if outcome:
                credential_lifecycle_facts.seed_token_verification(
                    account_id, outcome=outcome, http_status=status,
                )
            expected[name] = account_id
        record_fixtures.create_account({"email": "legacy@example.test", "access_token": token("legacy"),
                                        "live_check_status": "live"})
        record_fixtures.create_account({"email": "missing@example.test"})

        cases = {
            "has": {expected["verified"]}, "expired": {expected["expired"]},
            "invalid_401": {expected["rejected"]}, "none": set(),
            "unverified": {expected["unverified"], expected["blocked"]},
        }
        for state, ids in cases.items():
            for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
                response = self.client.get(endpoint, query_string={"paged": 1, "compact": 1, "token": state},
                                           headers=self.headers)
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                found = {item["id"] for item in payload["items"]}
                self.assertEqual(len(found), len(ids) + (1 if state in {"none", "unverified"} else 0))
                self.assertTrue(ids <= found)
                for item in payload["items"]:
                    self.assertEqual(state, item["token_state"])
                    self.assertNotIn("access_token", item)
                    self.assertNotIn("token_revision", item)
                    if state == "has":
                        self.assertEqual(200, item["token_verification_http_status"])
                        self.assertEqual("failed", item["live_check_status"])
                if "status_fields" in payload:
                    self.assertIn("token_state", payload["status_fields"])
                    self.assertIn("token_verification_cause_code", payload["status_fields"])
            self.assertEqual(admin_repository.account_query_count({"filters": {"token": [state]}}), len(found))

        all_rows = self.client.get("/api/accounts?paged=1", headers=self.headers).get_json()
        self.assertEqual({row["value"]: row["count"] for row in all_rows["facets"]["token"]},
                         {"has": 1, "expired": 1, "invalid_401": 1, "none": 1, "unverified": 3})
