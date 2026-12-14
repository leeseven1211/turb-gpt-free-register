# -*- coding: utf-8 -*-
"""Regressions for the narrowly routed account-facet aggregation.

Breaks caught:
* Routing a filtered or noncanonical archive request through the measured
  unfiltered GROUPING SETS shape instead of the existing self-excluded query.
* Missing the default UI request because its column filters contain empty keys.
* Changing any repository or real HTTP payload field, revision included.
* Reporting equivalence while both responses are empty or the helper is unused.
"""
from __future__ import annotations

import unittest
from unittest.mock import patch

from core.storage import admin_repository as admin
from core.storage.accounts import listing, listing_facets
from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_record_access
from tests.accounts.account_grouped_facets_accountgroupedfacetroutingtests_cases1 import AccountGroupedFacetRoutingTestsCases1
from tests.accounts.account_grouped_facets_accountgroupedfacetpayloadtests_cases1 import AccountGroupedFacetPayloadTestsCases1
from tests.storage_support.account_grouped_capture import _SqlCaptureConnection, compiled_account_reads


_EMPTY_ROUTE_FILTERS = {
    key: ""
    for key in (
        "id", "email", "source", "registration_driver", "token", "password",
        "promotion", "trial", "totp", "risk", "codex", "account_status",
        "email_status",
    )
}






class AccountGroupedFacetRoutingTests(AccountGroupedFacetRoutingTestsCases1, unittest.TestCase):
    """Exercise real repository SQL construction without opening a database."""

    def _capture(self, *, filters=None, **kwargs):
        admin.clear_account_facet_cache()
        statements = []
        connection = _SqlCaptureConnection(statements)
        with (
            compiled_account_reads(),
            patch.object(listing, "_connect", return_value=connection),
            patch.object(
                admin.postgres_store, "connect",
                side_effect=AssertionError("offline routing test opened PostgreSQL"),
            ),
            patch.object(
                rs, "init",
                side_effect=AssertionError("offline routing test initialized storage"),
            ),
            patch.object(
                listing_facets, "_account_list_grouped_facets_sql",
                wraps=listing_facets._account_list_grouped_facets_sql,
            ) as grouped,
        ):
            result = admin.list_accounts(
                admin.PageRequest(page=1, page_size=50, filters=filters or {}),
                **kwargs,
            )
        self.assertEqual(result["total"], 0)
        self.assertEqual(sum(sql == "SET LOCAL jit = off" for sql, _ in statements), 1)
        statements = [(sql, values) for sql, values in statements if sql != "SET LOCAL jit = off"]
        facet_queries = [sql for sql, _ in statements if "GROUP BY GROUPING SETS" in sql or
                         "CROSS JOIN LATERAL (VALUES" in sql]
        self.assertEqual(len(facet_queries), 0 if kwargs.get("include_facets") is False else 1)
        return statements, facet_queries[0] if facet_queries else "", grouped.call_count







class AccountGroupedFacetPayloadTests(AccountGroupedFacetPayloadTestsCases1, PostgresTestCase):
    """One focused native test compares entire repository and real API objects."""

    def setUp(self):
        account_record_access.reset_record_schema_cache()
        account_record_access.initialize_record_schema()
        fixed = {
            "created_at": "2026-11-17T08:00:00+00:00",
            "updated_at": "2026-11-17T08:00:00+00:00",
            "plan_check_status": "success",
        }
        samples = {
            "live": {
                "email_source": "outlook", "registration_driver": " ROXY ",
                "current_plan_type": "free", "plus_promo_kind": "free_trial",
                "plus_trial_eligible": True, "access_token": "fixture-live-token",
                "token_expires_at": "2999-01-01T00:00:00+00:00",
                "password": "fixture-password", "totp_enabled": True,
                "deactivation_mail_detected": True, "codex_status": "success",
                "account_status": "active",
            },
            "historical": {
                "email_source": "icloud_hide", "current_plan_type": "plus",
                "extra_json": {"registration_driver": "protocol_oss"},
                "access_token": "fixture-expired-token",
                "token_expires_at": "2000-01-01T00:00:00+00:00",
                "deactivation_mail_scan_status": "success", "codex_status": "failed",
                "account_status": "deactivated", "email_invalid": True,
            },
            "blank": {
                "email_source": None, "codex_status": None,
                "current_plan_type": " ", "plan_type": "free",
            },
            "dynamic": {
                "email_source": "fixture_new_provider", "codex_status": "skipped",
                "current_plan_type": None, "plan_type": None,
                "extra_json": "{invalid-json",
            },
            "archived": {
                "archived": True, "email_source": "outlook",
                "registration_driver": "cloakbrowser", "current_plan_type": "pro",
                "codex_status": "success", "access_token": "fixture-invalid-token",
                "token_expires_at": "2999-01-01T00:00:00+00:00",
                "live_check_status": "failed", "live_check_http_status": " 403 ",
            },
        }
        self.ids = {
            name: account_record_fixtures.create_account({
                **fixed, "email": f"grouped-{name}@example.test", **values,
            })
            for name, values in samples.items()
        }
        # Fixed distant expiry dates keep sequential baseline/candidate calls
        # away from CURRENT_TIMESTAMP boundaries. No state is patched between.
        self.app = create_app(auth_code="grouped-facets-test")
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        self.headers = {"X-Auth-Code": "grouped-facets-test"}
