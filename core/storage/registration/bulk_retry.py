"""Admit validated registration retries under the same fences as the single-item path."""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from dataclasses import dataclass
import uuid

from core import db
from core.storage.orm.array_predicates import array_member
from core.operations.stages import normalize_stage
from core.storage import postgres, records, registration
from core.storage.operations import common, schema
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationBatch as Batch
from core.storage.registration.bulk_submission import _json


@dataclass(frozen=True)
class RetryAdmission:
    source: dict
    root: dict
    attempt: dict | None
    action: str
    email: str | None
    email_source: str
    account: dict | None
    batch_id: str | None
    batch_index: int | None
    batch_size: int | None
    workers: int
    config_snapshot: dict
    debug_enabled: bool

    @property
    def source_id(self) -> int:
        return int(self.source['id'])

    @property
    def root_id(self) -> int:
        return int(self.root['id'])

    @property
    def account_id(self) -> int | None:
        return int(self.account['id']) if self.account and self.account.get('id') is not None else None


_TERMINAL = ('success', 'failed', 'partial_success', 'stopped', 'cancelled', 'interrupted',
             'request_unknown', 'manual_reconcile')
_ACTIVE = ('pending', 'running', 'stopping')
_CHANGED = '原注册任务状态或身份已变化，请刷新后重试'


def _error(message: str, status: int = 409) -> dict:
    return {'ok': False, 'error': message, 'status': status}


def _advisory_locks(cur, keys: list[str]) -> None:
    if keys:
        cur.execute('''SELECT pg_advisory_xact_lock(hashtextextended(key, 0))
                       FROM (SELECT unnest(%s::text[]) AS key ORDER BY 1) AS ordered''', (keys,))


def _normalized_address(address) -> str:
    return str(address or '').strip().lower()


def _deleted_addresses(cur, addresses: list[str]) -> set[str]:
    from core.storage.email.local_inventory import TABLES

    if not addresses:
        return set()
    queries = [f"""SELECT lower(email) AS email FROM {postgres.qualified(spec.name)}
        WHERE lower(email)=ANY(%s) AND (status='tombstone' OR COALESCE(data->>'pool_deleted_at','')<>'')"""
        for spec in TABLES.values()]
    cur.execute(' UNION '.join(queries), [addresses] * len(queries))
    return {row['email'] for row in cur.fetchall()}


