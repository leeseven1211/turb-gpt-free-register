"""批量受理注册和后处理重跑并在提交后唤醒执行器。"""

import logging
from typing import TYPE_CHECKING

from core.operations import run_log as task_run_log
from core.registration.retry_results import _created_retry_result, _followup_retry_result, _reused_retry_result

if TYPE_CHECKING:
    from core.storage.registration.retry_followups import RetryFollowup


logger = logging.getLogger("core.registration_service")


def retry_jobs(job_ids: list[int], *, workers: int, debug_enabled: bool | None = None) -> dict[int, dict]:
    """Validate each source through the regular retry policy, then admit registration runs together."""
    from core.registration import service

    from core.storage.registration.bulk_retry import RetryAdmission, admit

    plans: list[RetryAdmission] = []
    followups: list["RetryFollowup"] = []
    results = {}
    options = {} if debug_enabled is None else {"debug_enabled": debug_enabled}
    facts = service._prefetch_retry_facts(job_ids)
    for job_id in job_ids:
        snapshot = facts[job_id]
        result = service.retry_job(
            job_id, workers=workers, _admissions=plans, _facts=snapshot, _followups=followups, **options,
        )
        if result is not None:
            results[job_id] = result
    pending = []
    for plan in plans:
        if service.is_job_worker_active(plan.source_id):
            results[plan.source_id] = {"ok": False, "error": "原任务仍在收口，暂不能重跑", "status": 409}
        else:
            pending.append(plan)
    admissions = admit(pending)
    started = []
    for plan in reversed(pending):
        outcome = admissions[plan.source_id]
        if isinstance(outcome, dict):
            results[plan.source_id] = outcome
        else:
            job, created = outcome
            if created:
                started.append(plan)
                results[plan.source_id] = _created_retry_result(plan.source_id, plan.action, job)
            else:
                results[plan.source_id] = _reused_retry_result(
                    plan.source_id, plan.action, job, debug_enabled=debug_enabled,
                )
    if started:
        # 与逐条入口一样，默认并发沿用最后一个创建成功的原批次设置。
        service.configure_submission_workers(started[0].workers)
    if started:
        service.start_dispatcher()
        service.notify_dispatch()
    if followups:
        from core.operations import task_gateway
        from core.storage.registration.retry_followups import admit as admit_followups

        try:
            outcomes = admit_followups(followups)
        except Exception:
            logger.exception("批量注册后处理入队失败")
            outcomes = {int(plan.source["id"]): {
                "accepted": False, "busy": False, "status": 503, "error": "账号补跑入队失败，请刷新后重试",
            } for plan in followups}
        for plan in followups:
            outcome = outcomes[int(plan.source["id"])]
            if plan.action == "codex" and outcome.get("accepted") and not outcome.get("reused"):
                task_run_log.append(
                    outcome.get("log_file"), level="INFO", message="Codex operation 已进入数据库队列",
                    task_id=outcome.get("task_id"), run_id=outcome.get("run_id"), stage="queued",
                    event_type="note.info",
                )
            results[int(plan.source["id"])] = _followup_retry_result(
                plan, outcome, debug_enabled=debug_enabled,
            )
        if any(result.get("accepted") and not result.get("reused") for result in outcomes.values()):
            task_gateway.notify_dispatch()
    return results
