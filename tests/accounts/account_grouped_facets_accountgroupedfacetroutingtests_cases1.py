from __future__ import annotations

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




class AccountGroupedFacetRoutingTestsCases1:
    def test_default_and_all_unfiltered_requests_use_grouping_with_empty_ui_keys(self):
        for kwargs in ({}, {"archived": "0"}, {"archived": "all"}):
            for filters in ({}, _EMPTY_ROUTE_FILTERS):
                with self.subTest(kwargs=kwargs, filters=filters):
                    statements, sql, helper_calls = self._capture(filters=filters, **kwargs)
                    self.assertEqual(len(statements), 2)
                    self.assertEqual(helper_calls, 1)
                    self.assertIn("GROUP BY GROUPING SETS", sql)
                    self.assertNotIn("CROSS JOIN LATERAL (VALUES", sql)

    def test_noncanonical_archive_literals_keep_existing_lateral_facets(self):
        for archived in (
            "only", "1", "true", "yes", "include", "ALL", " all ", "0 ",
            "", " ", "false", "00", None,
        ):
            with self.subTest(archived=archived):
                statements, sql, helper_calls = self._capture(archived=archived)
                self.assertEqual(len(statements), 2)
                self.assertEqual(helper_calls, 0)
                self.assertIn("CROSS JOIN LATERAL (VALUES", sql)
                self.assertNotIn("GROUP BY GROUPING SETS", sql)

    def test_every_nonempty_query_dimension_keeps_self_excluded_lateral_facets(self):
        # Ten enum filter keys plus the independent plan argument cover all
        # eleven facets; id/email, trial alias, search, dates and future keys
        # must also keep the original route even when a key is ignored today.
        filtered_requests = (
            ("source", {"source": "outlook,icloud_hide"}, {}),
            ("registration_driver", {"registration_driver": "roxy,protocol"}, {}),
            ("token", {"token": "has,expired"}, {}),
            ("password", {"password": "has,none"}, {}),
            ("promotion", {"promotion": "eligible,discount"}, {}),
            ("totp", {"totp": "enabled,disabled"}, {}),
            ("risk", {"risk": "detected,clear"}, {}),
            ("codex", {"codex": "success,skipped"}, {}),
            ("account_status", {"account_status": "active,deactivated"}, {}),
            ("email_status", {"email_status": "invalid,unmarked"}, {}),
            ("plan", {}, {"plan": "free,plus"}),
            ("search", {}, {"q": "备注:fixture"}),
            ("id", {"id": "42"}, {}),
            ("email", {"email": "fixture@example.test"}, {}),
            ("date_from", {}, {"date_from": "2026-11-01"}),
            ("date_to", {}, {"date_to": "2026-11-18"}),
            ("trial_alias", {"trial": "discount"}, {}),
            ("unknown_filter", {"future_dimension": "recorded-value"}, {}),
            ("unknown_filter_space", {"future_dimension": " "}, {}),
            ("plan_space", {}, {"plan": " "}),
            ("search_space", {}, {"q": " "}),
        )
        for archived in ("0", "all"):
            for name, filters, kwargs in filtered_requests:
                with self.subTest(archived=archived, dimension=name):
                    statements, sql, helper_calls = self._capture(
                        archived=archived, filters=filters, **kwargs,
                    )
                    expected_queries = (1 if name in {"search", "search_space"} else
                                        2 if name in {"id", "email", "date_from", "date_to", "unknown_filter_space"} else 3)
                    self.assertEqual(len(statements), expected_queries)
                    self.assertEqual(helper_calls, 0)
                    self.assertIn("CROSS JOIN LATERAL (VALUES", sql)
                    self.assertNotIn("GROUP BY GROUPING SETS", sql)

    def test_selected_promotion_match_is_projected_once_before_facet_fanout(self):
        _, sql, helper_calls = self._capture(
            filters={"promotion": "plus_50", "source": "outlook"},
        )
        self.assertEqual(helper_calls, 0)
        self.assertEqual(sql.count("AS __promotion_matches"), 1)
        self.assertEqual(sql.count("EXISTS (SELECT 1 FROM"), 1)
        self.assertIn("OR b.__promotion_matches", sql)

    def test_search_without_facets_skips_page_when_count_is_empty(self):
        statements, _, helper_calls = self._capture(q="备注:fixture", include_facets=False)
        self.assertEqual(len(statements), 1)
        self.assertEqual(helper_calls, 0)
        self.assertIn("count(*) as total", statements[0][0].lower())