def admit(plans: list[RetryAdmission]) -> dict[int, tuple[dict, bool] | dict]:
    """Return created/reused Jobs or per-source validation errors in one transaction."""
    if not plans:
        return {}
    registration.init()
    schema.init_operation_schema()
    jobs = postgres.qualified('registration_jobs')
    attempts = postgres.qualified('registration_attempts')
    runs = postgres.qualified('registration_runs')
    tasks = common._table('operation_tasks')
    op_attempts = common._table('registration_attempts')
    projection_root = ("COALESCE(a.source_root_job_id,a.root_job_id)" if common._schema_name() == postgres.schema_name()
                       else "a.source_root_job_id")
    batches = common._table('operation_batches')
    queue = common._table('operation_projection_queue')
    ids = sorted({ident for p in plans for ident in (p.source_id, p.root_id)})
    roots = sorted({p.root_id for p in plans})
    with records.transaction() as conn, conn.cursor() as cur:
        _advisory_locks(cur, [f'registration-retry:{root}' for root in roots])
        batch_rows = orm.rows(cur, Batch, Batch.source_system == 'registration_batches',
            array_member(Batch.source_id, sorted({p.batch_id for p in plans if p.batch_id})), fields=[Batch.id, Batch.source_id])
        batch_ids = {row['source_id']: row['id'] for row in batch_rows}
        # The projection writer also locks queue rows before changing any projected facts.
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Queue.batch_id)
            .where(_mapped.any_values(_mapped.Queue.batch_id, sorted(batch_ids.values())))
            .order_by(_mapped.Queue.batch_id)
            .with_for_update(),
        )
        _mapped_result.fetchall()
        _mapped_result = _mapped.registration(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Fact))
            .where(
                _mapped.or_(
                    _mapped.any_values(_mapped.Fact.source_root_job_id, roots),
                    _mapped.any_values(_mapped.Fact.root_job_id, roots),
                )
            )
            .order_by(_mapped.Fact.id)
            .with_for_update(),
        )
        locked_attempts = {
            row["source_root_job_id"] or row["root_job_id"]: registration._row(row)
            for row in _mapped_result.fetchall()
        }
        _mapped_result = _mapped.registration(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Job))
            .where(_mapped.any_values(_mapped.Job.id, ids))
            .order_by(_mapped.Job.id)
            .with_for_update(key_share=True),
        )
        locked_jobs = {row["id"]: records.merge_row(records.JOBS, row) for row in _mapped_result.fetchall()}
        cur.execute(f"""SELECT DISTINCT ON (root_job_id) * FROM {jobs}
                       WHERE root_job_id=ANY(%s) AND status=ANY(%s) ORDER BY root_job_id,id""", (roots, list(_ACTIVE)))
        active_children = {row['root_job_id']: records.merge_row(records.JOBS, row) for row in cur.fetchall()}
        cur.execute(f"""SELECT COALESCE(root_job_id,id) AS root,
                       MAX(CASE WHEN data->>'retry_attempt' ~ '^[0-9]{{1,9}}$'
                                THEN (data->>'retry_attempt')::int ELSE 0 END) AS retry_no,
                       array_agg(id) FILTER (WHERE status='success' AND root_job_id IS NOT NULL) AS succeeded
                       FROM {jobs} WHERE id=ANY(%s) OR root_job_id=ANY(%s)
                       GROUP BY COALESCE(root_job_id,id)""", (roots, roots))
        history = {row['root']: row for row in cur.fetchall()}
        run_rows = _mapped.registration(
            cur,
            _mapped.select(
                _mapped.FactRun.attempt_id,
                (_mapped.func.max(_mapped.FactRun.run_no) + 1).label("next_run_no"),
                _mapped.func.bool_or(_mapped.FactRun.status.in_(("queued", "running"))).label("active"),
            ).where(_mapped.any_values(_mapped.FactRun.attempt_id, [a['id'] for a in locked_attempts.values()]))
            .group_by(_mapped.FactRun.attempt_id),
        ).fetchall()
        run_state = {row['attempt_id']: row for row in run_rows}
        cur.execute(f"""SELECT a.id,{projection_root} AS source_root_job_id,
                              a.target_status,t.id AS root_task_id
                       FROM {op_attempts} a JOIN {tasks} t ON t.attempt_id=a.id
                       AND t.source_system='registration_chains'
                       AND t.source_id={projection_root}::text || ':registration'
                       WHERE {projection_root}=ANY(%s)""", (roots,))
        projected = {row['source_root_job_id']: row for row in cur.fetchall()}
        addresses = sorted({address for p in plans for address in (
            _normalized_address(p.email),
            _normalized_address((locked_attempts.get(p.root_id) or {}).get('email')
                                or (locked_attempts.get(p.root_id) or {}).get('email_snapshot')),
        ) if address})
        _advisory_locks(cur, [f'registered-account:{a}' for a in addresses])
        deleted = _deleted_addresses(cur, addresses)
        account_ids = sorted({p.account_id for p in plans if p.account_id is not None})
        _mapped_result = _mapped.registration(
            cur,
            _mapped.select(_mapped.Account.id, _mapped.Account.email, _mapped.Account.updated_at)
            .where(_mapped.any_values(_mapped.Account.id, account_ids))
            .order_by(_mapped.Account.id)
            .with_for_update(key_share=True),
        )
        current_accounts = {row["id"]: row for row in _mapped_result.fetchall()}
        batch_ids[None] = None

        results = {}
        to_create = {}
        to_reuse = []
        legacy = []
        candidates = []
        for plan in plans:
            ident, root = plan.source_id, plan.root_id
            source = locked_jobs.get(ident)
            attempt = locked_attempts.get(root)
            if source is None:
                results[ident] = _error('任务不存在', 404)
            elif source['status'] not in _TERMINAL:
                results[ident] = _error(f"当前状态不支持重试：{source['status']}")
            elif (source != plan.source or locked_jobs.get(root) != plan.root or
                  attempt is not None and plan.attempt is not None and attempt != plan.attempt):
                results[ident] = _error(_CHANGED)
            elif any(sibling != ident for sibling in history[root]['succeeded'] or ()):
                results[ident] = _error('同一任务链已有成功任务')
            elif (_normalized_address(plan.email) in deleted or
                  _normalized_address((attempt or {}).get('email') or (attempt or {}).get('email_snapshot')) in deleted):
                results[ident] = _error('原邮箱已删除，不能继续注册')
            elif root in active_children:
                active = active_children[root]
                results[ident] = ((active, False) if active['job_type'] == plan.action else
                                  _error(f"已有其他类型重试任务 #{active['id']} 在排队或运行中"))
            elif plan.account_id is not None and (
                    not (current_account := current_accounts.get(plan.account_id)) or
                    current_account['updated_at'] != plan.account.get('updated_at') or
                    _normalized_address(current_account['email']) != _normalized_address(plan.email)
            ):
                results[ident] = _error(_CHANGED)
            elif (attempt is None or plan.attempt is None or root not in projected or plan.batch_id not in batch_ids
                  or source.get('attempt_id') != attempt['id'] or plan.root.get('attempt_id') != attempt['id']
                  or attempt.get('root_job_id') != root or attempt['id'] not in run_state):
                legacy.append(plan)
                candidates.append(plan)
            elif run_state[attempt['id']]['active']:
                results[ident] = _error('同一 Attempt 已有运行在排队或执行中')
            else:
                candidates.append(plan)

        if legacy:
            from core.storage.registration.bulk_retry_legacy import prepare

            prepare(cur, legacy, attempts=locked_attempts, projected=projected, batch_ids=batch_ids,
                    run_state=run_state)
        for plan in candidates:
            if run_state[locked_attempts[plan.root_id]["id"]]["active"]:
                results[plan.source_id] = _error('同一 Attempt 已有运行在排队或执行中')
            elif plan.root_id in to_create:
                to_reuse.append(plan)
            else:
                to_create[plan.root_id] = plan

        if to_create:
            inserted = _insert_facts(cur, list(to_create.values()), locked_attempts, run_state, history,
                                     projected, batch_ids)
            for plan in to_create.values():
                results[plan.source_id] = (inserted[plan.root_id], True)
            for plan in to_reuse:
                job = inserted[plan.root_id]
                results[plan.source_id] = ((job, False) if job['job_type'] == plan.action else
                                          _error(f"已有其他类型重试任务 #{job['id']} 在排队或运行中"))
    return results


from core.storage.registration.bulk_retry_commands import (
    _insert_facts,
)
