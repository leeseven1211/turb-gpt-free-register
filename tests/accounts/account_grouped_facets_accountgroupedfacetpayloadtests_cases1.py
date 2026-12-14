from __future__ import annotations
from contextlib import contextmanager
from unittest.mock import patch
from core.storage import admin_repository as admin
from core.storage.accounts import listing, listing_facets, promotion_offers
from tests.storage_support import account_record_fixtures

"""Regressions for the narrowly routed account-facet aggregation.

Breaks caught:
* Routing a filtered or noncanonical archive request through the measured
  unfiltered GROUPING SETS shape instead of the existing self-excluded query.
* Missing the default UI request because its column filters contain empty keys.
* Changing any repository or real HTTP payload field, revision included.
* Reporting equivalence while both responses are empty or the helper is unused.
"""

_EMPTY_ROUTE_FILTERS = {
    key: ""
    for key in (
        "id", "email", "source", "registration_driver", "token", "password",
        "promotion", "trial", "totp", "risk", "codex", "account_status",
        "email_status",
    )
}




class AccountGroupedFacetPayloadTestsCases1:
    def test_unfiltered_statistics_execute_in_read_only_transactions(self):
        connect = admin._connect

        @contextmanager
        def read_only_connection():
            with connect() as conn:
                conn.execute("SET TRANSACTION READ ONLY")
                yield conn

        # PostgreSQL itself rejects any write from either list query shape.
        # Seed writes happened in setUp and are outside these read transactions.
        with patch.object(listing, "_connect", side_effect=read_only_connection):
            for archived, expected_total in (("0", 4), ("all", 5)):
                with self.subTest(archived=archived):
                    request = admin.PageRequest(
                        page_size=2, filters=dict(_EMPTY_ROUTE_FILTERS),
                    )
                    with patch.object(
                        listing_facets, "_account_list_grouped_facets_eligible",
                        return_value=False,
                    ):
                        baseline = admin.list_accounts(request, archived=archived)
                    actual = admin.list_accounts(request, archived=archived)
                    self.assertEqual(actual, baseline)
                    self.assertEqual(actual["total"], expected_total)
                    self.assertEqual(len(actual["items"]), 2)

    def test_repository_and_real_http_preserve_every_payload_field(self):
        active_counts = {
            "source": {"outlook": 1, "icloud_hide": 1, "fixture_new_provider": 1},
            "registration_driver": {"unknown": 2, "roxy": 1, "protocol_oss": 1},
            "token": {"none": 2, "has": 1, "expired": 1},
            "password": {"none": 3, "has": 1},
            "plan": {"free": 2, "plus": 1, "unqueried": 1},
            "promotion": {
                "not_applicable": 2, "free_trial": 1,
                promotion_offers.offer_key("plus", "free_trial", None, None, None): 1,
                "pending": 1,
            },
            "totp": {"disabled": 3, "enabled": 1},
            "risk": {"pending": 2, "detected": 1, "clear": 1},
            "codex": {"success": 1, "failed": 1, "skipped": 1},
            "account_status": {"active": 3, "deactivated": 1},
            "email_status": {"unmarked": 3, "invalid": 1},
            "quota": {"unqueried": 4},
        }
        all_counts = {
            "source": {"outlook": 2, "icloud_hide": 1, "fixture_new_provider": 1},
            "registration_driver": {
                "unknown": 2, "roxy": 1, "protocol_oss": 1, "cloakbrowser": 1,
            },
            "token": {"none": 2, "has": 1, "expired": 1, "invalid_403": 1},
            "password": {"none": 4, "has": 1},
            "plan": {"free": 2, "plus": 1, "unqueried": 1, "pro": 1},
            "promotion": {
                "not_applicable": 3, "free_trial": 1,
                promotion_offers.offer_key("plus", "free_trial", None, None, None): 1,
                "pending": 1,
            },
            "totp": {"disabled": 4, "enabled": 1},
            "risk": {"pending": 3, "detected": 1, "clear": 1},
            "codex": {"success": 2, "failed": 1, "skipped": 1},
            "account_status": {"active": 4, "deactivated": 1},
            "email_status": {"unmarked": 4, "invalid": 1},
            "quota": {"unqueried": 5},
        }
        scopes = (
            ({}, {}, [self.ids[name] for name in ("dynamic", "blank", "historical", "live")],
             active_counts),
            ({"archived": "all"}, {"archived": "all"},
             sorted(self.ids.values(), reverse=True), all_counts),
        )
        for repository_kwargs, http_kwargs, expected_ids, expected_counts in scopes:
            with self.subTest(archived=repository_kwargs.get("archived", "default")):
                request = admin.PageRequest(
                    page=1, page_size=50, filters=dict(_EMPTY_ROUTE_FILTERS),
                )
                with (
                    patch.object(listing_facets, "_account_list_grouped_facets_eligible", return_value=False),
                    patch.object(
                        listing_facets, "_account_list_grouped_facets_sql",
                        wraps=listing_facets._account_list_grouped_facets_sql,
                    ) as baseline_helper,
                ):
                    baseline = admin.list_accounts(request, **repository_kwargs)
                baseline_helper.assert_not_called()
                with patch.object(
                    listing_facets, "_account_list_grouped_facets_sql",
                    wraps=listing_facets._account_list_grouped_facets_sql,
                ) as grouped:
                    actual = admin.list_accounts(request, **repository_kwargs)
                grouped.assert_called_once()
                self.assertEqual(actual, baseline)
                self.assertEqual(actual["total"], len(expected_ids))
                self.assertEqual([item["id"] for item in actual["items"]], expected_ids)
                self.assertTrue(actual["revision"])
                self.assertEqual(
                    {
                        facet: {item["value"]: item["count"] for item in values}
                        for facet, values in actual["facets"].items()
                    },
                    expected_counts,
                )
                query = {"paged": "1", "page_size": 50, **http_kwargs}
                with (
                    patch.object(listing_facets, "_account_list_grouped_facets_eligible", return_value=False),
                    patch.object(
                        listing_facets, "_account_list_grouped_facets_sql",
                        wraps=listing_facets._account_list_grouped_facets_sql,
                    ) as http_baseline_helper,
                ):
                    baseline_response = self.client.get(
                        "/api/accounts", query_string=query, headers=self.headers,
                    )
                http_baseline_helper.assert_not_called()
                self.assertEqual(baseline_response.status_code, 200)
                baseline_json = baseline_response.get_json()
                with patch.object(
                    listing_facets, "_account_list_grouped_facets_sql",
                    wraps=listing_facets._account_list_grouped_facets_sql,
                ) as http_grouped:
                    actual_response = self.client.get(
                        "/api/accounts", query_string=query, headers=self.headers,
                    )
                http_grouped.assert_called_once()
                self.assertEqual(actual_response.status_code, 200)
                actual_json = actual_response.get_json()
                self.assertEqual(actual_json, baseline_json)
                self.assertEqual(actual_json["total"], len(expected_ids))
                self.assertEqual([item["id"] for item in actual_json["items"]], expected_ids)
                self.assertEqual(actual_json["revision"], actual["revision"])
                self.assertEqual(actual_json["facets"], actual["facets"])
                self.assertTrue(actual_json["compact"])
                self.assertEqual(actual_json["search_terms"], [])

    def test_account_facet_cache_hits_and_invalidates_when_rows_change(self):
        import psycopg
        admin.clear_account_facet_cache()
        facet_queries = 0
        execute = psycopg.Cursor.execute

        def trace(cursor, statement, params=None, **kwargs):
            nonlocal facet_queries
            if "GROUP BY GROUPING SETS" in str(statement):
                facet_queries += 1
            return execute(cursor, statement, params, **kwargs)

        request = admin.PageRequest(page=1, page_size=50, filters={})
        with patch.object(psycopg.Cursor, "execute", trace):
            first = admin.list_accounts(request, include_facets=True)
            second = admin.list_accounts(request, include_facets=True)
            self.assertEqual(facet_queries, 1)
            self.assertEqual(first["facets"], second["facets"])

            account_record_fixtures.create_account({
                "email": "facet-extra@example.test",
                "created_at": "2026-11-18T08:00:00+00:00",
                "updated_at": "2026-11-18T08:00:00+00:00",
                "email_source": "outlook",
                "registration_driver": "protocol",
                "current_plan_type": "free",
            })
            third = admin.list_accounts(request, include_facets=True)
            self.assertEqual(facet_queries, 2)
            self.assertEqual(third["total"], first["total"] + 1)
