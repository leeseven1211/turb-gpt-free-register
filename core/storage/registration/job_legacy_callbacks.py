"""从注册任务仓储保留旧入口的动态回调。"""
from __future__ import annotations


def _registration_now() -> str:
    """延迟委托 ``db_legacy._registration_now``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    return db_legacy._registration_now()


def _sync_operation_job(job_id: int) -> None:
    """延迟委托 ``db_legacy._sync_operation_job``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    db_legacy._sync_operation_job(job_id)


def _ensure_registration_attempt_job(row: dict, *, conn=None) -> None:
    """延迟委托 ``db_legacy._ensure_registration_attempt_job``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    db_legacy._ensure_registration_attempt_job(row, conn=conn)


def _patch_job(job_id: int, changes: dict) -> bool:
    """延迟委托 ``db_legacy._patch_job``，保持测试 monkeypatch 兼容。"""
    from core.storage import db_legacy

    return db_legacy._patch_job(job_id, changes)
