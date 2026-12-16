"""一万条合成事实的查询计划、索引读收益和增量写入成本。"""
import json
import os
from pathlib import Path
from statistics import median
from unittest import skipUnless
from unittest.mock import patch

from core.storage import postgres
from core.storage.operations import common
from core.storage.operations.projection_events import _registration_event_candidates
from tests.storage_support.account_statement_capture import observe_statements
from tests.storage_support.isolation import require_isolated
from tests.storage_support.projection_benchmark import initialize
from tests.support_pg import PostgresTestCase

INDEXES = ("registration_events_job_id_idx", "registration_events_run_id_idx")


def prepare(conn):
    require_isolated()
    jobs, attempts, runs, events = (common._table(f"registration_{name}") for name in ("jobs", "attempts", "runs", "events"))
    conn.execute(f"""INSERT INTO {jobs} (job_uuid,created_at,updated_at,status,batch_id,data)
        SELECT 'index-job-'||n,'2026-12-10T04:20:00Z','2026-12-10T04:20:00Z','running',
               'index-batch-'||(n%100),'{{}}'::jsonb FROM generate_series(1,100) n""")
    conn.execute(f"""INSERT INTO {attempts} (attempt_uuid,source_root_job_id,root_job_id)
        SELECT 'index-attempt-'||id,id,id FROM {jobs}""")
    conn.execute(f"""UPDATE {jobs} j SET attempt_id=a.id FROM {attempts} a WHERE a.root_job_id=j.id""")
    conn.execute(f"""INSERT INTO {runs} (run_uuid,attempt_id,job_id,run_no,status)
        SELECT 'index-run-'||j.id,j.attempt_id,j.id,1,'success' FROM {jobs} j""")
    conn.execute(f"""INSERT INTO {events} (event_uuid,attempt_id,run_id,job_id,checkpoint,event_type,message)
        SELECT 'index-event-'||j.id||'-'||n,
               CASE WHEN n%3 IN (0,1) THEN other.attempt_id ELSE j.attempt_id END,
               CASE WHEN n%3=1 THEN r.id END,CASE WHEN n%3=0 THEN j.id END,
               'email_claimed','benchmark',repeat('x',128)
        FROM {jobs} j JOIN {runs} r ON r.job_id=j.id
        JOIN {jobs} other ON other.id=(j.id%100)+1 CROSS JOIN generate_series(1,100) n""")
    for table in (jobs, attempts, runs, events):
        conn.execute(f"ANALYZE {table}")


def legacy_query():
    return f"""SELECT e.*, rr.job_id AS run_job_id
        FROM {common._table('registration_events')} e
        LEFT JOIN {common._table('registration_runs')} rr ON rr.id=e.run_id
        LEFT JOIN {common._table('registration_attempts')} a ON a.id=e.attempt_id
        LEFT JOIN {common._table('registration_jobs')} direct_job ON direct_job.id=COALESCE(e.job_id, rr.job_id)
        LEFT JOIN {common._table('registration_jobs')} root_job ON root_job.id=COALESCE(a.root_job_id, a.source_root_job_id)
        WHERE COALESCE(direct_job.batch_id, root_job.batch_id)=%s ORDER BY e.created_at,e.id"""


def explain(conn, query, params):
    return conn.execute("EXPLAIN (ANALYZE,BUFFERS,WAL,FORMAT JSON) " + query, params).fetchone()["QUERY PLAN"][0]


def summarize(plans):
    names, scans = set(), set()
    def visit(node):
        if "Index Name" in node:
            names.add(node["Index Name"])
        if node["Node Type"] == "Seq Scan":
            scans.add(node.get("Relation Name"))
        for child in node.get("Plans", []):
            visit(child)
    for plan in plans:
        visit(plan["Plan"])
    return dict(execution_ms=round(median(plan["Execution Time"] for plan in plans), 3),
                shared_hit_blocks=median(plan["Plan"].get("Shared Hit Blocks", 0) for plan in plans),
                shared_read_blocks=median(plan["Plan"].get("Shared Read Blocks", 0) for plan in plans),
                wal_bytes=median(plan["Plan"].get("WAL Bytes", 0) for plan in plans),
                indexes=sorted(names), sequential_scans=sorted(scans))


def insert_plan(conn, suffix):
    jobs, events, runs = (common._table(f"registration_{name}") for name in ("jobs", "events", "runs"))
    query = f"""INSERT INTO {events} (event_uuid,attempt_id,run_id,job_id,checkpoint,event_type,message)
        SELECT %s||j.id||'-'||n,j.attempt_id,r.id,j.id,'email_claimed','benchmark-write',repeat('x',128)
        FROM {jobs} j JOIN {runs} r ON r.job_id=j.id CROSS JOIN generate_series(1,10) n"""
    conn.execute("SAVEPOINT cost_write")
    try:
        return explain(conn, query, (suffix,))
    finally:
        conn.execute("ROLLBACK TO SAVEPOINT cost_write")
        conn.execute("RELEASE SAVEPOINT cost_write")


@skipUnless(os.getenv("TURB_RUN_PROJECTION_BENCHMARK") == "1", "按需运行事实索引验收")
class ProjectionFactIndexCostTests(PostgresTestCase):
    def test_new_indexes_preserve_results_and_measure_cost(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        dependencies = initialize()
        with common._connect() as conn, conn.cursor() as cur:
            prepare(conn)
            captured = []
            with observe_statements(captured.append):
                expected = _registration_event_candidates(cur, "index-batch-0")
            query = captured[0]
            old = conn.execute(legacy_query(), ("index-batch-0",)).fetchall()
            self.assertEqual(old, expected)
            self.assertGreater(len(old), 50)
            for name in INDEXES:
                conn.execute(f"DROP INDEX {postgres.qualified(name)}")
            old_plans = [explain(conn, legacy_query(), ("index-batch-0",)) for _ in range(3)]
            before = [explain(conn, query, ("index-batch-0", "index-batch-0")) for _ in range(3)]
            write_before = [insert_plan(conn, f"before-{n}-") for n in range(3)]
            for name, column in zip(INDEXES, ("job_id", "run_id")):
                conn.execute(f"CREATE INDEX {postgres.quote_identifier(name)} ON {common._table('registration_events')} "
                             f"({column},id) WHERE {column} IS NOT NULL")
            sizes = {name: conn.execute("SELECT pg_relation_size(%s::regclass) AS n", (postgres.qualified(name),)).fetchone()["n"]
                     for name in INDEXES}
            after = [explain(conn, query, ("index-batch-0", "index-batch-0")) for _ in range(3)]
            write_after = [insert_plan(conn, f"after-{n}-") for n in range(3)]
            self.assertEqual(expected, _registration_event_candidates(cur, "index-batch-0"))
        report = dict(dependencies=dependencies, events=10000, batches=100, selected_events=len(expected),
                      write_rows_per_sample=1000, index_bytes=sizes,
                      legacy_query=summarize(old_plans), new_query_without_indexes=summarize(before),
                      new_query_with_indexes=summarize(after), write_without_indexes=summarize(write_before),
                      write_with_indexes=summarize(write_after),
                      plans=dict(legacy=old_plans, before=before, after=after, write_before=write_before, write_after=write_after))
        target = Path("logs/run/diagnostics/20261216-projection-fix/fact-index-results.json")
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
