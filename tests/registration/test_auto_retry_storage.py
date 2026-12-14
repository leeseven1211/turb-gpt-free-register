"""自动重试使用持久化的候选与统计字段。"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from core.registration import auto_retry, service
from core.storage import records
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records


class AutoRetryStorageTests(PostgresTestCase):
    def test_retry_outcomes_update_original_registration_records(self):
        now = datetime(2026, 12, 11, tzinfo=timezone.utc)

        def failed_job(label, previous_count=0):
            return other_records.create_registration_job( {
                "job_uuid": label,
                "job_type": "registration",
                "status": "failed",
                "email": f"{label}@example.test",
                "completed_at": (now - timedelta(hours=1)).isoformat(),
                "auto_retry_count": previous_count,
            })

        started = failed_job("started")
        declined = failed_job("declined", previous_count=1)
        broken = failed_job("broken")
        with (
            patch.object(auto_retry, "_settings", return_value=(True, 2, 180)),
            patch.object(service, "retry_job", side_effect=[
                RuntimeError("retry unavailable"),
                {"ok": False, "error": "not retryable"},
                {"ok": True},
            ]) as retry,
        ):
            result = auto_retry.run_once(now=now)

        self.assertEqual({"enabled": True, "started": 1, "stopped": 1}, result)
        self.assertEqual([broken, declined, started], [item.args[0] for item in retry.call_args_list])
        started_row = other_records.snapshot_registration_job( started)
        self.assertEqual(1, started_row["auto_retry_count"])
        self.assertEqual("started", started_row["auto_retry_last_result"])
        declined_row = other_records.snapshot_registration_job( declined)
        self.assertEqual(2, declined_row["auto_retry_count"])
        self.assertIs(True, declined_row["auto_retry_disabled"])
        self.assertEqual("not retryable", declined_row["auto_retry_last_result"])
        broken_row = other_records.snapshot_registration_job( broken)
        self.assertEqual(1, broken_row["auto_retry_count"])
        self.assertEqual("RuntimeError: retry unavailable", broken_row["auto_retry_last_error"])
