"""多个历史批次的即时统计必须集合计算，保持原状态优先级。"""
from core.storage.operations import store
from tests.storage_support import bulk_batch_projection as fixture
from tests.support_pg import PostgresTestCase
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class RetryBatchProjectionTests(PostgresTestCase):
    def setUp(self):
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()

    def batches(self, count):
        output = []
        for index in range(count):
            batch = store.create_runtime_batch(batch_type="twofa_setup", title=f"isolated-{index}",
                                               requested_count=1)
            task = store.create_runtime_task(task_type="twofa_setup", account_id=None,
                email=f"batch-{index}@example.test", batch_id=batch["id"])
            output.append((batch["id"], task["id"]))
        return output

    def test_twenty_batches_have_bounded_sql(self):
        fixtures = self.batches(20)
        with fixture.batch_projection_scope():
            fixture.set_task_statuses([(task_id, "failed") for _, task_id in fixtures])
            measured = fixture.refresh_statistics([batch_id for batch_id, _ in fixtures])
            self.assertEqual([{"status": row["status"], "failed_count": row["failed_count"]}
                              for row in fixture.batch_statistics()],
                             [{"status": "failed", "failed_count": 1}] * 20)
            self.assertLessEqual(measured["statement_count"], 5, f"{measured['statement_count']} SQL")

    def test_status_counts_root_child_and_completion_match_original(self):
        fixtures = self.batches(13)
        statuses = ["queued", "running", "success", "partial_success", "failed",
                    "deactivated", "unsupported", "attention_required", "interrupted",
                    "request_unknown", "manual_reconcile", "stopped", "cancelled"]
        with fixture.batch_projection_scope():
            fixture.set_task_statuses([(task_id, status) for (_, task_id), status in zip(fixtures, statuses, strict=True)])
            batch_ids = [batch_id for batch_id, _ in fixtures]
            fixture.refresh_statistics(batch_ids, original=True)
            expected = fixture.batch_statistics()
            fixture.reset_batch_completions()
            fixture.refresh_statistics(batch_ids)
            self.assertEqual(fixture.batch_statistics(), expected)

    def test_latest_child_status_and_skipped_count_keep_original_precedence(self):
        fixtures = self.batches(4)
        with fixture.batch_projection_scope():
            fixture.set_task_statuses([(task_id, "success") for _, task_id in fixtures])
            for index, (batch_id, task_id) in enumerate(fixtures):
                if index < 3:
                    fixture.add_child_status(batch_id, task_id, child_status=("failed", "queued", "waiting")[index],
                                             email=f"child-{index}@example.test")
                else:
                    fixture.set_skipped_count(batch_id, 1)
            fixture.refresh_statistics([batch_id for batch_id, _ in fixtures])
            self.assertEqual([row["status"] for row in fixture.batch_statistics()],
                             ["partial_success", "queued", "running", "partial_success"])

    def test_empty_and_missing_batches_keep_queued_without_completion(self):
        batch = store.create_runtime_batch(batch_type="twofa_setup", title="empty", requested_count=0)
        with fixture.batch_projection_scope():
            fixture.reset_batch_completions(status="failed", completed=True)
            fixture.refresh_statistics([batch["id"], batch["id"], 999999])
            row = fixture.batch_state(batch["id"])
            self.assertEqual({key: row[key] for key in ("status", "completed_at", "queued_count", "failed_count")},
                             {"status": "queued", "completed_at": None, "queued_count": 0, "failed_count": 0})

    def test_managed_batch_counts_are_left_to_managed_outbox_projection(self):
        from core.storage.operations import bulk
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        batch_id, task_id = self.batches(1)[0]
        with fixture.batch_projection_scope():
            fixture.set_task_statuses([(task_id, "failed")])
            fixture.add_managed_control(batch_id)
            fixture.refresh_statistics([batch_id])
            row = fixture.batch_state(batch_id)
            self.assertEqual({key: row[key] for key in ("status", "failed_count")},
                             {"status": "queued", "failed_count": 0})

    def test_five_hundred_and_one_batch_ids_are_split_before_queries(self):
        fixtures = self.batches(1)
        with fixture.batch_projection_scope():
            measured = fixture.refresh_statistics([fixtures[0][0], *range(10000, 10500)])
            self.assertEqual(max(measured["parameter_sizes"]), 500)
            self.assertIn(1, measured["parameter_sizes"])

    def test_historical_negative_skipped_count_still_counts_as_nonzero(self):
        batch = store.create_runtime_batch(batch_type="twofa_setup", title="historical", requested_count=0)
        with fixture.batch_projection_scope():
            fixture.set_skipped_count(batch["id"], -1)
            fixture.refresh_statistics([batch["id"]])
            row = fixture.batch_state(batch["id"])
            self.assertEqual({key: row[key] for key in ("status", "completed")}, {"status": "failed", "completed": True})
