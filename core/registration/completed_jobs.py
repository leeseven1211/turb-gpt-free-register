"""通过已成功的账号配置子任务收口历史注册作业。"""

import logging


logger = logging.getLogger("core.registration_service")

# 周期收口轮转历史候选，避免长期缺项或旧代次占住每轮前几条。
_COMPLETED_ACCOUNT_TASKS_CURSOR: tuple[int, int] = (0, 0)


def close_jobs_for_completed_account_tasks(*, limit: int = 50) -> int:
    """账号配置子任务已成功、但注册任务仍停在 partial/failed 时收口。

    2FA/套餐重跑是入队式执行：事务内即时收口，同时由定期对账修复历史
    成功但未触发回调的子任务。
    """
    from core.storage import postgres
    from psycopg.rows import dict_row

    global _COMPLETED_ACCOUNT_TASKS_CURSOR
    if not postgres.enabled():
        return 0
    from core.storage.registration.completed_account_tasks import read_candidates, reconcile_candidate

    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            candidate_limit = max(1, int(limit))
            cursor = _COMPLETED_ACCOUNT_TASKS_CURSOR
            candidates = read_candidates(cur, after=cursor, limit=candidate_limit)
            if not candidates and cursor != (0, 0):
                # 到尾部后只回绕一次，每轮仍最多处理 limit 个候选。
                _COMPLETED_ACCOUNT_TASKS_CURSOR = (0, 0)
                candidates = read_candidates(cur, after=(0, 0), limit=candidate_limit)
            _COMPLETED_ACCOUNT_TASKS_CURSOR = candidates[-1][:2] if candidates else (0, 0)
    except Exception:
        logger.exception("[Service] 读取账号配置对账候选失败")
        return 0
    closed = 0
    for job_id, child_task_id, child_run_id in candidates:
        try:
            changed = reconcile_candidate(child_task_id, child_run_id=child_run_id)
            if changed:
                from core.registration.service import _finish_registration_run

                _finish_registration_run(
                    "success", result_summary={"job_id": job_id, "status": "success",
                                               "manual_reconcile": "account_setup_completed"},
                )
                try:
                    from core import operation_task_store

                    operation_task_store.sync_registration_job(job_id)
                except Exception:
                    logger.exception("[Job %s] 同步账号配置收口投影失败", job_id)
                closed += 1
        except Exception:
            logger.exception("[Job %s] 账号配置收口失败", job_id)
    return closed
