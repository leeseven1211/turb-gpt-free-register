"""重试受理的单实体历史集合读取，不改变锁序和查询次数。"""

from sqlalchemy import Integer, cast, func

from core.storage import records
from core.storage.orm import closing_job_access as mapped


def active_children(cur, roots: list[int], statuses) -> dict[int, dict]:
    job = mapped.Job
    rows = mapped.registration(cur, mapped.select(*mapped.columns(job)).where(
        mapped.any_values(job.root_job_id, roots), mapped.any_values(job.status, list(statuses)),
    ).distinct(job.root_job_id).order_by(job.root_job_id, job.id)).fetchall()
    return {row['root_job_id']: records.merge_row(records.JOBS, row) for row in rows}


def history(cur, roots: list[int]) -> dict[int, dict]:
    job = mapped.Job
    root = func.coalesce(job.root_job_id, job.id)
    number = job.data['retry_attempt'].astext
    statement = mapped.select(
        root.label('root'),
        func.max(mapped.case((number.bool_op('~')('^[0-9]{1,9}$'), cast(number, Integer)), else_=0)).label('retry_no'),
        func.array_agg(job.id).filter(job.status == 'success', job.root_job_id.is_not(None)).label('succeeded'),
    ).where(mapped.or_(mapped.any_values(job.id, roots), mapped.any_values(job.root_job_id, roots))).group_by(root)
    return {row['root']: row for row in mapped.registration(cur, statement).fetchall()}
