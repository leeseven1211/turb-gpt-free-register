"""账号热筛选的存储投影、迁移与查询边界。"""
from core.storage.accounts import query as query_compiler
from unittest.mock import patch

from psycopg.rows import dict_row

from core.accounts import query
from core.accounts.password_status import password_auth_status
from core.storage import admin_repository as repo, postgres, records
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


class AccountFilterProjectionTests(PostgresTestCase):
    def setUp(self):
        records.init()
        repo.clear_account_facet_cache()

    def assert_projection_columns(self):
        self.assertIn("account_password_change_required", records.ACCOUNTS.generated)
        self.assertIn("account_quota_value", records.ACCOUNTS.generated)

    def test_password_projection_tracks_history_and_explicit_clear_on_write(self):
        self.assert_projection_columns()
        samples = [
            {}, {"last_password_auth_status": "change_required"},
            {"last_auth_error_code": " PASSWORD_RESET_REQUIRED "},
            {"live_check_error": "Roxy: OpenAI 要求修改密码后重新登录"},
            {"last_password_auth_status": "verified", "last_auth_error_code": "",
             "live_check_error": "password_change_required"},
            {"last_password_auth_status": "accepted", "last_auth_error_code": None,
             "live_check_error": "password_change_required"},
        ]
        with postgres.connect() as conn:
            for index, sample in enumerate(samples):
                account_id = record_fixtures.create_account({
                    "email": f"projection-{index}@example.test", **sample,
                })
                actual = conn.execute(
                    f"SELECT account_password_change_required FROM {postgres.qualified(records.ACCOUNTS.name)} WHERE id=%s",
                    (account_id,),
                ).fetchone()[0]
                self.assertEqual(actual, password_auth_status(sample) == "change_required")
        record_fixtures.update_account(account_id, {
            "last_password_auth_status": "verified", "last_auth_error_code": "",
        })
        self.assertEqual(repo.list_accounts(repo.PageRequest(filters={"id": str(account_id), "password": "change_required"}))["total"], 0)

    def test_narrow_predicates_keep_password_facts_and_quota_combinations(self):
        self.assert_projection_columns()
        ids = []
        for index, sample in enumerate([
            {"password": "synthetic", "last_password_auth_status": "change_required",
             "quota_windows": [{"kind": "daily"}], "email_source": "outlook"},
            {"last_auth_error_code": "password_reset_required", "quota_status": "failed",
             "email_source": "icloud_hide"},
            {"password": "synthetic", "quota_windows": [{"kind": "weekly"}, {"kind": "five_hour"}, {"kind": "weekly"}],
             "quota_status": "failed", "email_source": "outlook"},
        ]):
            ids.append(record_fixtures.create_account({"email": f"combined-{index}@example.test", **sample}))
        for filters, expected in [
            ({"password": "has"}, {ids[0], ids[2]}),
            ({"password": "none"}, {ids[1]}),
            ({"password": "change_required"}, set(ids[:2])),
            ({"password": "has,change_required"}, set(ids)),
            ({"password": "has,none"}, set(ids)),
            ({"password": "change_required", "source": "outlook", "quota": "daily"}, {ids[0]}),
            ({"quota": "five_hour+weekly"}, {ids[2]}),
        ]:
            with self.subTest(filters=filters):
                spec = query.from_legacy(filters=filters)
                sql, params = query_compiler.compile_query(spec)
                self.assertNotIn("jsonb_to_record", sql)
                self.assertNotIn("a.data", sql)
                with postgres.connect() as conn:
                    selected = {row[0] for row in conn.execute(
                        f"SELECT a.id FROM {postgres.qualified(records.ACCOUNTS.name)} a WHERE {sql}", params)}
                listed = repo.list_accounts(repo.PageRequest(filters=filters))
                self.assertEqual(selected, expected)
                self.assertEqual({row["id"] for row in listed["items"]}, expected)
                self.assertEqual(repo.list_account_statuses(repo.PageRequest(filters=filters), compact=True)["total"], len(expected))

    def test_versioned_upgrade_backfills_projections_without_rewriting_business_payload(self):
        self.assert_projection_columns()
        account_id = record_fixtures.create_account({
            "email": "upgrade-projection@example.test", "last_auth_error_code": "password_change_required",
            "quota_windows": [{"kind": "daily"}], "note": "保留原业务资料",
        })
        with postgres.connect(row_factory=dict_row) as conn:
            table = postgres.qualified(records.ACCOUNTS.name)
            before = conn.execute(f"SELECT data,updated_at FROM {table} WHERE id=%s", (account_id,)).fetchone()
            conn.execute(f"ALTER TABLE {table} DROP COLUMN account_password_change_required, DROP COLUMN account_quota_value")
            conn.execute(f"DELETE FROM {postgres.qualified(records._SCHEMA_MIGRATIONS)} WHERE version > 8")
            with patch.object(records, "_FORCE_SCHEMA_CHECK", False):
                records.ensure_record_schema(conn)
            after = conn.execute(f"SELECT data,updated_at,account_password_change_required,account_quota_value FROM {table} WHERE id=%s", (account_id,)).fetchone()
            self.assertEqual((after["data"], after["updated_at"]), (before["data"], before["updated_at"]))
            self.assertEqual((after["account_password_change_required"], after["account_quota_value"]), (True, "daily"))

    def test_bulk_compiler_does_not_call_the_admin_aggregate_repository(self):
        with patch.object(repo, "_compile_account_predicates", side_effect=AssertionError("查询依赖后台聚合")):
            sql, params = query_compiler.compile_query({"filters": {"password": ["has"]}})
        self.assertIn("account_has_password", sql)
        self.assertEqual(params, [])

    def test_combined_facets_plan_never_projects_the_wide_account_payload(self):
        record_fixtures.create_account({
            "email": "wide-projection@example.test", "email_source": "outlook",
            "last_password_auth_status": "change_required", "quota_windows": [{"kind": "daily"}],
            "history": [{"index": index, "result": "合成历史资料" * 120} for index in range(30)],
        })
        request = repo.PageRequest(filters={"password": "change_required", "quota": "daily", "source": "outlook"})
        where, params = repo._account_where("0", "", "", "", "", request.filters)
        sql, values, _ = repo._list_account_facet_query(
            postgres.qualified(records.ACCOUNTS.name), request, archived="0", plan="", q="",
            date_from="", date_to="", clause=" WHERE " + " AND ".join(where), params=params,
        )
        self.assertNotIn("a.data", sql)
        self.assertNotIn("jsonb_to_record", sql)
        with postgres.connect() as conn:
            plan = conn.execute("EXPLAIN (VERBOSE, FORMAT JSON) " + sql, values).fetchone()[0]
        def nodes(node):
            yield node
            for child in node.get("Plans", []):
                yield from nodes(child)

        # Seq Scan 的 VERBOSE Output 会列出物理行描述符；上层物化基集才是实际投影。
        base = next(node for node in nodes(plan[0]["Plan"]) if node.get("Subplan Name") == "CTE base")
        self.assertTrue(base["Output"])
        self.assertFalse(any("a.data" in field for field in base["Output"]))
        self.assertFalse(any(node.get("Function Name") in {"jsonb_to_record", "jsonb_array_elements"}
                             for node in nodes(plan[0]["Plan"])))
        self.assertEqual(repo.list_accounts(request)["total"], 1)

    def test_mail_scan_statuses_clear_previous_display_fields(self):
        account_id = record_fixtures.create_account({
            "email": "mail-state@example.test", "deactivation_mail_scan_status": "running",
        })
        status = repo.list_account_statuses(repo.PageRequest(), compact=True)["items"][0]
        self.assertEqual(status.get("deactivation_mail_scan_status"), "running")
        self.assertIn("deactivation_mail_subject", status)
        record_fixtures.update_account(account_id, {
            "deactivation_mail_scan_status": "success", "deactivation_mail_detected": False,
        })
        status = repo.list_account_statuses(repo.PageRequest(), compact=True)["items"][0]
        self.assertEqual(status["deactivation_mail_scan_status"], "success")
        self.assertIs(status["deactivation_mail_subject"], None)

    def test_predicate_compiler_never_reads_scope_capabilities(self):
        from core.storage.accounts import query as compiler
        with patch.object(postgres, "connect", side_effect=AssertionError("SQL 编译不应连接数据库")):
            compiler.compile_account_predicates("0", "", "", "", "", {}, team_scope="team", exclude_sales=True)
            for team in (False, True):
                for sales in (False, True):
                    scope = compiler.AccountQueryScope(team_available=team, sales_available=sales)
                    where, _ = compiler.compile_account_predicates(
                        "0", "", "", "", "", {}, team_scope="team", exclude_sales=True, scope=scope)
                    text = " AND ".join(where)
                    self.assertEqual("team_members" in text, team)
                    self.assertEqual("sales_items" in text, sales)
                    query_compiler.compile_query({"team_scope": "team"}, exclude_sales=True, scope=scope)

    def test_historical_mail_detection_has_the_same_boolean_in_list_and_polling(self):
        for index, detected in enumerate(("yes", "true", "1", True, "false", False, None)):
            account_id = record_fixtures.create_account({
                "email": f"mail-history-{index}@example.test", "deactivation_mail_detected": detected,
            })
            request = repo.PageRequest(filters={"id": str(account_id)})
            listed = repo.list_accounts(request, include_facets=False)["items"][0]
            status = repo.list_account_statuses(request, compact=True)["items"][0]
            expected = None if detected is None else str(detected).lower() in {"yes", "true", "1"}
            self.assertIs(listed.get("deactivation_mail_detected"), expected)
            self.assertIs(status.get("deactivation_mail_detected"), expected)

    def test_scope_probe_reuses_the_callers_connection_and_keeps_missing_tables_optional(self):
        from core.storage.accounts.query_scope import resolve_query_scope
        spec = query.normalize_query({"team_scope": "team"})
        for factory in (None, dict_row):
            with postgres.connect(row_factory=factory) as conn:
                with patch.object(postgres, "connect", side_effect=AssertionError("重复创建能力探测连接")):
                    scope = resolve_query_scope(spec, exclude_sales=True, conn=conn)
                    sql, _ = query_compiler.compile_query(spec, exclude_sales=True, scope=scope)
                self.assertEqual("team_members" in sql, scope.team_available)
                self.assertEqual("sales_items" in sql, scope.sales_available)
                # 即使两个可选领域尚未建表，也能在现有账号表上执行查询。
                conn.execute(f"SELECT a.id FROM {postgres.qualified(records.ACCOUNTS.name)} a WHERE {sql}").fetchall()
