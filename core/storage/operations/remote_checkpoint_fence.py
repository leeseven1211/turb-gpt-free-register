"""远端请求检查点的执行与租约围栏。"""

from core.operations.runtime import OperationAccountDeactivated
from core.storage import records as record_store
from core.storage.operations import common as _common
from sqlalchemy import func, select
from core.storage.orm.operation_entities import OperationRun, OperationTask
from core.storage.orm.operation_runtime_entities import AccountOperationLease
from core.storage.orm.operation_commands import by_id, first
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import row_session


def _is_accountless_manual_upload(cur, run: dict) -> bool:
    """只允许仍属于当前手动上传任务的无账号执行记录。"""
    if run["account_id"] is not None:
        return False
    return first(cur.connection, select(OperationTask.id).where(
        OperationTask.id == run["task_id"], OperationTask.last_run_id == run["id"], OperationTask.account_id.is_(None),
        OperationTask.task_type == "sub2api_manual_upload",
    )) is not None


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
    raw = by_id(cur.connection, OperationRun, int(run_id), lock=True)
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
            model = record_model(record_store.ACCOUNTS)
            with row_session(cur.connection) as session:
                entity = session.scalar(select(model).where(model.id == account_id).with_for_update(key_share=True))
                account = record_store.merge_row(record_store.ACCOUNTS, entity_row(record_store.ACCOUNTS, entity)) if entity else None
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
        lease = first(cur.connection, select(AccountOperationLease.run_id).where(
            AccountOperationLease.run_id == int(run_id), AccountOperationLease.lease_token == token,
            AccountOperationLease.expires_at > func.now(),
        ))
        if lease is None:
            raise PermissionError("remote checkpoint lease owner 不匹配或已过期")
    return run


def fence_execution(cur, run_id: int, *, execution_id: str, lease_token: str) -> dict:
    """在调用方事务中按 Run → 账号顺序锁定并校验结果写入所有权。"""
    return _remote_checkpoint_fence(cur, run_id, execution_id=execution_id, lease_token=lease_token, require_lease=True)
