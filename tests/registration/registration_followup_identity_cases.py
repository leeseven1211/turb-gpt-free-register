"""注册身份冲突的独立用例。"""
from __future__ import annotations
import importlib
import importlib.util
import json
import threading
from dataclasses import replace
from unittest.mock import patch
from core import db
from core.storage import registration
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_retry_followups_store_dbfacts1
from tests.storage_support import registration_retry_followups_store_dbfacts2
from tests.storage_support import registration_followup_facts


class RegistrationFollowupIdentityCases:
    def test_linked_attempt_and_root_snapshots_are_rechecked_under_the_collection_lock(self):
        api = self.api()
        root = team_registration_records.create_registration_job(
            {
                "email": "followup-1@example.test",
                "email_source": "outlook",
                "account_id": 1,
                "status": "partial_success",
                "job_type": "registration",
            }
        )
        attempt = registration.create_attempt(
            "followup-1@example.test",
            root_job_id=root,
            email_source="outlook",
            driver="protocol_oss_2",
        )
        team_registration_records.update_registration_job(root, {"attempt_id": attempt["id"]})
        source = team_registration_records.create_registration_job(
            {
                "root_job_id": root,
                "parent_job_id": root,
                "attempt_id": attempt["id"],
                "email": "followup-1@example.test",
                "email_source": "outlook",
                "account_id": 1,
                "status": "failed",
                "job_type": "registration",
            }
        )
        registration_retry_followups_store_dbfacts1.facts_linked_attempt_and_root_snapshots_are_rechecked_under_the_collection_lock_11(
            attempt
        )
        spec = replace(
            self.spec(1, "codex", source=db.get_job(source)),
            root=db.get_job(root),
            attempt=registration.get_attempt(attempt["id"]),
        )
        team_registration_records.update_registration_job(root, {"email_source": "email_butler"})
        reply = api.admit([spec])[source]
        self.assertFalse(reply["accepted"])
        self.assertIn("变化", reply["error"])
        self.assertFalse(any(row["task_type"] == "codex_retry" for row in registration_followup_facts.tasks()))
