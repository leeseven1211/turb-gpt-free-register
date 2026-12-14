"""流式归档测试的合成任务、事件、Run与诊断证据。"""
import json
import unittest
from core.storage import postgres
from tests.storage_support.isolation import require_isolated

_assertions = unittest.TestCase()

def seed_terminal_history():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {postgres.qualified('operation_tasks')}
                (task_uuid, source_system, source_id, task_type, target_type,
                 requested_action, status, completed_at)
            VALUES ('retention-task', 'retention-test', 'task', 'live_check',
                'account', 'live_check', 'success', now() - interval '8 days')
            RETURNING id
            """
        )
        task_id = cur.fetchone()[0]
        cur.execute(
            f"""
            INSERT INTO {postgres.qualified('operation_events')}
                (event_uuid, task_id, source_system, source_id, stage, message, detail)
            SELECT 'retention-event-' || seq, %s, 'retention-test', seq::text,
                'test', 'test.event', jsonb_build_object('ordinal', seq)
            FROM generate_series(1, 5) AS seq
            """,
            (task_id,),
        )
    return task_id


def retained_task_event_counts():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        return tuple(
            cur.execute(f"SELECT count(*) FROM {postgres.qualified(table)}").fetchone()[0]
            for table in ("operation_tasks", "operation_events")
        )


def seed_history_run(task_id, number=1):
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(
            f"""INSERT INTO {postgres.qualified('operation_runs')}
                (run_uuid, task_id, run_no, source_system, source_id, status)
                VALUES (%s, %s, %s, 'retention-test', %s, 'success') RETURNING id""",
            (f"history-run-{number}", task_id, number, str(number)),
        ).fetchone()[0]


def seed_diagnostic_history():
    require_isolated()
    task_id = seed_terminal_history()
    run_id = seed_history_run(task_id)
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='failed' WHERE id=%s", (run_id,))
        conn.execute(f"UPDATE {postgres.qualified('operation_events')} SET run_id=%s, event_type='stage.failed' "
                     "WHERE task_id=%s", (run_id, task_id))
        rows = conn.execute(f"SELECT id FROM {postgres.qualified('operation_events')} WHERE run_id=%s ORDER BY id",
                            (run_id,)).fetchall()
    return task_id, run_id, [r[0] for r in rows]


def record_primary_events(run_id, event_ids):
    require_isolated()
    from core.storage.operations import common, diagnostics

    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_runs')} WHERE id=%s FOR UPDATE", (run_id,))
        run = cur.fetchone()
        observation = {'primary': {'reason_code': 'internal.storage', 'evidence': {'source': 'structured',
                       'refs': [{'kind': 'event', 'event_id': str(i)} for i in event_ids]}}}
        diagnostic = diagnostics.prepare_diagnostic_cur(cur, run=run, observation=observation, legacy={})
        _assertions.assertEqual([str(i) for i in event_ids],
                         [t.split(':')[0] for t in diagnostic['basis']['evidence_tokens']])
        cur.execute(f"UPDATE {common._table('operation_runs')} SET diagnostic=%s::jsonb, "
                    "diagnostic_revision=diagnostic_revision+1, diagnostic_updated_at=now() WHERE id=%s",
                    (json.dumps(diagnostic), run_id))
    return diagnostic


def seed_terminal_tasks(count):
    require_isolated()
    with postgres.connect() as conn:
        return [row[0] for row in conn.execute(f"""INSERT INTO {postgres.qualified('operation_tasks')}
            (task_uuid, source_system, source_id, task_type, target_type, requested_action, status, completed_at)
            SELECT 'history-'||n, 'ordinary', n::text, 'test', 'test', 'test', 'success',
                   now()-interval '8 days' FROM generate_series(1,%s) n RETURNING id""", (count,))]


def seed_empty_terminal_batch():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(f"""INSERT INTO {postgres.qualified('operation_batches')}
            (batch_uuid,source_system,source_id,batch_type,title,status,completed_at)
            VALUES ('batch','history','batch','test','test','success',now()-interval '8 days')
            RETURNING id""").fetchone()[0]
