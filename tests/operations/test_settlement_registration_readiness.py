"""用真实注册队列验证收尾期间的认领和事务回滚。"""
from contextlib import contextmanager
from unittest.mock import patch

from core import db
from core.operations import concurrency
from core.registration import admission
from core.storage.operations import permits, settlements
from tests.operations.test_settlement_claim_readiness import SettlementClaimReadinessCase


class SettlementRegistrationReadinessTests(SettlementClaimReadinessCase):
    def registration_job(self, account_id=None):
        data = {"config_snapshot": {"registration_driver": "roxy"}}
        source = db.create_job("outlook", data=data)
        if account_id is None:
            return db.get_job(source["id"])
        db.update_job(source["id"], status="failed")
        job, created = db.create_retry_job(source["id"], job_type="registration", email_source="outlook",
                                           account_id=account_id, data=data)
        self.assertTrue(created)
        return db.get_job(job["id"])

    @contextmanager
    def try_claim(self, job):
        result = admission.try_admit_job(job)
        try:
            yield result
        finally:
            if result.context is not None:
                try:
                    self.assertTrue(admission._rollback_unstarted_job(job["id"], result.context.execution_id))
                finally:
                    concurrency.release_execution(result.context)

    def test_dispatch_and_claim_only_registration_for_independent_account(self):
        same_account = self.registration_job(self.account_ids[0])
        unknown = self.registration_job()
        independent = self.registration_job(self.account_ids[1])
        with self.pending_settlement(settlements, "submit_intent", "settlement_pending") as original:
            self.assertEqual([independent], admission.dispatch_candidates([same_account, unknown, independent],
                                                                          limit=1))
            for job in (same_account, unknown):
                with self.subTest(job=job["id"]), self.try_claim(job) as result:
                    self.assertFalse(result, result.blocked_by)
                    self.assertIn("account_busy", result.blocked_by)
                    self.assertEqual("pending", db.get_job(job["id"])["status"])
                    self.assertFalse(concurrency.has_active_execution(f"registration_job:{job['id']}"))
            with self.try_claim(independent) as result:
                self.assertTrue(result, result.blocked_by)
                row = db.get_job(independent["id"])
                self.assertEqual(("running", result.context.execution_id), (row["status"], row["execution_id"]))
                self.assertTrue(permits.validate(original.permit_id, original.execution_id))
                self.assertTrue(permits.validate(result.context.permit_id, result.context.execution_id))

    def test_stale_registration_account_rolls_back_actual_claim(self):
        job = self.registration_job()
        candidate = {**job, "account_id": self.account_ids[1]}
        with self.pending_settlement(settlements, "submit_intent", "settlement_pending"):
            with patch.object(db, "claim_job_for_execution", wraps=db.claim_job_for_execution) as claim:
                with self.try_claim(candidate) as result:
                    claim.assert_called_once()
                    self.assertEqual(("account_busy",), result.blocked_by)
                    row = db.get_job(job["id"])
                    self.assertEqual("pending", row["status"])
                    self.assertEqual(job.get("started_at"), row.get("started_at"))
                    self.assertEqual(job.get("execution_id"), row.get("execution_id"))
                    self.assertFalse(concurrency.has_active_execution(f"registration_job:{job['id']}"))
