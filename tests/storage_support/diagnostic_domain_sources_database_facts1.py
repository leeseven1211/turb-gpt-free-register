"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage.operations import diagnostics
from tests.storage_support.isolation import require_isolated


def event_scope_changes_keep_snapshot_and_invalidate_maintenance_evidence_facts_1(detail, event_id):
    from psycopg.types.json import Jsonb
    from core.storage.operations import common

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_events')} SET detail=%s WHERE id=%s", (Jsonb(detail), event_id))
        cur.execute(
            f"SELECT {diagnostics._event_detail_sql('e')} AS detail, {diagnostics.diagnostic_event_token_sql(event_alias='e')} AS token FROM {common._table('operation_events')} e WHERE e.id=%s",
            (event_id,),
        )
        read = cur.fetchone()
    return read


def adopted_summary_changes_token_without_changing_saved_snapshot_facts_2(baseline, run_id):
    from psycopg.types.json import Jsonb
    from core.storage.operations import common

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=%s WHERE id=%s",
            (Jsonb({**baseline, "password": "private", "private_context": {"run_id": 999}}), run_id),
        )


def job_identity_changes_token_without_changing_saved_snapshot_facts_3(job_id, run_id, summary):
    from psycopg.types.json import Jsonb
    from core.storage.operations import common

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET result_summary=%s WHERE id=%s",
            (Jsonb({**summary, "job_id": job_id + 1}), run_id),
        )


def registration_archive_changes_token_without_changing_saved_snapshot_facts_4(archived, extra, summary):
    from psycopg.types.json import Jsonb
    from core.storage.operations import common

    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('registration_runs')} SET result_summary=%s WHERE id=%s",
            (Jsonb({**summary, **extra}), archived["id"]),
        )
