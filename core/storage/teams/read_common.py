"""Team 读仓储共享的字段、SQL 表达式和连接约定。"""
from __future__ import annotations

from contextlib import contextmanager

from psycopg import Error as PostgresError
from psycopg.rows import dict_row

from core.storage import postgres
from core.teams.errors import TeamError

_ACTIVE_SQL = "'queued','running','waiting','cancelling','settling','stopping'"
_INVITATION_COLUMNS = (
    "id", "team_id", "target_key", "account_id", "invite_only", "email_snapshot",
    "remote_invitation_id", "invitation_state", "membership_state",
    "execution_status", "stage", "waiting_reason_code", "reason_code",
    "error_message", "last_task_id", "last_run_id", "active", "seat_reserved",
    "execution_fence", "manager_revision", "local_saved", "last_verified_at",
    "created_at", "updated_at",
)


def _table(name):
    return postgres.qualified(name)


@contextmanager
def _connection(conn=None):
    try:
        if conn is not None:
            yield conn
        else:
            with postgres.connect(row_factory=dict_row) as opened:
                yield opened
    except PostgresError:
        raise TeamError(
            "team_store_unavailable", "Team 存储暂不可用",
            status=503, retryable=True,
        ) from None


def _rows(conn, statement, values=()):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(statement, values)
        return [dict(row) for row in cur.fetchall()]


def _normalized_email(expression):
    """与账号现有表达式索引完全一致，避免每个目标扫描全账号表。"""
    return f"lower(btrim(COALESCE({expression},'')))"
