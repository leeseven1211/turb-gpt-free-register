"""注册调试摘要的原子元数据写入。"""
from typing import Any


def patch_job(job_id: int, **changes: Any) -> bool:
    """只更新指定字段，避免快照覆盖其它线程正在写入的任务状态。"""
    from core.storage import records

    return bool(records.patch_row(records.JOBS, int(job_id), dict(changes)))
