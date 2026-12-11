"""远端请求检查点的执行与租约围栏。"""

from core.operations.runtime import OperationAccountDeactivated
from core.storage import records as record_store
from core.storage.operations import common as _common


def _is_accountless_manual_upload(cur, run: dict) -> bool:
    """只允许仍属于当前手动上传任务的无账号执行记录。"""
    if run["account_id"] is not None:
        return False
    cur.execute(
        f"""SELECT 1 FROM {_common._table('operation_tasks')}
        WHERE id=%s AND last_run_id=%s AND account_id IS NULL
          AND task_type='sub2api_manual_upload'""",
        (run["task_id"], run["id"]),
    )
    return cur.fetchone() is not None


def _remote_checkpoint_fence(
    cur,
    run_id: int,
    *,
    execution_id: str,
    lease_token: str | None,
    require_lease: bool,
    allow_accountless_upload: bool = False,
) -> dict:
    """锁住活动 Run 并校验当前 execution 与所需的账号租约。"""
    execution_value = str(execution_id or "").strip()
    if not execution_value:
        raise ValueError("remote checkpoint 必须携带 execution_id")
    cur.execute(
        f"SELECT * FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
        (int(run_id),),
    )
    raw = cur.fetchone()
    if not raw:
        raise LookupError("执行实例不存在")
    run = dict(raw)
    if str(run.get("status") or "") not in {"running", "cancelling", "settling"}:
        raise PermissionError("非活动执行实例不能写入 remote checkpoint")
    if str(run.get("execution_id") or "") != execution_value:
        raise PermissionError("remote checkpoint execution fence 不匹配")
    account_id = int(run.get("account_id") or 0)
    if account_id:
        if run.get("source_system") == "team_management":
            # Team 同步持工作区锁时会重新核验邀请外键。保留账号更新和删除互斥，
            # 同时允许其 KEY SHARE，避免 Team→账号与账号→Team 构成等待环。
            cur.execute(
                f"SELECT * FROM {record_store._qualified(record_store.ACCOUNTS)} "
                "WHERE id=%s FOR NO KEY UPDATE",
                (account_id,),
            )
            account = record_store.merge_row(record_store.ACCOUNTS, cur.fetchone())
        elif _common.current_settlement_domain() is not None:
            account = _common._settlement_account(cur, account_id, for_update=True)
        else:
            account = record_store.get_row(
                record_store.ACCOUNTS, account_id, conn=cur.connection, for_update=True,
            )
        if _common._account_is_deactivated(account):
            raise OperationAccountDeactivated("账号已确认停用，禁止继续远端请求")
    token = str(lease_token or "").strip()
    if require_lease and not token and not (
        allow_accountless_upload and _is_accountless_manual_upload(cur, run)
    ):
        raise PermissionError("remote write 必须持有账号 lease")
    if token:
        cur.execute(
            f"""
            SELECT 1 FROM {_common._table('account_operation_leases')}
            WHERE run_id=%s AND lease_token=%s AND expires_at > now()
            """,
            (int(run_id), token),
        )
        if not cur.fetchone():
            raise PermissionError("remote checkpoint lease owner 不匹配或已过期")
    return run


def fence_execution(cur, run_id: int, *, execution_id: str, lease_token: str) -> dict:
    """在调用方事务中按 Run → 账号顺序锁定并校验结果写入所有权。"""
    return _remote_checkpoint_fence(cur, run_id, execution_id=execution_id, lease_token=lease_token, require_lease=True)
