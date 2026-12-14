"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import uuid
from unittest.mock import patch
from core.storage.operations import bulk, bulk_common as common, bulk_selections
from tests.storage_support import bulk_storage_scenario
from tests.storage_support import bulk_storage_facts as facts


class BulkStorageTestsPart2:
    def test_projection_is_idempotent_and_round_retry_resets_current(self):
        batch = self.batch(2)
        bulk.process_batch(batch["id"], self.submitter)
        bulk.project_pending()
        self.assertEqual(2, bulk.get_batch(batch["id"])["counts"]["queued"])
        self.assertEqual(0, bulk.project_pending())
        bulk_storage_scenario.projection_is_idempotent_and_round_retry_resets_current_database_6()
        bulk.project_pending()
        self.assertEqual(2, bulk.get_batch(batch["id"])["counts"]["failed"])
        retry = bulk.create_round(
            batch["id"],
            request_key=uuid.uuid4().hex,
            source={"view": "current"},
            selection={"kind": "result_filter", "outcomes": ["failed"]},
        )
        bulk.freeze_round(retry["id"])
        self.assertEqual(2, bulk.get_batch(batch["id"])["counts"]["pending_submit"])
        self.assertEqual(2, bulk.get_round(batch["id"], batch["round_id"])["counts"]["failed"])

    def test_cancel_unmaterialized_is_constant_execution_cost(self):
        batch = self.batch(5)
        command = bulk.request_control(
            batch["id"], request_key="cancel-1", action="cancel_not_started", expected_control_revision=1
        )
        replay = bulk.request_control(
            batch["id"], request_key="cancel-1", action="cancel_not_started", expected_control_revision=1
        )
        self.assertEqual(command["id"], replay["id"])
        bulk.settle_control(command["id"])
        bulk.settle_control(command["id"])
        self.assertEqual(5, bulk.get_batch(batch["id"])["counts"]["cancelled"])
        self.assertEqual(["cancelled"] * 5, [x["outcome"] for x in bulk.list_targets(batch["id"])["items"]])
        with facts.scope_1():
            observed_8 = facts.cancel_unmaterialized_is_constant_execution_cost_facts_8()
            self.assertEqual(0, observed_8["count"])

    def test_preparing_cancel_and_round_publish_order(self):
        batch = self.batch(1)
        one = bulk.create_round(
            batch["id"], request_key="round-one", source={"view": "current"}, selection={"kind": "all"}
        )
        two = bulk.create_round(
            batch["id"], request_key="round-two", source={"view": "current"}, selection={"kind": "all"}
        )
        self.assertTrue(bulk.freeze_round(two["id"])["deferred"])
        command = bulk.request_control(
            batch["id"],
            request_key="cancel-round",
            action="cancel_not_started",
            expected_control_revision=3,
            round_id=one["id"],
        )
        bulk.settle_control(command["id"])
        cancelled = bulk.get_round(batch["id"], one["id"])
        self.assertEqual("cancelled_before_freeze", cancelled["completion_reason"])
        self.assertIsNone(cancelled["target_count"])
        self.assertEqual("active", bulk.freeze_round(two["id"])["state"])

    def test_expired_lease_fences_stale_worker(self):
        self.accounts(1)
        selection = bulk.create_selection(
            request_key="lease-test",
            source={"kind": "query", "query": {}},
            operation_key="plan_check",
            config_revision="test-v1",
        )
        claimed = bulk.claim_work("selection", "one")[0]
        bulk_storage_scenario.expired_lease_fences_stale_worker_database_4(selection)
        second = bulk.claim_work("selection", "two")[0]
        self.assertGreater(second["fence"], claimed["fence"])
        with self.assertRaises(common.BulkError):
            bulk.freeze_selection(selection["id"], owner_id="one", fence=claimed["fence"])
        self.assertEqual(
            "ready", bulk.freeze_selection(selection["id"], owner_id="two", fence=second["fence"])["state"]
        )

    def test_real_adapter_normal_block_uses_bounded_sql(self):
        import psycopg
        from core.bulk_operations.adapters import submit_chunk

        selected = self.selection(self.accounts(100))
        batch = bulk.create_batch(
            request_key=uuid.uuid4().hex,
            selection_id=selected["id"],
            selection_revision=1,
            operation_key="plan_check",
            parameters={},
            config_revision="test-v1",
            max_concurrency=64,
        )
        statements = []
        execute = psycopg.Cursor.execute

        def measured(cursor, query, *args, **kwargs):
            statements.append(str(query).split(None, 1)[0])
            return execute(cursor, query, *args, **kwargs)

        with patch.object(psycopg.Cursor, "execute", measured):
            result = bulk.process_batch(batch["id"], submit_chunk, limit=100)
        self.assertEqual(100, result["submitted"])
        self.assertLessEqual(len(statements), 30, f"100账号正常块SQL次数={len(statements)}: {statements}")
        bulk.project_pending()
        self.assertEqual(100, bulk.get_batch(batch["id"])["counts"]["queued"])

    def test_concurrent_same_batch_request_returns_one_batch(self):
        from concurrent.futures import ThreadPoolExecutor

        selected = self.selection(self.accounts(3))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.consume(selected, key="concurrent-batch"), range(2)))
        self.assertEqual(results[0]["id"], results[1]["id"])
        self.assertEqual(1, sum(not item.get("reused") for item in results))

    def test_cancel_queued_and_preserve_owned_history(self):
        batch = self.batch(2)
        bulk.process_batch(batch["id"], self.submitter)
        bulk.project_pending()
        command = bulk.request_control(
            batch["id"], request_key="cancel-queued", action="cancel_not_started", expected_control_revision=1
        )
        bulk.settle_control(command["id"])
        bulk.project_pending()
        self.assertEqual(2, bulk.get_batch(batch["id"])["counts"]["cancelled"])
        with facts.scope_1():
            observed_10 = facts.cancel_queued_and_preserve_owned_history_facts_10(batch)
            runs = list(observed_10)
        self.assertEqual(len(runs), 2)
        for run in runs:
            self.assertEqual((run["status"], run["diagnostic_revision"]), ("cancelled", 1))
            self.assertEqual(run["diagnostic"]["primary"]["kind"], "control")
            self.assertEqual(run["diagnostic"]["primary"]["reason_code"], "user.interrupted")
        import psycopg

        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            with common.connect() as conn, conn.cursor() as cur:
                cur.execute(f"DELETE FROM {common.table('operation_runs')}")

    def test_replay_survives_config_change_and_parameters_are_bound(self):
        selected = self.selection(self.accounts(1))
        batch = self.consume(selected, key="config-replay")
        with patch(
            "core.bulk_operations.catalog.capture_settings",
            return_value={"config_revision": "new-version", "effective_settings": {}},
        ):
            self.assertEqual(batch["id"], self.consume(selected, key="config-replay")["id"])
        another = self.selection([1])
        with self.assertRaises(common.BulkError) as error:
            bulk.create_batch(
                request_key="different-params",
                selection_id=another["id"],
                selection_revision=1,
                operation_key="plan_check",
                parameters={"timezone_offset_min": 0},
                config_revision="test-v1",
            )
        self.assertEqual("selection_parameters_changed", error.exception.code)

    def test_plan_baseline_treats_missing_and_non_array_collections_as_null(self):
        cases = [
            ("sql_null", None), ("json_null", "null"), ("scalar_bool", "true"),
            ("scalar_number", "42"), ("scalar_text", '"unexpected"'), ("root_array", "[1,null]"),
            ("missing", "{}"),
            ("null_arrays", '{"plan_check_country_results":null,"account_promotions":null}'),
            ("empty_arrays", '{"plan_check_country_results":[],"account_promotions":[]}'),
            ("wrong_types", '{"plan_check_country_results":{},"account_promotions":"unexpected"}'),
        ]
        query = f"""WITH a AS (SELECT 'synthetic@example.test'::text AS email,'2026-10-15'::text AS created_at,
          'none'::text AS account_promotion_value,'free'::text AS plan_type,'free'::text AS current_plan_type,
          false AS deactivated,false AS archived,false AS account_has_password,false AS account_totp_enabled,
          false AS account_has_access_token,NULL::text AS codex_credential_state,'success'::text AS plan_check_status,
          true AS plan_check_ok,NULL::text AS plan_last_success_at,'none'::text AS plus_promo_kind,%s::jsonb AS data)
          SELECT {bulk_selections._account_select(plan_baseline=True)} FROM a"""
        with common.connect() as conn, conn.cursor() as cur:
            for label, payload in cases:
                with self.subTest(case=label):
                    cur.execute(query, (payload,))
                    plan = cur.fetchone()["plan_comparison"]
                    self.assertIsNone(plan["country_results"])
                    self.assertIsNone(plan["promotions"])
