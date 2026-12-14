"""按场景拆分的回归用例；由原测试类组合并收集。"""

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
from tests.storage_support import (
    registration_retry_followups_store_registrationretryfollowupsstoretests_cases3_observer8,
)
from tests.storage_support import (
    registration_retry_followups_store_registrationretryfollowupsstoretests_cases3_observer9,
)
from tests.storage_support import (
    registration_retry_followups_store_registrationretryfollowupsstoretests_cases3_observer10,
)
from tests.storage_support import registration_followup_facts


class RegistrationRetryFollowupsStoreTestsCases3:
    def test_resolver_preserves_both_source_and_existing_setup_parent_contexts(self):
        from core.storage.operations.bulk_retry_tasks import lock_retry_parents_many

        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        source_parent = store.find_task_by_source("registration_jobs", str(spec.source["id"]))
        actual_parent = store.create_runtime_task(
            task_type="account_completion",
            account_id=None,
            email="followup-1@example.test",
            resource_family="completion_coordinator",
        )
        registration_retry_followups_store_dbfacts2.facts_resolver_preserves_both_source_and_existing_setup_parent_contexts_26(
            actual_parent, first
        )
        fresh = self.spec(1, "twofa", source=db.get_job(spec.source["id"]))
        observed_27_1, prepared = (
            registration_retry_followups_store_dbfacts2.facts_resolver_preserves_both_source_and_existing_setup_parent_contexts_27(
                actual_parent, fresh, source_parent
            )
        )
        self.assertEqual(sorted([source_parent["id"], actual_parent["id"]]), observed_27_1)
        self.assertTrue(prepared.replies[spec.source["id"]]["reused"])
        self.assertEqual([], prepared.rows)

    def test_prepare_rejects_parent_generation_changed_since_global_prelock(self):
        from psycopg.errors import SerializationFailure
        from core.storage.operations.bulk_retry_tasks import lock_retry_parents_many

        api = self.api()
        spec = self.spec(1, "codex")
        with self.assertRaises(SerializationFailure):
            registration_followup_facts.prepare_after_parent_generation_changed(spec)
        self.assertFalse(any(task["task_type"] == "codex_retry" for task in registration_followup_facts.tasks()))

    def test_commit_501_sources_bounds_each_write_payload_and_keeps_all_references(self):
        api = self.api()
        specs = self._many_specs("twofa")
        sizes = []

        replies = registration_retry_followups_store_dbfacts2.facts_commit_501_sources_bounds_each_write_payload_and_keeps_all_references_30(
            sizes, specs
        )
        self.assertEqual(501, len(replies))
        self.assertTrue(all(reply["accepted"] for reply in replies.values()), replies)
        self.assertTrue(sizes)
        self.assertLessEqual(max(sizes), 500, sizes)
        self.assertEqual(501, len(registration_followup_facts.tasks()))
        self.assertEqual(501, len(registration_followup_facts.runs()))
        for source in registration_followup_facts.all_registration_jobs():
            self.assertEqual(replies[source["id"]]["task_id"], source["registration_account_task_id"])

    def test_second_write_chunk_failure_rolls_back_first_chunk_stage_and_facts(self):
        api = self.api()
        specs = self._many_specs("plan_check")
        event_inserts = []

        failure = registration_followup_facts.commit_with_second_event_chunk_failure(specs, event_inserts)
        with self.assertRaisesRegex(RuntimeError, "second write chunk failed"):
            if failure is not None:
                raise failure
        self.assertEqual(2, len(event_inserts))
        self.assertEqual([], registration_followup_facts.tasks())
        self.assertEqual([], registration_followup_facts.runs())
        self.assertEqual([], registration_followup_facts.events())
        self.assertTrue(
            all(account["plan_check_status"] == "failed" for account in registration_followup_facts.accounts())
        )
        self.assertEqual("caller survives", db.get_account(1)["note"])

    def test_followup_collection_sql_is_constant_for_one_and_twenty_targets(self):
        api = self.api()
        owner_thread = threading.get_ident()
        for offset, action in ((0, "plan_check"), (21, "codex"), (42, "twofa")):
            with self.subTest(action=action):
                small = [self.spec(offset + 1, action)]
                large = [self.spec(index, action) for index in range(offset + 2, offset + 22)]
                counts = []
                for specs in (small, large):
                    queries = []

                    with registration_retry_followups_store_registrationretryfollowupsstoretests_cases3_observer10.observe_measured(
                        owner_thread, queries
                    ):
                        replies = api.admit(specs)
                    self.assertTrue(all(row["accepted"] for row in replies.values()), replies)
                    counts.append(len(queries))
                print(f"注册后处理{action}: 1目标SQL={counts[0]}, 20目标SQL={counts[1]}")
                self.assertGreater(counts[0], 0, counts)
                self.assertEqual(counts[0], counts[1], counts)
                self.assertLessEqual(counts[1], 30, counts)
