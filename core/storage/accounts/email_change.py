"""账号邮箱换绑占用、状态和结果写回。"""
from __future__ import annotations

from typing import Any
from psycopg.errors import UndefinedTable
from sqlalchemy import func, select
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session

from core.storage import postgres, records as record_store
from core.storage._common import _POOL_SOURCE_SPECS, _locked_row_by_email, _now
from core.storage.accounts.stage_claims import _claim_account_stage
from core.storage.accounts import credentials, device_profiles, protocol_sessions
from core.storage.accounts.entities import AccountPasswordRecovery


def _locked_account_by_id(conn, account_id: int) -> dict | None:
    model = record_model(record_store.ACCOUNTS)
    with orm_session(conn) as session:
        row = session.scalar(select(model).where(model.id == int(account_id)).with_for_update())
        return record_store.merge_row(record_store.ACCOUNTS, entity_row(record_store.ACCOUNTS, row)) if row is not None else None


def _unfinished_recovery(conn, account_id: int, email: str) -> bool:
    """调用方已锁账号。与恢复流程保持账号在前，检查点在后的锁序。"""
    from core.storage.accounts.password_recoveries.storage import _cipher, _credentials

    model = AccountPasswordRecovery
    statement = select(model.account_id, model.email, model.state, model.credential_ciphertext).where(
        model.account_id == account_id, func.lower(model.email) == email.strip().casefold(),
        (model.state != "confirmed") | (model.purpose == "manual"),
    ).order_by(model.id).with_for_update()
    # 此处只核对已存在的检查点。恢复库初始化还会回填其他业务投影，换绑不得触发。
    try:
        with conn.transaction(), orm_session(conn) as session:
            rows = session.execute(statement).mappings().all()
    except UndefinedTable as exc:
        # 保存点已经回滚，只对本 schema 尚未创建的恢复表按无记录处理。
        relation = f'"{postgres.schema_name()}.{model.__tablename__}"'
        if relation in (exc.diag.message_primary or ""):
            return False
        raise
    if not rows:
        return False
    if any(row["state"] != "confirmed" for row in rows):
        return True
    # 手动改密确认后仍可能在等待会话摘要核验。密钥不可用或密文损坏时阻断换绑。
    cipher, _ = _cipher()
    for row in rows:
        payload = _credentials(row, cipher)
        if payload.get("completion_pending", False) is not False:
            return True
    return False


def _set_allocation(conn, address: str, account_id: int, state: str) -> int | None:
    """仅变更无主或本账号的分配。读回不匹配时中止整笔换绑。"""
    from core.storage.email import address_allocations

    if not address:
        return None
    allocation = record_store.get_row_by(
        record_store.EMAIL_ADDRESS_ALLOCATIONS, "address_norm", address.lower(), conn=conn, for_update=True,
    )
    if allocation is None:
        return None
    if allocation.get("account_id") not in (None, account_id):
        raise ValueError("邮箱分配已绑定其它账号")
    allocation_id = int(allocation["id"])
    changed = address_allocations.mark_allocation_state(allocation_id, state, account_id=account_id, conn=conn)
    if not changed or changed.get("state") != state or changed.get("account_id") != account_id:
        raise RuntimeError("邮箱换绑分配写回失败")
    return allocation_id


def claim_account_email_change(
    acc_id: int,
    source: str,
    trigger: str = "manual",
    new_email: str | None = None,
    *,
    execution_fence: dict | None = None,
    verify_request_id: str | None = None,
) -> bool:
    """原子占用账号换绑状态，已有受控换绑或密码恢复未收尾时拒绝。"""
    now = _now()
    changes = {
        "email_change_status": "queued",
        "email_change_source": str(source or "").strip().lower(),
        "email_change_trigger": str(trigger or "manual"),
        "email_change_queued_at": now,
        "email_change_started_at": None,
        "email_change_completed_at": None,
        "email_change_error": None,
        "email_change_target": str(new_email or "").strip() or None,
        "updated_at": now,
    }
    from core.storage.accounts import email_change_guard

    with record_store.transaction() as conn:
        operation = email_change_guard.check_execution(conn, int(acc_id), execution_fence, verify_request_id)
        row = _locked_account_by_id(conn, int(acc_id))
        if row is None or email_change_guard.unresolved(row):
            return False
        if operation is None and (row.get("email_change_claim_op") or row.get("email_change_committed_op")):
            return False
        if operation is not None:
            if operation.data.get("remote_intent") or operation.data.get("remote_receipt"):
                return False
            changes["email_change_claim_op"] = operation.claim_ref(row, source)
        if _unfinished_recovery(conn, int(acc_id), str(row.get("email") or "")):
            return False
        return _claim_account_stage(acc_id, "email_change", changes, require_alive=True, conn=conn)


def mark_account_email_change_running(
    acc_id: int,
    new_email: str | None = None,
    *,
    source: str | None = None,
    execution_fence: dict | None = None,
    verify_request_id: str | None = None,
) -> bool:
    """将已占用的换绑任务标记为运行中，受控请求须先核对执行权。"""
    now = _now()
    changes = {
        "email_change_status": "running",
        "email_change_started_at": now,
        "email_change_error": None,
        "updated_at": now,
    }
    if new_email is not None:
        changes["email_change_target"] = str(new_email or "").strip() or None
    if source is not None:
        changes["email_change_source"] = str(source or "").strip().lower()
    if execution_fence is not None or verify_request_id is not None:
        from core.storage.accounts import email_change_guard

        return email_change_guard.prepare(int(acc_id), changes, execution_fence, verify_request_id)
    with record_store.transaction() as conn:
        row = _locked_account_by_id(conn, int(acc_id))
        if (row is None or row.get("email_change_claim_op") or row.get("email_change_pending_op")
                or row.get("email_change_committed_op")):
            return False
        if row.get("email_change_status") not in ("queued", "running"):
            return False
        return record_store.patch_row(record_store.ACCOUNTS, int(acc_id), changes, conn=conn)


