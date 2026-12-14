"""注册作业账号配置子任务对账的候选读取和单项提交。"""
from __future__ import annotations

from contextlib import contextmanager

from psycopg.rows import dict_row

from core.storage import postgres
from core.storage.operations import registration_completion


def read_candidates(cur, *, after: tuple[int, int], limit: int) -> list[tuple[int, int, int]]:
    jobs_table = postgres.qualified("registration_jobs")
    tasks_table = postgres.qualified("operation_tasks")
    runs_table = postgres.qualified("operation_runs")
    registration_runs_table = postgres.qualified("registration_runs")
    candidate_sql = f"""
        SELECT DISTINCT j.id AS job_id,
                        child_task.id AS child_task_id,
                        child_run.id AS child_run_id
        FROM {jobs_table} j
        JOIN {tasks_table} child_task
          ON child_task.account_id = j.account_id
        JOIN {runs_table} child_run
          ON child_run.id = child_task.last_run_id
         AND child_run.status = 'success'
        WHERE j.status IN ('partial_success', 'failed')
          AND (j.id, child_task.id) > (%s, %s)
          AND (
            child_task.data->>'source_job_id' = j.id::text
            OR EXISTS (
                SELECT 1
                FROM {registration_runs_table} registration_run
                WHERE registration_run.id = CASE
                    WHEN child_task.data->>'registration_run_id' ~ '^[0-9]+$'
                    THEN (child_task.data->>'registration_run_id')::bigint
                    ELSE NULL
                END
                  AND registration_run.job_id = j.id
            )
          )
        ORDER BY j.id, child_task.id
        LIMIT %s
        """
    cur.execute(candidate_sql, (*after, limit))
    return [
        (int(row["job_id"]), int(row["child_task_id"]), int(row["child_run_id"]))
        for row in cur.fetchall()
    ]


def reconcile_candidate(child_task_id: int, *, child_run_id: int) -> bool:
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        return registration_completion.reconcile_parent_registration_job_for_child(
            cur, child_task_id, child_run_id=child_run_id,
        )


class CompletedTaskCandidates:
    """在同一只读事务中提供分页查询，保留服务层轮转游标语义。"""

    __slots__ = ("__cursor",)

    def __init__(self, cursor):
        self.__cursor = cursor

    def read_after(self, after, *, limit):
        if self.__cursor is None:
            raise RuntimeError("账号配置候选读取已结束")
        return read_candidates(self.__cursor, after=after, limit=limit)

    def _close(self):
        self.__cursor = None


@contextmanager
def candidate_read_scope():
    if not postgres.enabled():
        yield None
        return
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        candidates = CompletedTaskCandidates(cur)
        try:
            yield candidates
        finally:
            candidates._close()
