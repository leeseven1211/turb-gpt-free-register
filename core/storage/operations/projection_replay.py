"""在现有投影 Worker 中消费来源待办，领取事务不跨越实际投影。"""
from __future__ import annotations

from collections import defaultdict
import logging

from core.storage import postgres, registration
from core.storage.operations import common
from core.storage.registration import projection_pending as pending

logger = logging.getLogger("core.storage.operation")


class _ReplaySuperseded(RuntimeError):
    """旧领取不得提交已经失效的映射。"""


def _project_sources(rows: list[dict]) -> set[int]:
    from core.runtime.execution_access import execution_owner_valid
    from core.storage.operations import projection
    from core.storage.operations.projection_fact_targets import FactTargetChanged, replay_stable_targets
    from core.storage.operations.projection_events import fact_projection_jobs, project_fact_ids

    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["kind"], int(row["source_id"]))].append(row)
    done = set()
    projected_jobs = set()
    facts = [source for kind, source in grouped if kind == "fact"]
    if facts:
        fact_rows = [row for row in rows if row["kind"] == "fact"]
        try:
            try:
                with common._connect() as conn, conn.cursor() as cur:
                    jobs = fact_projection_jobs(cur, facts)
                    stable = replay_stable_targets(cur, jobs)
                    if stable and (not execution_owner_valid() or not pending.owns(conn, fact_rows)):
                        raise _ReplaySuperseded("阶段事件提交前的事实待办领取已经失效")
            except FactTargetChanged:
                stable = set()
            for job_id in jobs:
                if job_id in stable:
                    continue
                if not execution_owner_valid():
                    raise _ReplaySuperseded("投影执行权已经失效")
                projection.sync_registration_job(job_id)
                projected_jobs.add(job_id)
            with common._connect() as conn, conn.cursor() as cur:
                projected = project_fact_ids(cur, facts)
                if not execution_owner_valid() or not pending.owns(conn, fact_rows):
                    raise _ReplaySuperseded("事实待办领取已经失效")
            done.update(row["id"] for row in rows if row["kind"] == "fact" and row["source_id"] in projected)
        except Exception as exc:
            logger.warning("注册事实待办投影失败，待办数 %s，异常类型 %s", len(facts), type(exc).__name__)
    for (kind, source), items in grouped.items():
        if not execution_owner_valid():
            break
        if kind == "fact":
            continue
        try:
            if kind == "job":
                if source not in projected_jobs:
                    projection.sync_registration_job(source)
            elif kind == "account":
                from core.storage.accounts.token_writes import _replay_session_projection

                _replay_session_projection(source)
            elif kind == "legacy_task":
                projection.sync_account_task(source)
            else:
                continue
            done.update(row["id"] for row in items)
        except Exception as exc:
            logger.warning("来源待办投影失败，类型 %s，来源 %s，异常类型 %s", kind, source, type(exc).__name__)
    return done


def replay_once(*, limit: int = 100) -> int:
    """处理一批来源，失败留待重试。不同 schema 的兼容投影不消费业务待办。"""
    from core.runtime.execution_access import execution_owner_valid

    if common._schema_name() != postgres.schema_name() or not execution_owner_valid():
        return 0
    registration.init()
    rows = pending.claim(limit=limit)
    if not rows:
        return 0
    done = _project_sources(rows)
    pending.settle(rows, done)
    return len(done)