def finish_account_email_change(
    acc_id: int,
    *,
    ok: bool,
    new_email: str | None = None,
    source: str | None = None,
    material_line: str | None = None,
    access_token: str | None = None,
    error: str | None = None,
    outcome: str | None = None,
    execution_fence: dict | None = None,
    verify_request_id: str | None = None,
) -> bool:
    """在共享锁和账号锁保护下提交换绑，保留原邮箱来源与凭据过渡校验。

    首次写入可提供本次换绑取得的凭据，省略时沿用清理行为。
    受控回执必须在一切业务写入之前判定归属和是否已提交。
    """
    target = str(new_email or "").strip()
    status = "success" if ok else str(outcome or "failed").strip().lower()
    if not ok and status not in {"failed", "attention_required", "request_unknown"}:
        status = "failed"
    now = _now()
    from core.storage.accounts import email_change_guard

    if ok:
        device_profiles.init()
        protocol_sessions.init()
    with record_store.transaction() as conn:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        operation = email_change_guard.check_execution(conn, int(acc_id), execution_fence, verify_request_id)
        row = _locked_account_by_id(conn, int(acc_id))
        if row is None:
            return False
        pending = status in {"request_unknown", "attention_required"}
        decision = email_change_guard.check_binding(
            operation, row, target=target, source=source, ok=ok, pending=pending,
        )
        if decision is not None:
            return decision
        old_email = str(row.get("email") or "").strip()
        changes: dict[str, Any] = {
            "email_change_status": status,
            "email_change_completed_at": now,
            "email_change_error": None if ok else str(error or "")[:500],
            "updated_at": now,
        }
        if source is not None:
            changes["email_change_source"] = str(source or "").strip().lower()
        if target:
            changes["email_change_target"] = target
        if not ok:
            if operation is not None:
                if pending:
                    # 领取结果未知时可能还无目标，也须拦截迟到任务及重复下单。
                    changes["email_change_pending_op"] = operation.reference
                else:
                    changes["email_change_claim_op"] = None
                    changes["email_change_pending_op"] = None
            return record_store.patch_row(record_store.ACCOUNTS, int(acc_id), changes, conn=conn)
        if not target:
            raise ValueError("邮箱换绑成功写回缺少新邮箱")
        normalized_token = str(access_token or "").strip()
        if access_token is not None and not normalized_token:
            raise ValueError("邮箱换绑成功写回缺少 access_token")
        model = record_model(record_store.ACCOUNTS)
        statement = select(model.id).where(func.lower(model.email) == func.lower(target), model.id != int(acc_id)).with_for_update()
        with orm_session(conn) as session:
            if session.scalar(statement) is not None:
                raise ValueError("新邮箱已被其它账号占用")

        if _unfinished_recovery(conn, int(acc_id), old_email):
            return False
        device_profiles.rebind_email_in_transaction(
            int(acc_id), old_email=old_email, new_email=target, conn=conn,
        )
        protocol_sessions.invalidate_for_email_change_in_transaction(int(acc_id), conn=conn)

        # 仅首次补齐历史账号的原始来源，后续换绑不可改写。
        if not str(row.get("original_email_line") or "").strip():
            changes["original_email_line"] = old_email
        changes.update({
            "email": target,
            "email_source": str(source or row.get("email_source") or "").strip().lower() or None,
            "live_check_status": None,
            "live_check_ok": False,
            "live_check_error": None,
            "live_checked_at": None,
        })
        if material_line is not None:
            changes["email_change_material_line"] = str(material_line or "")

        email_change_guard.mark_committed(conn, operation, row, changes)
        changes["email_address_id"] = _set_allocation(conn, target, int(acc_id), "used")
        changes.update(facts_for_address(target, source=str(source or ""), conn=conn))
        if not record_store.patch_row(record_store.ACCOUNTS, int(acc_id), changes, conn=conn):
            raise RuntimeError("邮箱换绑账号写回失败")
        if not credentials.save_session(
            int(acc_id), normalized_token, previous_email=old_email, conn=conn,
        ):
            raise RuntimeError("邮箱换绑凭据写回失败")
        _set_allocation(conn, old_email, int(acc_id), "replaced")
        old_source = str(row.get("email_source") or "").strip().lower()
        old_pool_spec = _POOL_SOURCE_SPECS.get(old_source)
        if old_pool_spec is not None and old_email:
            old_pool_row = _locked_row_by_email(conn, old_pool_spec, old_email)
            if old_pool_row is not None:
                if old_pool_row.get("registered_account_id") not in (None, int(acc_id)):
                    raise ValueError("原邮箱池记录已绑定其它账号")
                if not record_store.patch_row(
                    old_pool_spec,
                    int(old_pool_row["id"]),
                    {
                        "status": "replaced",
                        "used_at": old_pool_row.get("used_at") or now,
                        "registered_account_id": old_pool_row.get("registered_account_id") or int(acc_id),
                        "replaced_at": now,
                        "note": "邮箱已换绑，原邮箱不再释放为可用",
                    },
                    conn=conn,
                ):
                    raise RuntimeError("邮箱换绑旧邮箱池写回失败")
    return True
