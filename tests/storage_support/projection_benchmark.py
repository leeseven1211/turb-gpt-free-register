"""合成注册进度的固定工作量测量与独立数据库核账。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from importlib.metadata import version
from statistics import median, quantiles
from threading import Barrier, Event, local
from time import perf_counter, process_time
from unittest.mock import patch
from uuid import UUID, uuid4

from psycopg import Cursor
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row

from core import db
from core.operations.stages import normalize_stage
from core.storage import postgres, records, registration
from core.storage.operations import common, projection, store
from core.storage.orm.session import _Session
from tests.storage_support.isolation import require_isolated

STAMP = "2026-12-10T04:20:00Z"
STAGES = ("network", "email", "page", "authenticate", "profile", "complete")


def history(key, count):
    steps = {}
    for index in range(count):
        stage = STAGES[index % len(STAGES)]
        token = UUID(int=key * 10000 + index + 1).hex
        step = dict(transition_id=token, step_instance_id=token, route_attempt_no=1,
                    state="running", evidence="explicit", occurred_at=STAMP, started_at=STAMP, detail="合成进度")
        steps[stage] = {**step, "transitions": [*steps.get(stage, {}).get("transitions", []), step]}
    return steps


def initialize():
    require_isolated()
    config = conninfo_to_dict(postgres.database_url())
    assert (config["host"], config["port"], config["dbname"]) == ("127.0.0.1", "55432", "turb_test")
    assert common._schema_name() == postgres.schema_name()
    records.init()
    registration.reset_ready()
    registration.init()
    store.reset_ready()
    store.init()
    return {name: version(name) for name in ("psycopg", "SQLAlchemy")}


def seed(count, *, name, groups=1, size=23, emails=True):
    require_isolated()
    jobs = []
    for index in range(count):
        key = int(uuid4().int % (10**10))
        job = records.insert_row(records.JOBS, dict(
            job_uuid=uuid4().hex, email=f"bench-{key}@example.test" if emails else None,
            job_type="registration", status="running",
            batch_id=f"{name}-{index % groups}", batch_size=count // groups, batch_workers=50,
            route_attempt_no=1, progress_stage=STAGES[(size - 1) % len(STAGES)],
            created_at=STAMP, updated_at=STAMP, started_at=STAMP, progress_steps=history(key, size),
        ))
        projection.sync_registration_job(job)
        jobs.append(job)
    return jobs


def bind_emails(jobs):
    for job in jobs:
        db.update_job(job, email=f"bench-{job}@example.test")


def snapshot(jobs):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        rows = conn.execute(
            f"""SELECT e.*,e.xmin::text AS xmin FROM {common._table('operation_events')} e
                JOIN {common._table('operation_runs')} r ON r.id=e.run_id
                WHERE r.source_system='registration_jobs' AND r.source_id=ANY(%s)
                  AND e.source_system='registration_progress_events' ORDER BY e.id""", ([str(job) for job in jobs],),
        ).fetchall()
    return {row["id"]: row for row in rows}


def reconcile(jobs):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        rows = conn.execute(
            f"""SELECT j.id,j.data->'progress_steps' AS source_steps,j.data->>'progress_stage' AS source_stage,
                       r.progress_steps,r.progress_stage,t.current_stage
                FROM {common._table('registration_jobs')} j
                JOIN {common._table('operation_runs')} r ON r.source_system='registration_jobs' AND r.source_id=j.id::text
                JOIN {common._table('operation_tasks')} t ON t.last_run_id=r.id
                WHERE j.id=ANY(%s) AND r.status=j.status AND t.status=r.status""", (jobs,),
        ).fetchall()
        pending = conn.execute(
            f"SELECT count(*) AS n FROM {common._table('registration_projection_pending')}"
        ).fetchone()["n"]
    valid = sum(row["progress_stage"] == row["current_stage"] == normalize_stage(row["source_stage"])
                and row["progress_steps"] == common._scrub(row["source_steps"]) for row in rows)
    return valid, pending


def _summary(values):
    return dict(p50=round(median(values), 2), p95=round(quantiles(values, n=20, method="inclusive")[-1], 2),
                maximum=round(max(values), 2))


class Measurement:
    def __init__(self):
        self.local = local()

    @contextmanager
    def observing(self):
        execute, connect, session_init = Cursor.execute, postgres.connect, _Session.__init__
        full_sync = projection._upsert_registration_job

        def full_projection(*args, **kwargs):
            if getattr(self.local, "data", None) is not None:
                self.local.data["full_sync"] += 1
            return full_sync(*args, **kwargs)

        def observed(cursor, query, *args, **kwargs):
            data = getattr(self.local, "data", None)
            if data is not None:
                data["sql"] += 1
                sql = " ".join(str(query).replace('"', '').split()).upper()
                writing = sql.startswith(("INSERT ", "UPDATE ", "DELETE "))
                if "OPERATION_EVENTS" in sql and writing:
                    data["event_writes"] += 1
                lock_targets = sql.split("FOR UPDATE", 1)[1] if "FOR UPDATE" in sql else ""
                if lock_targets.startswith(" OF "):
                    lock_targets = lock_targets[4:].split(" SKIP LOCKED", 1)[0].split(" NOWAIT", 1)[0]
                elif "FOR UPDATE" in sql:
                    lock_targets = sql
                if writing or lock_targets:
                    for table in ("operation_projection_queue", "operation_batches"):
                        if table.upper() in (sql if writing else lock_targets):
                            data["shared_writes_or_locks"] += 1
            return execute(cursor, query, *args, **kwargs)

        def connected(*args, **kwargs):
            if getattr(self.local, "data", None) is not None:
                self.local.data["connections"] += 1
            return connect(*args, **kwargs)

        def session_started(instance, *args, **kwargs):
            if getattr(self.local, "data", None) is not None:
                self.local.data["sessions"] += 1
            return session_init(instance, *args, **kwargs)

        with patch.object(Cursor, "execute", observed), patch.object(postgres, "connect", connected), \
                patch.object(_Session, "__init__", session_started), \
                patch.object(projection, "_upsert_registration_job", full_projection):
            yield

    def call(self, action, gate):
        self.local.data = dict(sql=0, event_writes=0, shared_writes_or_locks=0, connections=0, sessions=0, full_sync=0)
        gate.wait(timeout=60)
        start = perf_counter()
        try:
            action()
            return {**self.local.data, "elapsed_ms": (perf_counter() - start) * 1000,
                    "start": start, "end": perf_counter()}
        finally:
            self.local.data = None


def _work(job, mode, repeat, source=None):
    if mode == "replay":
        projection.sync_registration_job(job)
    elif mode == "email":
        db.update_job(job, email=(source or records.get_row(records.JOBS, job))["email"])
    else:
        db.update_job_progress(job, "email_otp", detail=f"合成新增{repeat}")
        if mode == "mixed":
            source = source or records.get_row(records.JOBS, job)
            registration.advance_checkpoint(source["attempt_id"], "email_claimed", job_id=job,
                                            event_uuid=uuid4().hex, message="合成检查点")


def _consume(stop, capture):
    from core.storage.operations.projection_replay import replay_once
    cycles = 0
    capture.local.data = dict(sql=0, event_writes=0, shared_writes_or_locks=0, connections=0, sessions=0, full_sync=0)
    while not stop.is_set():
        replay_once()
        projection.run_projection_once(worker_id="benchmark-worker")
        cycles += 1
        stop.wait(.01)
    result = dict(cycles=cycles, **capture.local.data)
    capture.local.data = None
    return result


def settle():
    require_isolated()
    from core.storage.operations.projection_replay import replay_once
    for _ in range(200):
        replayed = replay_once()
        batch = projection.run_projection_once(worker_id="benchmark-final")
        if not replayed and batch is None:
            break


def run_round(jobs, *, mode, repeat):
    before, capture, stop = snapshot(jobs), Measurement(), Event()
    sources = {job: records.get_row(records.JOBS, job) for job in jobs}
    gate = Barrier(len(jobs))
    with ThreadPoolExecutor(len(jobs) + 1) as pool:
        # 相同池内预热 50 个实际连接，后续同步起跑。
        def warm(_):
            with common._connect():
                gate.wait(timeout=60)
        list(pool.map(warm, jobs))
        with capture.observing():
            cpu_start = process_time()
            consumer = pool.submit(_consume, stop, capture) if mode == "mixed" else None
            try:
                rows = list(pool.map(lambda job: capture.call(lambda: _work(job, mode, repeat, sources[job]), gate), jobs))
            finally:
                stop.set()
            consumed = consumer.result(timeout=60) if consumer else {}
            cpu = process_time() - cpu_start
    after = snapshot(jobs)
    changed = sum(after.get(key) != row for key, row in before.items())
    added = len(after) - len(before)
    metrics = dict(mode=mode, repeat=repeat, jobs=len(jobs), prior_events=len(before),
                   wall_ms=round((max(row["end"] for row in rows) - min(row["start"] for row in rows)) * 1000, 2),
                   cpu_ms=round(cpu * 1000, 2), elapsed_ms=_summary([row["elapsed_ms"] for row in rows]),
                   old_rows_changed=changed, added_events=added, consumer=consumed)
    for name in ("sql", "event_writes", "shared_writes_or_locks", "connections", "sessions", "full_sync"):
        metrics[name] = sorted({row[name] for row in rows})
    assert changed == 0, metrics
    assert added == (len(jobs) if mode in {"progress", "mixed"} else 0), metrics
    if mode != "replay":
        assert metrics["shared_writes_or_locks"] == [0], metrics
        assert metrics["full_sync"] == [0], metrics
    if mode in {"progress", "mixed"}:
        assert metrics["event_writes"] == [1], metrics
    else:
        assert metrics["event_writes"] == [0], metrics
    with postgres.connect(row_factory=dict_row) as conn:
        state = conn.execute(
            f"SELECT count(*) AS n,max(extract(epoch FROM now()-created_at))*1000 AS oldest_ms "
            f"FROM {common._table('registration_projection_pending')}"
        ).fetchone()
    metrics["pending_before_drain"] = state["n"]
    metrics["oldest_pending_ms"] = round(float(state["oldest_ms"] or 0), 2)
    drain_started = perf_counter()
    settle()
    metrics["drain_ms"] = round((perf_counter() - drain_started) * 1000, 2)
    mapped, pending = reconcile(jobs)
    assert mapped == len(jobs) and pending == 0, (mapped, pending, metrics)
    return metrics


def run_growth():
    results = []
    for size in (1, 23, 100):
        jobs = seed(1, name=f"growth-{size}", size=size)
        for mode in ("replay", "progress", "email"):
            # 分位数至少两个值，两个顺序调用仍只对同一 Job 追加一次转换。
            if mode == "progress":
                before = snapshot(jobs)
                capture = Measurement()
                with capture.observing():
                    row = capture.call(lambda: _work(jobs[0], mode, 0), Barrier(1))
                after = snapshot(jobs)
                assert all(after[key] == value for key, value in before.items())
                assert len(after) == len(before) + 1
                assert row["event_writes"] == 1 and row["shared_writes_or_locks"] == 0, row
                results.append(dict(history=size, **row))
            else:
                _work(jobs[0], mode, 0)
        settle()
        assert reconcile(jobs) == (1, 0)
    assert len({row["sql"] for row in results}) == 1, results
    return results
