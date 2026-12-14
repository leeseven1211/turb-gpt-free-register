"""Codex 分面和总览的全局口径、查询次数与解码。"""

import json
import unittest


from core.storage import admin_repository as repo
from tests.storage_support.storage_query_capture import bound_statements
from tests.storage.codex_join_support import CodexJoinFixture


class CodexStatisticsTests(CodexJoinFixture):
    def test_empty_database_keeps_empty_facets_and_exact_zero_summary(self):
        for filters in ({}, {"archived": "all"}, {"archived": "only", "q": "absent"}):
            with self.subTest(filters=filters):
                result = self.listing(page=2, size=3, **filters)
                self.assertEqual(result["accounts"], [])
                self.assertEqual(result["total"], 0)
                self.assertEqual(result["facets"], {})
                self.assertEqual(result["summary"], {"total": 0, "exported": 0, "pending": 0})
                self.assertEqual((result["page"], result["page_size"], result["offset"], result["limit"]), (2, 3, 3, 3))

    def test_null_blank_and_padded_facets_merge_normalized_values(self):
        for ordinal, (plan, oauth) in enumerate(
            (
                (None, None),
                ("", ""),
                (" ", " "),
                (" PLUS ", " VALID "),
                ("plus", "valid"),
                ("PLUS", "VALID"),
            )
        ):
            self.credential(f"facet-{ordinal}.json", f"facet-{ordinal}@example.test", plan=plan, oauth_status=oauth)
        expected = {
            "plan": [{"value": "plus", "count": 3}],
            "oauth_status": [{"value": "valid", "count": 3}, {"value": "unknown", "count": 1}],
            "status": [{"value": "unexported", "count": 6}],
        }
        for filters, total in (({}, 6), ({"q": "no-matching-row"}, 0)):
            with self.subTest(filters=filters):
                result = self.listing(**filters)
                self.assertEqual(result["total"], total)
                self.assertEqual(result["facets"], expected)
                self.assertEqual(result["summary"], {"total": 6, "exported": 0, "pending": 6})

    def test_count_page_and_complete_global_statistics_use_three_real_sql_queries(self):
        self.account("Exported@example.test", {"sub2api_account_id": 0})
        self.account(" exported@example.test ", json.dumps({"sub2api_account_id": 82}))
        self.credential("exported.json", "exported@example.test", plan="plus", oauth_status="valid")
        self.credential("pending.json", "pending@example.test", plan=None, oauth_status=None)
        self.credential("archived.json", "archived@example.test", plan="team", oauth_status="expired", archived=True)
        expected_facets = {
            "plan": [{"value": "plus", "count": 2}, {"value": "team", "count": 1}],
            "status": [
                {"value": "exported", "count": 2},
                {"value": "archived", "count": 1},
                {"value": "unexported", "count": 1},
            ],
            "oauth_status": [
                {"value": "valid", "count": 2},
                {"value": "expired", "count": 1},
                {"value": "unknown", "count": 1},
            ],
        }
        cases = (
            ({}, 3),
            ({"archived": "only"}, 1),
            ({"plan": "plus", "status": "exported", "sub2api_id": "82"}, 1),
            ({"q": "no-matching-row"}, 0),
        )
        for filters, total in cases:
            with self.subTest(filters=filters):
                with bound_statements() as executed:
                    result = self.listing(size=2, **filters)
                self.assertEqual(result["total"], total)
                self.assertEqual(len(result["accounts"]), min(total, 2))
                self.assertEqual(result["facets"], expected_facets)
                self.assertEqual(result["summary"], {"total": 3, "exported": 2, "pending": 1})
                self.assertEqual(len(executed), 3, "count, page and one complete global statistics query")
                page_bindings = executed[1][1]
                page_values = tuple(page_bindings.values()) if isinstance(page_bindings, dict) else tuple(page_bindings)
                self.assertEqual(page_values[-2:], (2, 0))
                self.assertIn(executed[2][1], (None, (), []))

    def test_facets_are_global_and_summary_is_active_even_with_combined_or_empty_filters(self):
        self.account("Duplicate@example.test", {"sub2api_account_id": 101})
        self.account(" duplicate@example.test ", json.dumps({"sub2api_account_id": 202}))
        self.credential(
            "duplicate.json",
            "duplicate@example.test",
            plan="plus",
            account_id="oauth-shared",
            oauth_status="valid",
            oauth_expires_at="2099-01-01T00:00:00Z",
            expired="2099-01-01T00:00:00Z",
            access_token_preview="fixture-present",
            mtime="2026-10-20T12:00:00Z",
        )
        self.credential("pending.json", "pending@example.test", plan="free")
        self.credential("archived.json", "archived@example.test", plan="team", oauth_status="expired", archived=True)
        expected_facets = {
            "plan": {"plus": 2, "free": 1, "team": 1},
            "status": {"exported": 2, "unexported": 1, "archived": 1},
            "oauth_status": {"valid": 2, "missing": 1, "expired": 1},
        }
        expected_summary = {"total": 3, "exported": 2, "pending": 1}
        cases = (
            ({"archived": "all"}, 4),
            ({"archived": "only"}, 1),
            (
                {
                    "archived": "0",
                    "q": "duplicate",
                    "plan": "plus",
                    "status": "exported",
                    "oauth_status": "valid",
                    "account_id": "oauth-shared",
                    "sub2api_id": "202",
                    "date_from": "2026-10-20",
                    "date_to": "2026-10-20",
                    "expired_date": "2099-01-01",
                },
                1,
            ),
            ({"archived": "0", "q": "no-matching-record"}, 0),
        )
        for filters, total in cases:
            with self.subTest(filters=filters):
                result = self.listing(**filters)
                self.assertEqual(result["total"], total)
                self.assertEqual(len(result["accounts"]), total)
                self.assertEqual(self.facet_counts(result), expected_facets)
                self.assertEqual(result["summary"], expected_summary)
        self.assertEqual(repo.dashboard_aggregates()["codex"], expected_summary)


class CodexStatisticsDecodeTests(unittest.TestCase):
    @staticmethod
    def total_row():
        return {
            "grouping_mask": 7,
            "plan_value": None,
            "status_value": None,
            "oauth_value": None,
            "count": 9,
            "active_total": 6,
            "active_exported": 2,
        }

    def test_incomplete_or_unrecognized_grouping_result_cannot_be_reported_as_zero(self):
        decoder = getattr(repo, "_decode_codex_statistics", None)
        self.assertTrue(callable(decoder), "Codex global statistics need a validated decoder")
        for rows in (
            [],
            [self.total_row(), self.total_row()],
            [{**self.total_row(), "grouping_mask": 0}],
            [self.total_row(), {"grouping_mask": 1}],
        ):
            with self.subTest(rows=rows), self.assertRaises(RuntimeError):
                decoder(rows)
