"""在隔离 PostgreSQL 验证账号领域受理、驱动冻结和集合事务。"""
from unittest.mock import patch

from config import account as account_config
from config.schema import ConfigSnapshot
from core.accounts.liveness import service as live_service
from core.accounts.plans import service as plan_service
from core.bulk_operations.adapters import submit_chunk
from core.storage import records
from core.storage.operations import bulk_common as common, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import domain_submission_work_facts as work_facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class DomainSubmissionTests(PostgresTestCase):
    def setUp(self):
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()

    def accounts(self, prefix, count=1, **extra):
        return record_fixtures.seed_accounts([
            {"email": f"{prefix}-{index}@example.test", "access_token": "synthetic-at",
             "created_at": "2026-10-15T10:00:00", "updated_at": "2026-10-15T10:00:00", **extra}
            for index in range(count)
        ])

    @staticmethod
    def targets(ids):
        return [{"target_round_id": account_id, "account_id": account_id} for account_id in ids]

    def test_token_refresh_freezes_preflight_driver_and_preserves_single_email_rule(self):
        account_id, = self.accounts("refresh", email_invalid=True)
        snapshot = {"refresh_at_proxy_mode": "direct"}
        context = {"operation_key": "token_refresh", "config_snapshot": snapshot, "batch_id": 1}

        def deployment_check(*, force_refresh, driver, config_snapshot):
            self.assertTrue(force_refresh)
            self.assertEqual("rust", driver)
            self.assertEqual(snapshot, config_snapshot)
            # 模拟老批次快照缺驱动值，部署检查后当前配置发生变化。
            account_config.ACCOUNT_AT_REFRESH_DRIVER = "browser_roxy"
            return None

        with patch.object(account_config, "ACCOUNT_AT_REFRESH_DRIVER", "rust"), patch.object(live_service, "deployment_unavailable", side_effect=deployment_check), work_facts.transaction_1():
            submitted, = work_facts.token_refresh_freezes_preflight_driver_and_preserves_single_email_rule_work_1(self.targets([account_id]), context)
        self.assertEqual("created", submitted["disposition"])
        row = record_fixtures.snapshot_account(account_id)
        data = store.get_run(submitted["run_id"])["data"]
        self.assertTrue(data["force_refresh"])
        self.assertEqual("rust", data["refresh_driver"])
        self.assertEqual("direct", data["proxy_source"])
        self.assertIs(data["explicit_proxy_requested"], False)
        self.assertIsNone(data["driver"])
        self.assertEqual("queued", row["live_check_status"])
        self.assertEqual(row["live_check_queued_at"], data["live_check_queued_at"])

        with (
            patch.object(live_service, "register_operation_handlers"),
            patch.object(live_service, "_append_log"),
            patch.object(live_service, "_captured_proxy_source", return_value="direct"),
            patch.object(live_service, "deployment_unavailable", return_value=None),
            patch.object(live_service.account_task_store, "submit_durable_operation",
                         return_value={"accepted": True, "task_id": 1, "run_id": 1}) as submit,
        ):
            live_service.enqueue_account_live_check(
                account_id=account_id, email=row["email"], force_refresh=True, driver="rust",
                account_request_key="domain-submission",
            )
        self.assertEqual({"force_refresh": True, "refresh_driver": "v2", "driver": None,
                          "proxy_source": "direct", "explicit_proxy_requested": False},
                         submit.call_args.kwargs["data"])

    def test_plan_payload_preserves_batch_offset_and_registration_followup_shape(self):
        account_id, = self.accounts("plan")
        snapshot = {"countries": ["JP", "VN"], "auto_refresh_at_enabled": False}
        context = {"operation_key": "plan_check", "parameters": {"timezone_offset_min": 0},
                   "config_snapshot": snapshot, "batch_id": 1}
        with work_facts.transaction_1():
            submitted, = work_facts.plan_payload_preserves_batch_offset_and_registration_followup_shape_work_3(self.targets([account_id]), context)
        data = store.get_run(submitted["run_id"])["data"]
        expected = {"countries": ["JP", "VN"], "timezone_offset_min": "0", "proxy_source": "pool"}
        self.assertEqual(expected, {key: data[key] for key in expected})
        self.assertEqual(snapshot, data["config_snapshot"])

        single_snapshot = ConfigSnapshot({"PLAN_CHECK_COUNTRIES": ["JP", "VN"]}, {}, revision=7)
        with (
            patch.object(plan_service, "register_operation_handlers"),
            patch.object(plan_service, "get_config_snapshot", return_value=single_snapshot) as current,
            patch.object(plan_service, "_captured_proxy_source", return_value="registration"),
            patch.object(plan_service.account_task_store, "submit_durable_operation",
                         return_value={"accepted": True, "task_id": 1, "run_id": 1}) as submit,
        ):
            for trigger in ("manual", "registration_auto", "registration_retry_plan_check"):
                plan_service.enqueue_account_plan_check(
                    account_id=account_id, email="plan-0@example.test", access_token="synthetic-at",
                    trigger=trigger, timezone_offset_min="0", source_job_id=7 if "retry" in trigger else None,
                    account_request_key=f"request-{trigger}",
                )
        manual, registration, retry = [call.kwargs for call in submit.call_args_list]
        self.assertEqual(expected, manual["data"])
        self.assertIs(single_snapshot, manual["config_snapshot"])
        self.assertEqual({"timezone_offset_min": "0", "proxy_source": "registration"}, registration["data"])
        self.assertEqual({"timezone_offset_min": "0", "proxy_source": "registration", "source_job_id": 7},
                         retry["data"])
        self.assertIs(current, registration["config_snapshot_provider"])
        self.assertIs(current, retry["config_snapshot_provider"])
        self.assertEqual(1, current.call_count)

    def test_queued_marker_and_task_run_roll_back_together(self):
        create_tasks = store.create_runtime_tasks_many
        for key, prefix in (("plan_check", "plan_check"), ("token_refresh", "live_check")):
            with self.subTest(operation=key):
                ids = self.accounts(key, count=2, **{f"{prefix}_status": "failed"})
                context = {"operation_key": key, "batch_id": 1, "config_snapshot": {"refresh_driver": "rust"}}

                def rollback_after_create(specs, *, conn):
                    receipts = create_tasks(specs, conn=conn)
                    self.assertEqual(2, len(receipts))
                    for account_id in ids:
                        row = records.get_row(records.ACCOUNTS, account_id, conn=conn)
                        self.assertEqual("queued", row[f"{prefix}_status"])
                    raise RuntimeError("模拟提交后事务失败")

                with (
                    self.assertRaisesRegex(RuntimeError, "模拟提交后事务失败"),
                    patch.object(live_service, "deployment_unavailable", return_value=None),
                    patch.object(store, "create_runtime_tasks_many", side_effect=rollback_after_create),
                    common.connect() as conn,
                ):
                    submit_chunk(conn, self.targets(ids), context)
                with common.connect() as conn, conn.cursor() as cursor:
                    for account_id in ids:
                        row = records.get_row(records.ACCOUNTS, account_id, conn=conn)
                        self.assertEqual("failed", row[f"{prefix}_status"])
                        self.assertIsNone(row.get(f"{prefix}_queued_at"))
                    for relation in ("operation_tasks", "operation_runs"):
                        cursor.execute(f"SELECT count(*) AS total FROM {common.table(relation)}")
                        self.assertEqual(0, cursor.fetchone()["total"])

    def test_adapter_sql_count_is_independent_of_target_count(self):
        import psycopg

        execute = psycopg.Cursor.execute
        statements = []

        def measured(cursor, query, *args, **kwargs):
            statements.append(str(query).split(None, 1)[0])
            return execute(cursor, query, *args, **kwargs)

        for key in ("plan_check", "token_refresh"):
            with self.subTest(operation=key):
                counts = []
                for count in (1, 24):
                    ids = self.accounts(f"{key}-{count}", count=count)
                    context = {"operation_key": key, "batch_id": 1, "config_snapshot": {"refresh_driver": "rust"}}
                    statements.clear()
                    with (
                        patch.object(live_service, "deployment_unavailable", return_value=None),
                        common.connect() as conn,
                        patch.object(psycopg.Cursor, "execute", measured),
                    ):
                        receipts = submit_chunk(conn, self.targets(ids), context)
                    self.assertEqual(["created"] * count, [item["disposition"] for item in receipts])
                    counts.append(len(statements))
                self.assertEqual(counts[0], counts[1])
