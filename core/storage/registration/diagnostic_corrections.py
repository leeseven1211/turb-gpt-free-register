"""注册 Run 的历史失败诊断修订。"""

from __future__ import annotations

from core.storage import registration
from core.storage.orm.registration_entities import RegistrationFact as Attempt, RegistrationRun as Run
from core.storage.orm.record_entities import MODELS
from core.storage.registration import orm_facts as orm
from sqlalchemy import func, cast, literal, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import JSONB


def correct_run_failure_diagnostics(
    run_id: int, *, registration_diagnostics: dict, evidence: dict,
) -> dict:
    """凭已核验的超时证据更正历史主原因，不改执行、恢复或邮箱状态。"""
    from core.operations.errors import registration_diagnostic_cause_code, safe_registration_diagnostics

    if (not isinstance(evidence, dict)
            or set(evidence) != {"source", "event_type", "wait_seconds"}
            or evidence.get("source") != "verified_task_log"
            or evidence.get("event_type") != "mailbox_timeout"
            or type(evidence.get("wait_seconds")) is not int
            or not 1 <= evidence["wait_seconds"] <= 86400):
        raise ValueError("历史诊断更正需要已核验任务日志中的明确收码超时证据")
    diagnostics = safe_registration_diagnostics(registration_diagnostics)
    if (diagnostics.get("operation") != "mailbox_wait"
            or diagnostics.get("failure_kind") != "no_mail"
            or diagnostics.get("failure_stage") != "email_otp"
            or diagnostics.get("otp_received") is not False
            or diagnostics.get("profile_confirmed") is not False
            or diagnostics.get("last_confirmed_stage") in {"email_otp", "profile", "token"}
            or diagnostics.get("http_status") is not None
            or diagnostics.get("auth_error")
            or registration_diagnostic_cause_code(diagnostics) != "email_otp_no_mail"):
        raise ValueError("只能用明确的未收码诊断更正历史原因，不能从未知错误推断")
    generic_causes = {"", "registration_failed", "user_register_result_unknown", "protocol_failure_evidence_missing"}
    job_id = None
    registration.init()
    with registration._connect() as conn, conn.cursor() as cur:
        run = orm.first(cur, Run, Run.id == int(run_id), lock=True)
        if run is None:
            raise LookupError(f"RegistrationRun 不存在: {run_id}")
        if run["status"] not in {"failed", "request_unknown", "manual_reconcile"}:
            raise ValueError("只能更正终态失败或结果待确认 Run 的诊断")
        summary = registration._decode(run.get("result_summary")) or {}
        if not isinstance(summary, dict) or str(summary.get("cause_code") or "") not in generic_causes:
            raise ValueError("已有明确主原因，不能用历史更正覆盖")
        previous = safe_registration_diagnostics(summary.get("registration_diagnostics"))
        if (previous.get("otp_received") is True or previous.get("profile_confirmed") is True
                or previous.get("failure_stage") not in {None, "email_otp"}
                or previous.get("operation") not in {None, "other", "mailbox_wait"}
                or previous.get("failure_kind") not in {None, "unknown", "no_mail"}
                or previous.get("last_confirmed_stage") in {"email_otp", "profile", "token"}
                or previous.get("http_status") is not None or previous.get("auth_error")):
            raise ValueError("原 Run 已有与未收码矛盾的诊断证据")
        message = "email_otp_no_mail: 等待窗口内未收到验证码邮件"
        if str(run.get("error_message") or "").lstrip().startswith("request_unknown:"):
            message = "request_unknown: " + message
        job_id = run.get("job_id")
        if job_id is not None:
            Job = MODELS["registration_jobs"]
            job = orm.first(cur, Job, Job.id == int(job_id), lock=True)
            data = registration._decode(job.get("data")) if job else None
            data = data if isinstance(data, dict) else {}
            steps = data.get("progress_steps")
            step = steps.get("email_otp") if isinstance(steps, dict) else None
            if (not job or job.get("status") not in {"failed", "request_unknown", "manual_reconcile"}
                    or job.get("attempt_id") != run["attempt_id"]
                    or data.get("progress_stage") not in {"email_otp", "complete"}
                    or not isinstance(step, dict) or step.get("state") != "failed"):
                raise ValueError("关联任务必须仍是同一 Attempt 的邮箱验证终态失败")
            # 只替换当前步骤文案；transitions、原日志和其他 JSON 字段全部保留。
            orm.change(cur, Job, {
                'data': func.jsonb_set(
                    Job.data.op('||')(cast({'error_message': message}, JSONB)),
                    cast(['progress_steps', 'email_otp', 'detail'], ARRAY(Text)),
                    cast(message, JSONB),
                ),
            }, Job.id == int(job_id))
        patch = {"cause_code": "email_otp_no_mail", "registration_diagnostics": diagnostics}
        # 新字段已逐项清洗；JSONB 合并不重新清洗、截断原 Run 的恢复事实。
        updated = registration._row(orm.change(cur, Run, {
            'error_message': message,
            'result_summary': func.coalesce(Run.result_summary, cast(literal('{}'), JSONB)).op('||')(cast(patch, JSONB)),
        }, Run.id == int(run_id), returning=True)) or {}
        attempt = orm.first(cur, Attempt, Attempt.id == run['attempt_id'], fields=[Attempt.checkpoint])
        registration._insert_event(
            cur, attempt_id=run["attempt_id"], run_id=run["id"], job_id=job_id,
            checkpoint=attempt["checkpoint"], event_type="diagnostic.corrected", level="INFO",
            message="已核验原任务收码超时，仅更正失败原因",
            detail={"previous_cause_code": str(summary.get("cause_code") or ""),
                    "cause_code": "email_otp_no_mail", "evidence": dict(evidence)},
            execution_id=run.get("execution_id"), event_uuid=None,
        )
        if job_id is not None:
            from core.storage.operations.store import _correct_registration_failure_projection

            _correct_registration_failure_projection(
                cur, job_id=int(job_id), error_message=message, diagnostic_summary=patch,
            )
    return updated
