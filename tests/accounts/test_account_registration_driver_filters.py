"""账号注册驱动的筛选与批量固定名单一致性。"""
import json
from unittest.mock import patch

from contracts.account_filters import ACCOUNT_FILTER_FIELDS
from core.accounts import query as account_query
from core.bulk_operations import service as bulk_service
from core.storage import admin_repository as repo
from core.storage.operations import bulk
from tests.storage_support import record_fixtures, account_record_access
from tests.support_pg import PostgresTestCase
from webui.app import create_app


class AccountRegistrationDriverFilterTests(PostgresTestCase):
    def setUp(self):
        account_record_access.reset_record_schema_cache()
        account_record_access.initialize_record_schema()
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
            account_id = record_fixtures.create_account({
                "email": f"driver-{name}@example.test", "email_source": "icloud_hide", **metadata,
            })
            self.ids[name] = account_id
            for index, driver in enumerate(drivers):
                record_fixtures.create_registration_job({
                    "job_uuid": f"driver-filter-{name}-{index}", "account_id": account_id,
                    "job_type": "registration_resume" if index else "registration",
                    "data": {"config_snapshot": {"registration_driver": driver}},
                })
            record_fixtures.create_registration_job({
                "job_uuid": f"driver-filter-{name}-setup", "account_id": account_id,
                "job_type": "account_setup", "data": {"config_snapshot": {"registration_driver": "roxy"}},
            })

    def _get(self, endpoint, **filters):
        response = self.client.get(endpoint, query_string={"paged": "1", "page_size": 50, **filters}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    def test_each_driver_and_unknown_use_the_same_projection_as_the_display(self):
        cases = {
            "roxy": {"roxy"}, "roxy_oss": {"roxy_public", "blank"},
            "protocol": {"proto_local"}, "protocol_oss": {"proto_public", "invalid_json"},
            "protocol_oss_2": {"proto_sso"}, "cloakbrowser": {"cloakbrowser_history"},
            "unknown": {"missing", "unsupported", "latest_unknown"},
        }
        for driver, names in cases.items():
            expected = {self.ids[name] for name in names}
            for query in (repo.list_accounts, repo.list_account_statuses):
                with self.subTest(driver=driver, query=query.__name__):
                    result = query(repo.PageRequest(page_size=50, filters={"registration_driver": driver}))
                    self.assertEqual(result["total"], len(expected))
                    self.assertEqual({row["id"] for row in result["items"]}, expected)

    def test_driver_added_to_contract_is_selectable_in_list_facets_and_frozen_batch(self):
        driver = "future_driver"
        driver_filter = ACCOUNT_FILTER_FIELDS["registration_driver"]
        expected = self.ids["unsupported"]
        # 模拟更新契约后重启服务时派生的严格校验集合。
        with (patch.dict(driver_filter.labels, {driver: "新增历史驱动"}),
              patch.dict(account_query.STATIC_VALUES, {"registration_driver": frozenset(driver_filter.values)})):
            spec = account_query.normalize_query({"filters": {"registration_driver": [driver]}})
            result = self._get("/api/accounts", registration_driver=driver)
            with self.subTest(entry="账号列表"):
                self.assertEqual([row["id"] for row in result["items"]], [expected])
            with self.subTest(entry="自排除分面"):
                counts = {row["value"]: row["count"] for row in result["facets"]["registration_driver"]}
                self.assertEqual((counts.get(driver), counts.get("unknown")), (1, 2))
            with self.subTest(entry="批量固定名单"):
                selected = bulk.create_selection(
                    request_key="test-new-driver-selection", source={"kind": "query", "query": spec},
                    operation_key="plan_check", config_revision="test", query_spec=spec,
                )
                bulk_service.prepare_selection(selected)
                frozen = bulk.get_selection(selected["id"])
                self.assertEqual([row["target_id"] for row in frozen["targets"]], [expected])

    def test_driver_multiselect_intersects_other_columns_and_preserves_both_api_pages(self):
        expected = {self.ids["roxy"], self.ids["invalid_json"]}
        endpoint_pages = {}
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            page_ids = []
            for page in (1, 2):
                result = self._get(endpoint, page=page, page_size=1,
                                   registration_driver=" ROXY ,protocol_oss,roxy ", source="outlook")
                self.assertEqual(result["total"], 2)
                self.assertEqual(len(result["items"]), 1)
                page_ids.append(result["items"][0]["id"])
            self.assertEqual(set(page_ids), expected)
            endpoint_pages[endpoint] = page_ids
        self.assertEqual(endpoint_pages["/api/accounts"], endpoint_pages["/api/accounts/plan-check-status"])

    def test_driver_facets_exclude_own_filter_and_follow_other_filters_before_pagination(self):
        expected = {"roxy": 1, "roxy_oss": 2, "protocol": 1,
                    "protocol_oss": 2, "protocol_oss_2": 1, "cloakbrowser": 1, "unknown": 3}
        result = self._get("/api/accounts", page_size=1, registration_driver="roxy", source="outlook")
        self.assertEqual(result["total"], 1)
        self.assertEqual({item["value"]: item["count"] for item in result["facets"]["registration_driver"]},
                         {"roxy": 1, "protocol_oss": 1})
        archived = self._get("/api/accounts", archived="only", registration_driver="unknown")
        self.assertEqual(archived["total"], 0)
        self.assertEqual(archived["facets"]["registration_driver"], [{"value": "protocol_oss_2", "count": 1}])
        included = self._get("/api/accounts", archived="all", page_size=1)
        self.assertEqual({item["value"]: item["count"] for item in included["facets"]["registration_driver"]},
                         {**expected, "protocol_oss_2": 2})

    def test_unknown_can_combine_with_known_drivers_in_both_archive_scopes(self):
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            result = self._get(endpoint, registration_driver="unknown,protocol_oss_2")
            self.assertEqual({row["id"] for row in result["items"]},
                             {self.ids[name] for name in ("missing", "unsupported", "latest_unknown", "proto_sso")})
            archived = self._get(endpoint, archived="only", registration_driver="unknown,protocol_oss_2")
            self.assertEqual([row["id"] for row in archived["items"]], [self.ids["archived"]])
