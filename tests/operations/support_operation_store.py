"""操作任务库测试的初始化、隔离日志和来源数据。"""
import json
from contextlib import contextmanager
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from core import account_task_store, db, operation_task_store
from core.storage import records as record_store
from core.operations import run_log as task_run_log
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


@contextmanager
def use_shanghai_source_time():
    """历史来源用本地墙上时间记录；在 UTC CI 中恢复当时的写入环境。"""
    try:
        with patch.dict(os.environ, {"TZ": "Asia/Shanghai"}):
            time.tzset()
            yield
    finally:
        time.tzset()


class OperationStoreFixture(PostgresTestCase):
    def setUp(self):
        self.task_log_tempdir = tempfile.TemporaryDirectory()
        self.task_log_root_patch = patch.object(task_run_log, "_LOG_ROOT", Path(self.task_log_tempdir.name))
        self.task_log_tasks_patch = patch.object(task_run_log, "_TASK_LOG_ROOT", Path(self.task_log_tempdir.name) / "tasks")
        self.task_log_root_patch.start()
        self.task_log_tasks_patch.start()
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        self.schema_patch.start()
        self.ready_patch.start()
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()

    def tearDown(self):
        self.ready_patch.stop()
        self.schema_patch.stop()
        self.task_log_tasks_patch.stop()
        self.task_log_root_patch.stop()
        self.task_log_tempdir.cleanup()

    def _seed_pending_registration(self):
        account_id = record_fixtures.create_account({
            "email": "pending@example.com",
            "access_token": "",
            "codex_status": "failed",
            "created_at": "2026-08-25T10:00:00",
            "updated_at": "2026-08-25T10:01:00",
            "extra_json": json.dumps({
                "account_password": "never-expose-this",
                "registration_checkpoint": "email_verification_pending",
            }),
        })
        job_id = record_fixtures.create_registration_job({
            "job_uuid": "job-pending-1",
            "email": "pending@example.com",
            "status": "partial_success",
            "job_type": "registration",
            "account_id": account_id,
            "created_at": "2026-08-25T10:00:00",
            "updated_at": "2026-08-25T10:02:00",
            "completed_at": "2026-08-25T10:02:00",
            "progress_stage": "complete",
            "progress_steps": {
                "email_otp": {"state": "success", "detail": "邮箱验证码已通过"},
                "profile": {"state": "failed", "detail": "停在 about-you"},
            },
            "error_message": "停在 about-you，未取得 session",
        })
        return account_id, job_id

    def _seed_running_debug_registration(self):
        job = db.create_job("icloud_hide")
        job_id = int(job["id"])
        db.update_job(job_id, status="running", email="debug-pause@example.test")
        db.update_job_progress(job_id, "submit_email", "running", "等待邮箱提交结果")
        task = operation_task_store.list_tasks(page_size=10, task_type="registration")["items"][0]
        return job_id, int(task["id"]), int(task["last_run_id"])

    def _seed_runtime_account(self, email="runtime@example.com"):
        return record_fixtures.create_account({
            "email": email,
            "access_token": "registered-token",
            "codex_status": "failed",
            "created_at": "2026-08-25T10:00:00",
            "updated_at": "2026-08-25T10:00:00",
        })
