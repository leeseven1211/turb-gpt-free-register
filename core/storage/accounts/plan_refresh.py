"""独立套餐任务的单次 AT 恢复记录与受围栏保护的账号写回。"""
from __future__ import annotations

from datetime import datetime, timedelta
from sqlalchemy import bindparam, select, update
from sqlalchemy.dialects.postgresql import JSONB

from core.storage.accounts.plan_countries import _transaction
from core.storage import records
from core.storage.orm.operation_entities import OperationRun
from core.storage.orm.operation_commands import operation_session


def _read(conn, fence):
    with operation_session(conn) as session:
        state = session.scalar(select(OperationRun.data['plan_auto_refresh_at']).where(OperationRun.id == fence['run_id']))
    return dict(state) if isinstance(state, dict) and state.get("run_id") == fence["run_id"] else {}


def _write(conn, fence, state):
    statement = update(OperationRun).where(OperationRun.id == fence['run_id']).values(
        data=OperationRun.data.op('||')(bindparam('refresh_state', {'plan_auto_refresh_at': state}, type_=JSONB)),
    ).execution_options(synchronize_session=False)
    with operation_session(conn) as session:
        session.execute(statement)


def begin(account_id, *, fence, reason, budget_seconds):
    """远端认证前记录一次额度；同 Run 恢复不会再次提交认证。"""
    with _transaction(account_id, fence) as (conn, account):
        state = _read(conn, fence)
        if state.get("attempted"):
            return state, False
        state = {"run_id": fence["run_id"], "attempted": True, "ok": False,
                 "status": "running", "reason": reason, "started_at": datetime.now().isoformat(timespec="seconds")}
        _write(conn, fence, state)
        # 单国没有逐国检查点，也需要防止长认证被旧的 120 秒阈值误判失联。
        if not account.get("plan_check_deadline_at"):
            records.patch_row(records.ACCOUNTS, account_id, {
                "plan_check_deadline_at": (datetime.now() + timedelta(seconds=budget_seconds)).isoformat(timespec="seconds")}, conn=conn)
    return state, True


def finish(account_id, *, fence, summary):
    with _transaction(account_id, fence) as (conn, _account):
        state = _read(conn, fence)
        state.update(summary, completed_at=datetime.now().isoformat(timespec="seconds"))
        _write(conn, fence, state)
    return state


def save_liveness(account_id, result, *, fence, expected_email, expected_token):
    """AT 与会话在同事务内保存，旧 worker 或换绑前的响应不能覆盖新账号状态。"""
    from core.storage import accounts
    from core.operations.task_gateway import OperationLeaseLost
    with _transaction(account_id, fence) as (conn, account):
        if account.get("email") != expected_email or str(account.get("access_token") or "") != expected_token:
            raise OperationLeaseLost("套餐刷新 AT 时账号邮箱或 Token 已改变，拒绝旧结果")
        return accounts.update_account_liveness(account_id, result, conn=conn)
