"""注册重试后处理的候选读取与按序预锁。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from core.storage.orm.array_predicates import array_member
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run
from core.storage.orm.record_entities import AccountIdentity as Account


def _parents(cur, source_ids: list[int]) -> dict[int, dict]:
    cur.execute(
        f"""SELECT wanted.id AS source_job_id,parent.*
        FROM unnest(%s::bigint[]) wanted(id)
        JOIN LATERAL (
            SELECT task.* FROM {owner.common._table('operation_tasks')} task
            LEFT JOIN LATERAL (
                SELECT run.id FROM {owner.common._table('operation_runs')} run
                WHERE run.task_id=task.id AND run.source_system='registration_jobs'
                  AND run.source_id=wanted.id::text ORDER BY run.id DESC LIMIT 1
            ) original_run ON TRUE
            WHERE (task.source_system='registration_jobs' AND task.source_id=wanted.id::text)
               OR original_run.id IS NOT NULL
            ORDER BY CASE WHEN task.source_system='registration_jobs'
                AND task.source_id=wanted.id::text THEN 0 ELSE 1 END,original_run.id DESC LIMIT 1
        ) parent ON TRUE""",
        (source_ids,),
    )
    return {int(row["source_job_id"]): dict(row) for row in cur.fetchall()}


def _source_facts(cur, specs: list[RetryFollowup]):
    source_ids = sorted({int(spec.source["id"]) for spec in specs})
    job_ids = sorted(set(source_ids) | {
        int(spec.source.get("root_job_id") or spec.source["id"]) for spec in specs
    })
    attempt_ids = sorted({
        int(item["attempt_id"]) for spec in specs for item in (spec.source, spec.root or {})
        if item.get("attempt_id")
    } | {int(spec.attempt["id"]) for spec in specs if spec.attempt is not None})
    attempts = {}
    if attempt_ids:
        _mapped_result = _mapped.registration(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Fact))
            .where(_mapped.any_values(_mapped.Fact.id, attempt_ids))
            .order_by(_mapped.Fact.id)
            .with_for_update(),
        )
        attempts = {int(row["id"]): owner.registration._row(row) for row in _mapped_result.fetchall()}
    _mapped_result = _mapped.registration(
        cur,
        _mapped.select(*_mapped.columns(_mapped.Job))
        .where(_mapped.any_values(_mapped.Job.id, job_ids))
        .order_by(_mapped.Job.id)
        .with_for_update(key_share=True),
    )
    sources = {
        int(row["id"]): owner.records.merge_row(owner.records.JOBS, row) for row in _mapped_result.fetchall()
    }
    return sources, attempts


def _read(cur, specs: list[RetryFollowup], *, locked_parent_contexts: dict[int, int] | None = None):
    setup_sources = [f"registration-account-setup:{spec.source['id']}" for spec in specs if spec.action == "twofa"]
    existing = {row['source_id']: row for row in orm.rows(cur, Task,
        Task.source_system == 'webui_runtime', array_member(Task.source_id, setup_sources), order=(Task.id,))}
    parents = owner._parents(cur, [int(spec.source["id"]) for spec in specs if spec.action != "plan_check"])
    contexts = {parent["id"]: parent for parent in parents.values()}
    existing_parent_ids = sorted({task["parent_task_id"] for task in existing.values()
                                  if task.get("parent_task_id")} - contexts.keys())
    contexts.update({row['id']: row for row in orm.rows(cur, Task, array_member(Task.id, existing_parent_ids))})
    if locked_parent_contexts is not None:
        for parent_id, parent in contexts.items():
            if (parent_id not in locked_parent_contexts
                    or int(parent.get("last_run_id") or 0) != int(locked_parent_contexts[parent_id] or 0)):
                raise owner.SerializationFailure("注册父任务上下文已变化，请刷新后重试")
            contexts[parent_id] = {**parent, "__lock_acquired": True}
    else:
        batch_ids = sorted({int(row["batch_id"]) for row in contexts.values() if row.get("batch_id")})
        # 与注册投影一致，既有 queue/batch 锁先于 Job/账号和新子 Task。
        if batch_ids:
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(_mapped.Queue.batch_id)
                .where(_mapped.any_values(_mapped.Queue.batch_id, batch_ids))
                .order_by(_mapped.Queue.batch_id)
                .with_for_update(),
            )
            _mapped_result.fetchall()
            cur.execute("SELECT pg_advisory_xact_lock(id) FROM unnest(%s::bigint[]) item(id) ORDER BY id",
                        (batch_ids,))
            cur.fetchall()
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(_mapped.Batch.id)
                .where(_mapped.any_values(_mapped.Batch.id, batch_ids))
                .order_by(_mapped.Batch.id)
                .with_for_update(key_share=True),
            )
            _mapped_result.fetchall()
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Run.id)
            .where(
                _mapped.any_values(
                    _mapped.Run.id,
                    sorted(
                        {parent["last_run_id"] for parent in contexts.values() if parent.get("last_run_id")}
                    ),
                )
            )
            .order_by(_mapped.Run.id)
            .with_for_update(skip_locked=True),
        )
        parent_runs = {row["id"] for row in _mapped_result.fetchall()}
        # 未拿到 Run 的请求不能再抢其 Task，避免两请求拆开父锁后都判 busy。
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Task))
            .where(
                _mapped.any_values(
                    _mapped.Task.id,
                    sorted(
                        (
                            parent_id
                            for parent_id, parent in contexts.items()
                            if not parent.get("last_run_id") or parent["last_run_id"] in parent_runs
                        )
                    ),
                )
            )
            .order_by(_mapped.Task.id)
            .with_for_update(skip_locked=True),
        )
        parent_tasks = {row["id"]: dict(row) for row in _mapped_result.fetchall()}
        for parent_id, parent in contexts.items():
            locked = parent_tasks.get(parent["id"])
            contexts[parent_id] = {**parent, **(locked or {}), "__lock_acquired": bool(locked
                and locked.get("last_run_id") == parent.get("last_run_id")
                and (not parent.get("last_run_id") or parent["last_run_id"] in parent_runs))}
    parents = {source_id: contexts[parent["id"]] for source_id, parent in parents.items()}
    sources, attempts = owner._source_facts(cur, specs)
    stage_guard, stage_params = owner.stage_claims.stage_claim_guard("plan_check")
    account_ids = sorted({int(spec.account["id"]) for spec in specs})
    cur.execute(f"""WITH locked AS MATERIALIZED (
            SELECT *,({stage_guard}) AS plan_available FROM {owner.records._qualified(owner.records.ACCOUNTS)}
            WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED
        ) SELECT wanted.id AS wanted_id,locked.*
          FROM unnest(%s::bigint[]) wanted(id) LEFT JOIN locked USING(id)
          ORDER BY wanted.id""", (*stage_params, account_ids, account_ids))
    accounts = {}
    busy_accounts = set()
    for row in cur.fetchall():
        if row["id"] is None:
            busy_accounts.add(int(row["wanted_id"]))
            continue
        accounts[int(row["id"])] = {
            **owner.records.merge_row(owner.records.ACCOUNTS, row), "__plan_available": row["plan_available"],
        }
    # 区分不存在和正在被旧单项路径持有的账号；只读存在性不会反向等待业务锁。
    busy_accounts = {row["id"] for row in owner.fact_orm.rows(cur, Account, array_member(Account.id, sorted(busy_accounts)), fields=[Account.id])}
    _mapped_result = _mapped.operation(
        cur,
        _mapped.select(*_mapped.columns(_mapped.Task))
        .where(_mapped.any_values(_mapped.Task.id, sorted((row["id"] for row in existing.values()))))
        .order_by(_mapped.Task.id)
        .with_for_update(skip_locked=True),
    )
    locked_tasks = {row["id"]: dict(row) for row in _mapped_result.fetchall()}
    for source_name, task in list(existing.items()):
        locked = locked_tasks.get(task["id"])
        if locked_parent_contexts is not None and locked and locked.get("parent_task_id") != task.get("parent_task_id"):
            raise owner.SerializationFailure("原配置父任务上下文已变化，请刷新后重试")
        actual_parent = contexts.get(task.get("parent_task_id"))
        existing[source_name] = {**(locked or task),
            "__lock_acquired": bool(locked and locked.get("parent_task_id") == task.get("parent_task_id")),
            "__parent_lock_acquired": not task.get("parent_task_id") or bool(
                actual_parent and actual_parent["__lock_acquired"])}
    cur.execute(f"""SELECT latest.*,current_run.id AS current_run_id,current_run.status AS current_status
        FROM (SELECT DISTINCT ON (task_id) * FROM {owner.common._table('operation_runs')}
            WHERE task_id=ANY(%s) ORDER BY task_id,run_no DESC,id DESC) latest
        JOIN LATERAL (
            SELECT id,status FROM {owner.common._table('operation_runs')} current
            WHERE current.task_id=latest.task_id
            ORDER BY (status=ANY(%s)) DESC,run_no DESC,id DESC LIMIT 1
        ) current_run ON TRUE""",
        (sorted(row["id"] for row in existing.values()), list(owner.common._ACTIVE_RUN_STATUSES)))
    latest = {row["task_id"]: dict(row) for row in cur.fetchall()}
    active_rows = orm.rows(cur, Run, array_member(Run.account_id, sorted(accounts)), Run.resource_family == 'openai_interactive',
        Run.status.in_(owner._FAMILY_EXCLUSIVE), fields=[Run.id, Run.task_id, Run.account_id, Run.resource_family], order=(Run.id,))
    active = {}
    for row in active_rows:
        active.setdefault(row["account_id"], dict(row))
    return sources, accounts, parents, existing, latest, active, attempts, busy_accounts


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.registration.retry_followups as owner

RetryFollowup = owner.RetryFollowup
