"""注册诊断的当前来源核验、维护与历史更正。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from collections.abc import Mapping
from contextlib import nullcontext

from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run, DiagnosticRevision
from sqlalchemy import func, case, literal
from sqlalchemy.dialects.postgresql import JSONB, array


def _correct_registration_failure_projection(
    cur, *, job_id: int, error_message: str, diagnostic_summary: dict,
) -> None:
    """在调用方事务内只更正现有错误投影，不重建任务或推导账号状态。"""
    cur.execute(
        "SELECT to_regclass(%s) AS runs, to_regclass(%s) AS tasks",
        (f"{_common._schema_name()}.operation_runs", f"{_common._schema_name()}.operation_tasks"),
    )
    tables = cur.fetchone()
    if not tables["runs"] or not tables["tasks"]:
        return
    run = orm.first(cur, Run, Run.source_system == 'registration_jobs', Run.source_id == str(int(job_id)),
                    fields=[Run.id, Run.task_id])
    if not run:
        return
    # 与常规投影保持任务先于执行实例的加锁顺序。
    orm.first(cur, Task, Task.id == run["task_id"], fields=[Task.id], lock=True)
    category, code, message = _common._error_fields(
        error_message, stage="email_otp", task_type="registration",
        result_summary=diagnostic_summary, task_status="failed",
    )
    # 受控字段已由注册更正入口验证；不用 _json 重新过滤原恢复事实。
    patch = {key: diagnostic_summary[key] for key in ("cause_code", "registration_diagnostics")}
    orm.change(cur, Run, {
        'error_category': category, 'error_code': code, 'error_message': message,
        'result_summary': func.coalesce(Run.result_summary, literal({}, type_=JSONB))
            .op('||')(literal(patch, type_=JSONB)),
        'progress_steps': case(
            (Run.progress_steps['email_otp']['state'].astext == 'failed',
             func.jsonb_set(Run.progress_steps, array(['email_otp', 'detail']), literal(message, type_=JSONB))),
            else_=Run.progress_steps,
        ),
    }, Run.id == run['id'])
    from core.operations.diagnostics.adapters.registration import registration_observation
    from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur

    current_run = orm.first(cur, Run, Run.id == run["id"])
    maintain_terminal_diagnostic_cur(
        cur, run=current_run, observation=registration_observation(diagnostic_summary, status="failed"),
        legacy={}, rule_id="registration_failure_corrected", reason="已核验注册原因更正后维护已保存诊断",
    )
    # 历史 Run 的诊断不能覆盖新一轮执行的当前任务错误。
    orm.change(cur, Task, {'error_category': category, 'error_code': code, 'error_message': message},
               Task.id == run['task_id'], Task.last_run_id == run['id'])


def refresh_registration_diagnostic(
    job_id: int,
    *,
    diagnostic,
    expected_revision: int = 0,
    expected_source_token: str | None = None,
    expected_registration_run: Mapping | None = None,
    conn=None,
) -> dict:
    """首写终态诊断；完整注册来源已核验时也维护实际观察的后续变更。

    默认版本 0 可在该来源锁内取得当前版本做修订 CAS；显式正版本仍须匹配。
    没有完整注册来源时继续限定首写，不覆盖已有诊断。
    """
    from core.storage.operations.diagnostics import prepare_diagnostic_cur, registration_run_source_sql

    with _common._connect() if conn is None else nullcontext(conn) as connection, connection.cursor() as cur:
        source_run = None
        if expected_registration_run is not None:
            from core.operations.diagnostics.adapters.registration import registration_diagnostic_source
            from core.storage.registration import TERMINAL_RUN_STATUSES

            # 与既有注册诊断更正保持同一加锁顺序，先 RegistrationRun 再 Job。
            source_sql = registration_run_source_sql(cur)
            cur.execute(f"""SELECT id,job_id,attempt_id,execution_id,status,result_summary,
                                   result_summary->'registration_diagnostic_source' AS source
                             FROM ({source_sql}) AS registered WHERE job_id=%s FOR SHARE""", (int(job_id),))
            source_run = cur.fetchone()
            marker = source_run.get("source") if source_run else None
            if (not source_run or source_run["id"] is None or not source_run["execution_id"]
                    or source_run["status"] not in TERMINAL_RUN_STATUSES
                    or any(source_run[key] != expected_registration_run.get(key) for key in source_run)
                    or not isinstance(marker, dict)
                    or marker != registration_diagnostic_source(diagnostic, marker.get("driver"))):
                return {'updated': False, 'reason': 'source_changed'}
        _mapped_result = _mapped.registration(
            cur,
            _mapped.select(
                _mapped.Job.id, _mapped.Job.attempt_id, _mapped.Job.job_uuid, _mapped.Job.execution_id
            )
            .where(_mapped.Job.id == int(job_id))
            .with_for_update(read=True),
        )
        job = _mapped_result.fetchone()
        if job is None:
            return {'updated': False, 'reason': 'source_missing'}
        if source_run is not None and (job["attempt_id"] != source_run["attempt_id"]
                or job["execution_id"] not in (None, source_run["execution_id"])):
            return {'updated': False, 'reason': 'source_changed'}
        cur.execute(f"SELECT r.*, {_common._compatibility_run_projection_sql(run_alias='r', fields=('effective_status',))} "
                    f"FROM {_common._table('operation_runs')} r {_common._compatibility_run_joins_sql(run_alias='r')} "
                    "WHERE r.source_system='registration_jobs' AND r.source_id=%s FOR UPDATE OF r", (str(job_id),))
        run = cur.fetchone()
        if not run:
            return {'updated': False, 'reason': 'run_missing'}
        if ((run['diagnostic_revision'] != expected_revision
                and not (expected_revision == 0 and source_run is not None))
                or run['status'] != run['effective_status']):
            return {'updated': False, 'reason': 'source_changed'}
        if source_run is not None and (run["execution_id"] != job["job_uuid"] or run["status"] != source_run["status"]):
            return {'updated': False, 'reason': 'source_changed'}
        registration_terminal = _common._TERMINAL_STATUSES | {"request_unknown", "manual_reconcile"}
        if diagnostic is None or run['effective_status'] not in registration_terminal:
            return {'updated': False, 'reason': 'no_terminal_observation'}
        if run['diagnostic_revision'] or run['diagnostic'] is not None:
            if source_run is None:
                return {'updated': False, 'reason': 'revision_exists', 'diagnostic_revision': run['diagnostic_revision']}
            from core.storage.operations.diagnostics import maintain_terminal_diagnostic_cur

            value = prepare_diagnostic_cur(cur, run=run, observation=diagnostic, legacy=run)
            declared_scope = diagnostic.get('scope') if isinstance(diagnostic, dict) else None
            if isinstance(declared_scope, dict) and any(str(v) != str(value['scope'].get(k))
                    for k, v in declared_scope.items() if v is not None):
                return {'updated': False, 'reason': 'scope_changed'}
            if expected_source_token is not None and expected_source_token != value['basis']['source_token']:
                return {'updated': False, 'reason': 'source_changed'}
            # 同一轮 sync 可先按已存摘要维护结果，再由真实观察补齐摘要无法保留的细节。
            # 仅替换该自动修订；已生效的人工更正仍由来源变化保护。
            prior_revision = orm.first(cur, DiagnosticRevision, DiagnosticRevision.run_id == run['id'],
                                       DiagnosticRevision.to_revision == run['diagnostic_revision'], fields=[DiagnosticRevision.rule_id])
            automatic_projection = bool(prior_revision and prior_revision['rule_id'] == 'registration_result_sync')
            refreshed = maintain_terminal_diagnostic_cur(
                cur, run=run, observation=diagnostic, legacy=run, only_if_source_changed=not automatic_projection,
                rule_id="registration_observation_changed", reason="已核验注册来源的实际观察发生变化",
            )
            updated = refreshed['diagnostic_revision'] != run['diagnostic_revision']
            return {'updated': updated, 'reason': 'updated' if updated else 'revision_exists',
                    'diagnostic_revision': refreshed['diagnostic_revision']}
        value = prepare_diagnostic_cur(cur, run=run, observation=diagnostic, legacy=run)
        declared_scope = diagnostic.get('scope') if isinstance(diagnostic, dict) else None
        if isinstance(declared_scope, dict) and any(str(v) != str(value['scope'].get(k))
                for k, v in declared_scope.items() if v is not None):
            return {'updated': False, 'reason': 'scope_changed'}
        if expected_source_token is not None and expected_source_token != value['basis']['source_token']:
            return {'updated': False, 'reason': 'source_changed'}
        changed = orm.change(cur, Run, {'diagnostic': value, 'diagnostic_revision': 1, 'diagnostic_updated_at': func.now()},
                             Run.id == run['id'], Run.diagnostic.is_(None), Run.diagnostic_revision == 0)
        if changed != 1:
            return {'updated': False, 'reason': 'source_changed'}
        return {'updated': True, 'diagnostic_revision': 1}
