"""Sub2API 远端目标的本地确认、凭证投影及修复状态更新。"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import time
from sqlalchemy import func, select, update
from core.storage.orm.domain_commands import columns, equal, execute, one
from core.storage.orm.domain_entities import Sub2apiRepair as Repair
from core.storage.orm.integration_entities import Sub2apiJob as Job


from psycopg.errors import LockNotAvailable
from psycopg.rows import dict_row

from core.storage import postgres, sub2api_associations as associations
from core.storage.sub2api_confirmation_jobs import _confirm_success_job, _prepare_unconfirmed_replacement_job
from core.storage.sub2api_job_model import _table, credential_generation
from core.storage.sub2api_repairs import _repair_lock_key, _repair_targets
from core.storage.sub2api_schema import init


def confirm_sync(
    *,
    credential_id: int,
    backend: str,
    generation: str,
    remote_account_id: int,
    replaced_job_id: int | None = None,
    replaced_run_id: int | None = None,
    fence: dict | None = None,
    count_upload: bool = False,
    credentials_confirmed: bool = True,
) -> bool:
    """在凭证身份和代际确认后记录远端状态，并可原子替代失效目标。"""
    try:
        credential_id = int(credential_id)
        remote_account_id = int(remote_account_id)
    except (TypeError, ValueError):
        return False
    if credential_id <= 0 or remote_account_id <= 0 or not str(backend).strip() or not str(generation).strip():
        return False
    if replaced_job_id is not None:
        try:
            replaced_job_id = int(replaced_job_id)
            replaced_run_id = int(replaced_run_id)
        except (TypeError, ValueError):
            return False
        if replaced_job_id <= 0 or replaced_run_id <= 0:
            return False
    if not credentials_confirmed and replaced_job_id is None:
        return False
    if fence is not None and replaced_run_id is None:
        return False

    init()
    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            return _confirm_sync(
                conn, cur, credential_id=credential_id, backend=backend, generation=generation,
                remote_account_id=remote_account_id, replaced_job_id=replaced_job_id,
                replaced_run_id=replaced_run_id, fence=fence, count_upload=count_upload,
                credentials_confirmed=credentials_confirmed,
            )
    except LockNotAvailable:
        # 补传生产者先锁目标再创建账号任务；对账不反向等待它，回滚后沿原入口重试。
        return False


def _confirm_sync(
    conn, cur, *, credential_id, backend, generation, remote_account_id,
    replaced_job_id, replaced_run_id, fence, count_upload,
    credentials_confirmed,
):
    from core.storage import records
    from core.storage.operations import store as operation

    snapshot = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn)
    if not snapshot or not isinstance(snapshot.get("content"), dict):
        return False
    email = str(snapshot["content"].get("email") or "").strip()
    account = records.get_row_by(records.ACCOUNTS, "email", email, lower=True, conn=conn)
    if account:
        # 与巡检整轮决策使用相同锁键，锁内再读取身份，避免旧扫描覆盖替代结果。
        cur.execute(
            "SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))",
            (_repair_lock_key(backend, account["id"]),),
        )
        if not cur.fetchone()["pg_try_advisory_xact_lock"]:
            return False
    if replaced_job_id is not None:
        if not account:
            return False
        # Run → 账号 → 凭证 → 目标，与执行 fence 的顺序一致；取消事实必须在事务内再核对。
        from core.storage.orm.operation_entities import OperationRun as Run
        run = one(conn, select(Run.account_id, Run.cancel_requested_at, Run.status).where(equal(Run.id, replaced_run_id))
            .with_for_update(), schema=operation._schema_name())
        if (
            not run or run["account_id"] != account["id"] or run.get("cancel_requested_at")
            or run["status"] in {"cancelled", "cancelling", "stopping", "stopped", "terminated"}
        ):
            return False
        if fence is not None:
            try:
                operation.fence_execution(
                    cur, replaced_run_id, execution_id=str(fence["execution_id"]),
                    lease_token=str(fence["lease_token"]),
                )
            except (KeyError, PermissionError):
                return False
    if account:
        account = records.get_row(records.ACCOUNTS, account["id"], conn=conn, for_update=True)
        if not account or str(account.get("email") or "").strip().casefold() != email.casefold():
            return False
    credential = records.get_row(records.CODEX_CREDENTIALS, credential_id, conn=conn, for_update=True)
    if not credential or credential.get("archived") or not isinstance(credential.get("content"), dict):
        return False
    content = credential["content"]
    if (
        not email or str(content.get("email") or "").strip().casefold() != email.casefold()
        or credential_generation(content) != generation
    ):
        return False
    cur.execute(
        "SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))",
        (_table() + str(credential_id) + backend,),
    )
    if not cur.fetchone()["pg_try_advisory_xact_lock"]:
        return False
    if not associations.automatic_confirmation_allowed(
        cur, credential_id, backend, remote_account_id, replacement=replaced_job_id is not None,
    ):
        return False

    old_job = repair = None
    repair_data = {}
    if replaced_job_id is not None:
        provider_account_id = str(content.get("account_id") or content.get("chatgpt_account_id") or "").strip()
        if not provider_account_id:
            return False
        old_job = one(conn, select(*columns(Job)).where(equal(Job.id, replaced_job_id)).with_for_update(nowait=True))
        if (
            not old_job or old_job["credential_id"] != credential_id or old_job["backend"] != backend
            or old_job["generation"] != generation or old_job["run_id"] != replaced_run_id
            or old_job["status"] in {"cancelled", "superseded", "disconnected"}
            or old_job["remote_account_id"] in (None, remote_account_id)
            or associations.job_is_deleted(old_job, associations.deleted_targets(cur, credential_id, backend))
        ):
            return False
        repair = one(conn, select(*columns(Repair)).where(equal(Repair.backend, backend),
            Repair.account_id == int(account["id"])).with_for_update(nowait=True))
        if repair:
            repair_data = dict(repair.get("data") or {})
            if str(repair_data.get("last_code") or "") in {"sub2api_sync_cancelled", "repair_cancelled"}:
                return False
            targets, _ = _repair_targets(repair_data)
            if int(old_job["remote_account_id"]) not in targets:
                return False

    if credentials_confirmed:
        confirmed, count_now = _confirm_success_job(
            cur, credential=credential, account=account, backend=backend, generation=generation,
            remote_account_id=remote_account_id, count_upload=count_upload,
        )
    else:
        confirmed = _prepare_unconfirmed_replacement_job(
            cur, credential=credential, account=account, backend=backend, generation=generation,
            remote_account_id=remote_account_id,
        )
        count_now = False
    if confirmed is None:
        return False
    changes = {
        "sub2api_account_id": remote_account_id,
        "sub2api_backend_identity": backend,
    }
    if count_now:
        changes.update(
            {
                "sub2_uploaded_count": int(credential.get("sub2_uploaded_count") or 0) + 1,
                "sub2_uploaded_at": datetime.now(timezone.utc).isoformat(), "sub2_sync_error": None,
            }
        )
    if confirmed["status"] == "success":
        records.patch_row(records.CODEX_CREDENTIALS, credential_id, changes, conn=conn)

    if old_job is None:
        return True
    execute(conn, update(Job).where(equal(Job.id, replaced_job_id)).values(
        status="superseded", stage="superseded", dispatch_requested=False, updated_at=func.now()))
    if not repair:
        if (
            (credentials_confirmed or confirmed["status"] == "success")
            and str(credential.get("sub2_sync_error") or "").startswith("sub2api_account_missing:")
        ):
            pending = one(conn, select(Job.id).where(equal(Job.credential_id, credential_id), equal(Job.generation, generation),
                Job.status.not_in(("success", "superseded", "disconnected"))).limit(1))
            if not pending:
                records.patch_row(records.CODEX_CREDENTIALS, credential_id, {"sub2_sync_error": None}, conn=conn)
        return True
    targets, mapping = _repair_targets(repair_data)
    targets = list(dict.fromkeys(
        remote_account_id if target == old_job["remote_account_id"] else target for target in targets
    ))
    mapping[str(int(old_job["remote_account_id"]))] = remote_account_id
    remaining = []
    for target in targets:
        complete_job = one(conn, select(Job.id).where(equal(Job.credential_id, credential_id), equal(Job.backend, backend),
            equal(Job.generation, generation), Job.remote_account_id == int(target), Job.status == "success").limit(1))
        if complete_job:
            remaining.append(target)
    complete = len(remaining) == len(targets)
    repair_data.update(
        remote_account_ids=targets, superseded_targets=mapping, source_generation=generation,
        stage="idle" if complete else "sync_wait",
    )
    if complete:
        repair_data.update(
            last_sync_generation=generation, last_sync_at=time.time(),
            last_code="sync_complete", manual_requested=False,
        )
    else:
        repair_data.update(last_code="sync_pending")
    execute(conn, update(Repair).where(equal(Repair.backend, backend), Repair.account_id == int(account["id"])).values(
        data=json.loads(json.dumps(repair_data, ensure_ascii=False)), updated_at=func.now()))
    if (
        complete
        and (credentials_confirmed or confirmed["status"] == "success")
        and str(credential.get("sub2_sync_error") or "").startswith("sub2api_account_missing:")
    ):
        pending = one(conn, select(Job.id).where(equal(Job.credential_id, credential_id), equal(Job.generation, generation),
            Job.status.not_in(("success", "superseded", "disconnected"))).limit(1))
        if not pending:
            records.patch_row(records.CODEX_CREDENTIALS, credential_id, {"sub2_sync_error": None}, conn=conn)
    return True
