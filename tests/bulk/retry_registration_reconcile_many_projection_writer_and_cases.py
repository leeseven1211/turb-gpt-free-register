"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.storage import records
from core.storage.operations import store
from core.storage.operations.bulk_retry_registration import reconcile_registration_many as reconcile_many
from tests.storage_support import retry_registration_reconcile_many_scenario
from tests.storage_support import retry_registration_reconcile_many_facts as facts


class RegistrationReconcileManyTestsPart2:
    def test_projection_writer_and_reconcile_share_queue_then_batch_lock_order(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        from psycopg import Cursor
        pairs, batch = self.fixture(1)
        queued, reconcile_started = threading.Event(), threading.Event()
        execute = Cursor.execute
        with facts.scope_1():
            facts.projection_writer_and_reconcile_share_queue_then_batch_lock_order_facts_1(batch)

        def projection_writer():
            retry_registration_reconcile_many_scenario.projection_writer_database_1(batch, queued, reconcile_started)

        def observed(cursor, query, params=None, **kwargs):
            if str(query).startswith(f"INSERT INTO {store._table('operation_projection_queue')}"):
                reconcile_started.set()
            return execute(cursor, query, params, **kwargs)

        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(projection_writer)
            self.assertTrue(queued.wait(10))
            try:
                with store._connect() as conn, conn.cursor() as cur, patch.object(Cursor, "execute", observed):
                    reconcile_many(cur, child_task_ids=[pairs[0]["child"]["id"]])
            finally:
                reconcile_started.set()
            writer.result(timeout=10)
        with facts.scope_1():
            observed_3 = facts.projection_writer_and_reconcile_share_queue_then_batch_lock_order_facts_3(batch)
            self.assertEqual(dict(observed_3), {"status": "running", "dirty": True, "worker_id": "isolated-writer"})

    def test_five_hundred_and_one_parent_results_are_written_in_bounded_chunks(self):
        import json
        from psycopg import Cursor
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {records._qualified(records.JOBS)}
                (id,created_at,updated_at,status,data)
                SELECT n,now()::text,now()::text,'partial_success','{{}}'::jsonb
                FROM generate_series(1,501) n""")
            children = store.create_runtime_tasks_many([
                {"task_type": "password_setup", "account_id": index, "email": f"chunk-{index}@example.test",
                 "source_system": "webui_runtime", "source_id": f"child-{index}",
                 "resource_family": "registration_completion",
                 "data": {"bulk_target_round_id": index}}
                for index in range(1, 502)], conn=conn)
            parents = store.create_runtime_tasks_many([
                {"task_type": "registration_resume", "account_id": index, "email": f"chunk-{index}@example.test",
                 "source_system": "registration_chains", "source_id": str(index),
                 "resource_family": "registration_chain",
                 "data": {"bulk_target_round_id": index + 1000, "completion_handoff": {
                    "task_id": children[index - 1]["task_id"], "run_id": children[index - 1]["run_id"]}}}
                for index in range(1, 502)], conn=conn)
            cur.execute(f"""UPDATE {store._table('operation_runs')} r
                SET source_id=t.source_id,status='partial_success'
                FROM {store._table('operation_tasks')} t WHERE t.id=r.task_id AND t.task_type='registration_resume'""")
            payload_sizes = []
            execute = Cursor.execute

            def measured(cursor, query, params=None, **kwargs):
                if "jsonb_to_recordset" in str(query):
                    for value in params or ():
                        if isinstance(value, str) and value.startswith("["):
                            payload_sizes.append(len(json.loads(value)))
                return execute(cursor, query, params, **kwargs)

            with patch.object(Cursor, "execute", measured):
                reconcile_many(cur, child_task_ids=[row["task_id"] for row in children])
            self.assertEqual(max(payload_sizes), 500)
            self.assertIn(1, payload_sizes)
            cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')} WHERE id=ANY(%s) AND status='waiting'",
                        ([row["run_id"] for row in parents],))
            self.assertEqual(cur.fetchone()["n"], 501)

    def test_batch_foreign_key_readers_do_not_block_queue_then_batch_reconciliation(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        from psycopg import Cursor
        pairs, batch = self.fixture(1)
        foreign_key_locked, queue_locked = threading.Event(), threading.Event()
        execute = Cursor.execute
        with facts.scope_1():
            facts.batch_foreign_key_readers_do_not_block_queue_then_batch_reconciliation_facts_5(batch)

        def concurrent_batch_member():
            retry_registration_reconcile_many_scenario.concurrent_batch_member_database_1(batch, foreign_key_locked, queue_locked)

        def observed(cursor, query, params=None, **kwargs):
            result = execute(cursor, query, params, **kwargs)
            if str(query).startswith(f"INSERT INTO {store._table('operation_projection_queue')}"):
                queue_locked.set()
            return result

        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(concurrent_batch_member)
            self.assertTrue(foreign_key_locked.wait(10))
            try:
                with store._connect() as conn, conn.cursor() as cur, patch.object(Cursor, "execute", observed):
                    reconcile_many(cur, child_task_ids=[pairs[0]["child"]["id"]])
            finally:
                queue_locked.set()
            writer.result(timeout=10)
        with store._connect() as conn:
            self.assertEqual(self.snapshot(conn, pairs[0]["parent"]["run"]["id"])["status"], "waiting")

    def test_legacy_advisory_refresh_and_reconciliation_keep_same_batch_lock_order(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        from psycopg import Cursor
        from core.storage.operations.bulk_retry_projection import refresh_batches_many
        pairs, batch = self.fixture(1)
        advisory_locked, enqueue_ready = threading.Event(), threading.Event()
        execute = Cursor.execute

        def concurrent_legacy_refresh():
            retry_registration_reconcile_many_scenario.concurrent_legacy_refresh_database_1(advisory_locked, batch, enqueue_ready)

        def observed(cursor, query, params=None, **kwargs):
            statement = str(query)
            if "pg_advisory_xact_lock" in statement:
                enqueue_ready.set()
            result = execute(cursor, query, params, **kwargs)
            if statement.lstrip().startswith(f"UPDATE {store._table('operation_batches')}"):
                enqueue_ready.set()
            return result

        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(concurrent_legacy_refresh)
            self.assertTrue(advisory_locked.wait(10))
            try:
                with store._connect() as conn, conn.cursor() as cur, patch.object(Cursor, "execute", observed):
                    batches = reconcile_many(cur, child_task_ids=[pairs[0]["child"]["id"]])
                    refresh_batches_many(cur, batches)
            finally:
                enqueue_ready.set()
            writer.result(timeout=10)
