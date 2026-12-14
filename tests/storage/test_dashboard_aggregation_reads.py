"""总览聚合保持历史口径，并使账号 JSON 读取量随账号数而非任务数增长。"""

from contextlib import contextmanager
from datetime import datetime, timedelta
import json


from core.storage import admin_repository as repository
from core.storage.registration import analytics
from tests.support_pg import PostgresTestCase
from tests.storage_support import dashboard_read_capture
from tests.storage_support import record_fixtures
from tests.storage_support import dashboard_aggregation_reads_row_facts1


class DashboardAggregationReadTests(PostgresTestCase):
    def setUp(self):
        dashboard_aggregation_reads_row_facts1.setUp_init_1()

    def _account(self, name, *, extra_json=None, **values):
        return record_fixtures.create_account(
            {
                "email": f"{name}@example.test",
                "password": "synthetic-password",
                "totp_secret": "synthetic-totp",
                "plan_check_status": "success",
                "codex_status": "success",
                "extra_json": {} if extra_json is None else extra_json,
                **values,
            }
        )

    def _job(self, name, account_id=None, *, status="success", created_at=None, **values):
        return record_fixtures.create_registration_job(
            {
                "job_uuid": name,
                "email": f"{name.split('-job')[0]}@example.test",
                "account_id": account_id,
                "status": status,
                "created_at": created_at or datetime.now().isoformat(),
                **values,
            }
        )

    @contextmanager
    def _account_json_reads(self):
        """在 PostgreSQL 实际执行时计数；结果和业务 SQL 都仍使用真实数据。"""
        with dashboard_read_capture.account_json_reads() as counts:
            yield counts

    def test_dashboard_reads_account_json_once_for_repeated_historical_jobs(self):
        account_id = self._account("repeated")
        today = datetime.now()
        for index in range(12):
            self._job(
                f"repeated-job-{index}",
                account_id,
                created_at=(today - timedelta(days=index % 2)).isoformat(),
            )

        with self._account_json_reads() as counts:
            result = repository.dashboard_aggregates(public_status=True, include_email_status=False)

        self.assertEqual(result["jobs"]["counts"], {"success": 12})
        self.assertEqual(result["jobs"]["today_counts"], {"success": 6})
        # account_totp_setup_pending 已提升为窄生成列，总览不再解压账号 JSONB。
        self.assertEqual(counts["reads"], 0)

    def test_daily_reads_account_evidence_once_and_ignores_repeated_registration_jobs(self):
        no_snapshot_id = self._account("daily-no-snapshot", created_at="2026-11-25T08:00:00+08:00")
        snapshot_id = self._account(
            "daily-repeated",
            created_at="2026-11-25T09:00:00+08:00",
            plan_last_success_result_json={"ok": True, "account_promotions": []},
        )
        for index in range(12):
            self._job(
                f"daily-repeated-job-{index}",
                snapshot_id,
                created_at=f"2026-11-{25 + index % 2}T08:00:00+08:00",
            )
            self._job(
                f"daily-no-snapshot-job-{index}",
                no_snapshot_id,
                created_at=f"2026-11-{25 + index % 2}T08:00:00+08:00",
            )

        with self._account_json_reads() as counts:
            result = analytics.registration_daily_analytics(
                date_from="2026-11-25",
                date_to="2026-11-26",
            )

        self.assertEqual(result["summary"]["accounts_total"], 2)
        self.assertEqual([row["accounts_total"] for row in result["rows"]], [2])
        self.assertEqual(result["summary"]["promotion_presence"], {"eligible": 0, "none": 0, "unknown": 2})
        # account_snapshot_presence 已提升为窄生成列，无有效优惠的历史快照无需回表解压 a.data。
        self.assertEqual(counts["reads"], 0)

    def test_missing_other_setup_requirements_skip_account_json(self):
        cases = (
            ("codex-missing", {"codex_status": "failed"}, {}),
            ("password-missing", {"password": ""}, {}),
            ("plan-missing", {"plan_check_status": "failed"}, {}),
            ("totp-missing", {"totp_secret": ""}, {}),
            ("twofa-disabled", {}, {"config_snapshot": {"twofa_enabled": False}}),
        )
        for name, values, job_values in cases:
            account_id = self._account(name, extra_json={"totp_setup_pending": True}, **values)
            self._job(
                f"{name}-job",
                account_id,
                created_at="2026-11-26T08:00:00+08:00",
                **job_values,
            )

        with self._account_json_reads() as counts:
            dashboard = repository.dashboard_aggregates(public_status=True, include_email_status=False)
        self.assertEqual(dashboard["jobs"]["counts"], {"success": 1, "partial_success": 4})
        self.assertEqual(counts["reads"], 0)

    def test_dashboard_keeps_current_setup_and_requested_status_rules(self):
        cases = (
            ("object-pending", {"totp_setup_pending": True}, "partial_success"),
            ("string-pending", json.dumps({"totp_setup_pending": "yes"}), "partial_success"),
            ("string-ready", json.dumps({"totp_setup_pending": False}), "success"),
            ("invalid-string", "{invalid", "success"),
            ("non-object", ["totp_setup_pending"], "success"),
        )
        for name, extra, _expected in cases:
            account_id = self._account(name, extra_json=extra)
            self._job(f"{name}-job", account_id, created_at="2026-11-26T08:00:00+08:00")
        pending = self._account("disabled-twofa", extra_json={"totp_setup_pending": True})
        self._job(
            "disabled-twofa-job",
            pending,
            created_at="2026-11-26T08:00:00+08:00",
            config_snapshot={"twofa_enabled": False},
        )
        self._job(
            "saved-partial-job",
            status="request_unknown",
            created_at="2026-11-26T08:00:00+08:00",
            requested_status="partial_success",
        )
        self._job(
            "nested-partial-job",
            status="manual_reconcile",
            created_at="2026-11-26T08:00:00+08:00",
            result_summary={"requested_status": "partial_success"},
        )
        running = self._account("running-account")
        self._job(
            "running-account-job",
            running,
            status="running",
            created_at="2026-11-26T08:00:00+08:00",
        )

        dashboard = repository.dashboard_aggregates(public_status=True, include_email_status=False)
        # 任务概览继续按当前账号完成性重算显式关联任务。
        self.assertEqual(dashboard["jobs"]["counts"], {"success": 5, "partial_success": 3, "failed": 1})
