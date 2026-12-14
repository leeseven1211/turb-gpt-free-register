"""注册批量重试的后处理受理必须共享集合事务和原父任务身份。"""

from __future__ import annotations

import importlib
import importlib.util
import json
import threading
from dataclasses import replace
from unittest.mock import patch


from core import db
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_retry_followups_store_dbfacts1
from tests.storage_support import registration_retry_followups_store_dbfacts2
from tests.registration.registration_retry_followups_store_registrationretryfollowupsstoretests_cases1 import (
    RegistrationRetryFollowupsStoreTestsCases1,
)
from tests.registration.registration_retry_followups_store_registrationretryfollowupsstoretests_cases2 import (
    RegistrationRetryFollowupsStoreTestsCases2,
)
from tests.registration.registration_retry_followups_store_registrationretryfollowupsstoretests_cases3 import (
    RegistrationRetryFollowupsStoreTestsCases3,
)
from tests.storage_support import registration_retry_followups_store_observer14
from tests.storage_support import registration_followup_facts


class RegistrationRetryFollowupsStoreTests(
    RegistrationRetryFollowupsStoreTestsCases1,
    RegistrationRetryFollowupsStoreTestsCases2,
    RegistrationRetryFollowupsStoreTestsCases3,
    PostgresTestCase,
):
    def setUp(self):
        store.reset_ready()
        store.init()
        team_registration_records.seed_accounts(
            [
                {
                    "id": index,
                    "email": f"followup-{index}@example.test",
                    "access_token": "private-at",
                    "status": "success",
                    "plan_check_status": "failed",
                }
                for index in range(1, 64)
            ]
        )

    def api(self):
        name = "core.storage.registration.retry_followups"
        self.assertIsNotNone(importlib.util.find_spec(name), "缺少注册后处理集合受理边界")
        return importlib.import_module(name)

    def source(self, account_id):
        address = f"followup-{account_id}@example.test"
        source_id = team_registration_records.create_registration_job(
            {
                "email": address,
                "email_source": "outlook",
                "account_id": account_id,
                "status": "partial_success",
                "job_type": "registration",
            }
        )
        parent = store.create_runtime_task(
            task_type="registration",
            account_id=None,
            email=address,
            source_system="registration_jobs",
            source_id=str(source_id),
            resource_family="registration_chain",
        )
        registration_retry_followups_store_dbfacts1.facts_source_1(parent)
        return db.get_job(source_id), parent

    def spec(self, account_id, action, *, source=None, data=None, snapshot=None):
        api = self.api()
        source = source or self.source(account_id)[0]
        return api.RetryFollowup(
            source=source,
            account=db.get_account(account_id),
            action=action,
            data=data
            or (
                {"steps": ["twofa"], "source_job_id": source["id"], "task_trigger": "registration_job_retry"}
                if action == "twofa"
                else {}
            ),
            config_snapshot=snapshot
            or {
                "password_driver": "protocol",
                "twofa_driver": "protocol",
                "private_connection_secret": "must-not-persist",
            },
            config_allowlist=("password_driver", "twofa_driver"),
        )

    def _parent_transition_avoids_lock_inversion(self, *, different_existing_parent):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event

        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        parent = store.find_task_by_source("registration_jobs", str(spec.source["id"]))
        if different_existing_parent:
            parent = store.create_runtime_task(
                task_type="account_completion",
                account_id=None,
                email="followup-1@example.test",
                resource_family="completion_coordinator",
            )
            parent["last_run_id"] = parent["run"]["id"]
        registration_retry_followups_store_dbfacts1.facts__parent_transition_avoids_lock_inversion_18(
            different_existing_parent, first, parent
        )
        fresh = self.spec(1, "twofa", source=db.get_job(spec.source["id"]))
        parent_locked, request_account = Event(), Event()

        def parent_transition():
            registration_retry_followups_store_dbfacts1.facts__parent_transition_avoids_lock_inversion_19(
                parent, parent_locked, request_account
            )

        with ThreadPoolExecutor(max_workers=1) as pool:
            transition = pool.submit(parent_transition)
            try:
                self.assertTrue(parent_locked.wait(5))
                replies = registration_retry_followups_store_dbfacts1.facts__parent_transition_avoids_lock_inversion_20(
                    fresh, parent, request_account
                )
                self.assertIn(fresh.source["id"], replies)
            finally:
                request_account.set()
            transition.result(timeout=10)

    def _many_specs(self, action, count=501):
        api = self.api()
        source_ids = []
        registration_retry_followups_store_dbfacts2.facts__many_specs_29(count, source_ids)
        sources = registration_followup_facts.registration_sources(source_ids)
        accounts = {row["id"]: row for row in registration_followup_facts.accounts()}
        return [
            api.RetryFollowup(
                source=source,
                account=accounts[source["account_id"]],
                action=action,
                data={"steps": ["twofa"], "source_job_id": source["id"]} if action == "twofa" else {},
                config_snapshot={},
                config_allowlist=(),
            )
            for source in sources
        ]
