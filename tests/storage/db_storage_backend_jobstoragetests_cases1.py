"""JobStorageTests 的分组测试；原测试类保留收集身份和生命周期。"""

from core import db


class JobStorageTestsCases1:
    def test_job_round_trip_through_table(self):
        job = db.create_job(email_source="outlook")
        fetched = db.get_job(job["id"])
        self.assertEqual(fetched["id"], job["id"])
        self.assertEqual(fetched["status"], job["status"])

    def test_job_progress_updates_persist(self):
        job = db.create_job(email_source="outlook")
        db.update_job(job["id"], status="running")
        self.assertEqual(db.get_job(job["id"])["status"], "running")
