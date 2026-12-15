# -*- coding: utf-8 -*-
"""账号枚举列的真实选项、多选组合及轻量轮询回归。"""
import json
from tests.storage_support import credential_lifecycle_facts

from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import account_record_fixtures, ancillary_task_facts
from tests.storage_support import account_record_access
from tests.accounts.account_multi_filters_accountmultifiltertests_cases1 import AccountMultiFilterTestsCases1
from tests.accounts.account_multi_filters_accountregistrationdriverfiltertests_cases1 import AccountRegistrationDriverFilterTestsCases1


class AccountMultiFilterTests(AccountMultiFilterTestsCases1, PostgresTestCase):
    def setUp(self):
        account_record_access.reset_record_schema_cache()
        account_record_access.initialize_record_schema()
        ancillary_task_facts.initialize_registration()
        self.app = create_app(auth_code="filter-test")
        self.client = self.app.test_client()
        self.headers = {"X-Auth-Code": "filter-test"}
        self.ids = {}
        samples = {
            "free": {"current_plan_type": "free", "email_source": "outlook", "codex_status": "success", "access_token": "test-token", "password": "test-password", "totp_enabled": True, "plan_check_status": "success", "plus_promo_kind": "free_trial", "plus_trial_eligible": True},
            "plus": {"current_plan_type": "plus", "email_source": "icloud_hide", "codex_status": "failed"},
            "empty": {"email_source": "outlook", "codex_status": "skipped"},
            "fallback": {"current_plan_type": "", "plan_type": "free", "email_source": "icloud_hide", "codex_status": "success"},
            "blank": {"current_plan_type": "  ", "plan_type": " ", "email_source": "generic_api", "codex_status": "failed", "account_status": "deactivated"},
            "archived": {"archived": True, "current_plan_type": "pro", "email_source": "outlook"},
        }
        for name, values in samples.items():
            self.ids[name] = account_record_fixtures.create_account({"email": f"{name}@example.test", **values})
        credential_lifecycle_facts.seed_token_verification(
            self.ids["free"], outcome="verified", http_status=200,
        )

    def get_pages(self, **filters):
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            response = self.client.get(endpoint, query_string={"page_size": 50, **filters}, headers=self.headers)
            self.assertEqual(response.status_code, 200)
            yield endpoint, response.get_json()

    def test_retired_filter_does_not_silently_expand_list_or_polling(self):
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            response = self.client.get(endpoint, query_string={"risk": "pending"}, headers=self.headers)
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json["field"], "filters")


class AccountRegistrationDriverFilterTests(AccountRegistrationDriverFilterTestsCases1, PostgresTestCase):
    def setUp(self):
        account_record_access.reset_record_schema_cache()
        account_record_access.initialize_record_schema()
        ancillary_task_facts.initialize_registration()
        self.app = create_app(auth_code="driver-filter-test")
        self.client = self.app.test_client()
        self.headers = {"X-Auth-Code": "driver-filter-test"}
        self.ids = {}
        samples = (
            ("roxy", {"registration_driver": " ROXY ", "extra_json": {"registration_driver": "protocol_oss"}, "email_source": "outlook"}, ["protocol"]),
            ("roxy_public", {"extra_json": {"registration_driver": "roxy_oss"}}, ["protocol"]),
            ("proto_local", {"extra_json": json.dumps({"registration_driver": "protocol"})}, ["roxy"]),
            ("proto_public", {}, ["protocol", "protocol_oss"]),
            ("proto_sso", {"extra_json": json.dumps({"registration_driver": "protocol_oss_2"})}, []),
            ("cloakbrowser_history", {"registration_driver": " CLOAKBROWSER "}, []),
            ("missing", {}, []),
            ("invalid_json", {"extra_json": "{invalid-json", "email_source": "outlook"}, ["protocol_oss"]),
            ("unsupported", {"registration_driver": "future_driver", "extra_json": {"registration_driver": "roxy"}}, ["protocol"]),
            ("blank", {"registration_driver": " ", "extra_json": {"registration_driver": ""}}, ["roxy_oss"]),
            ("latest_unknown", {}, ["protocol", None]),
            ("archived", {"archived": True, "registration_driver": "protocol_oss_2"}, []),
        )
        for name, metadata, drivers in samples:
            account_id = account_record_fixtures.create_account({
                "email": f"driver-{name}@example.test", "email_source": "icloud_hide", **metadata,
            })
            self.ids[name] = account_id
            for index, driver in enumerate(drivers):
                account_record_fixtures.create_registration_job({
                    "job_uuid": f"driver-filter-{name}-{index}", "account_id": account_id,
                    "job_type": "registration_resume" if index else "registration",
                    "data": {"config_snapshot": {"registration_driver": driver}},
                })
            account_record_fixtures.create_registration_job({
                "job_uuid": f"driver-filter-{name}-setup", "account_id": account_id,
                "job_type": "account_setup", "data": {"config_snapshot": {"registration_driver": "roxy"}},
            })

    def _get(self, endpoint, **filters):
        response = self.client.get(endpoint, query_string={"page_size": 50, **filters}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        return response.get_json()
