"""换绑操作的所有权与提交记录。只在本地事务中核验，不触发远端操作。"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json

from sqlalchemy import select, update

from core.storage import records
from core.storage.orm.operation_commands import operation_session
from core.storage.orm.operation_entities import OperationRun, OperationTask

_ACTION = "change_email.verify"
_EVIDENCE = "email_change_binding"


def _norm(value):
    return str(value or "").strip().lower()


def _digest(*parts):
    return sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()


def unresolved(row):
    # 上线前的待核验记录可能没有操作摘要，同样不可被重新领取。
    return bool(row.get("email_change_pending_op") or _norm(row.get("email_change_status")) in (
        "attention_required", "request_unknown",
    ))


def _version(row):
    value = row.get("email_binding_version", 0)
    if type(value) is not int or value < 0:
        raise ValueError("email_change_version_invalid")
    return value


@dataclass(frozen=True)
class _Operation:
    run_id: int
    account_id: int
    execution_id: str
    request_id: str
    data: dict

    @property
    def reference(self):
        return _digest(self.run_id, self.account_id, self.execution_id, self.request_id)

    def claim_ref(self, row, source):
        return _digest(self.reference, _norm(row.get("email")), _norm(source), _version(row))

    def evidence(self, original, target, source, version):
        return {
            "run_id": self.run_id, "account_id": self.account_id,
            "operation": self.reference, "version": version,
            "before": _digest(self.reference, original),
            "after": _digest(self.reference, target, source),
        }


def check_execution(conn, account_id, fence, request_id):
    if fence is None and request_id is None:
        return None
    if (not isinstance(fence, dict) or type(fence.get("run_id")) is not int
            or not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 240):
        raise PermissionError("email_change_operation_missing")
    from core.storage.operations import store

    with conn.cursor() as cur:
        run = store.fence_execution(
            cur, fence["run_id"], execution_id=fence.get("execution_id"), lease_token=fence.get("lease_token"),
        )
    if not account_id or run.get("account_id") != account_id:
        raise PermissionError("email_change_owner_mismatch")
    with operation_session(conn) as session:
        task = session.scalar(select(OperationTask.id).where(
            OperationTask.id == run["task_id"], OperationTask.task_type == "email_change",
            OperationTask.account_id == account_id, OperationTask.last_run_id == run["id"],
        ))
    if task is None:
        raise PermissionError("email_change_task_mismatch")
    return _Operation(run["id"], account_id, run["execution_id"], request_id, run.get("data") or {})


def _write_evidence(conn, op, evidence):
    with operation_session(conn) as session:
        saved = session.execute(update(OperationRun).where(
            OperationRun.id == op.run_id, OperationRun.execution_id == op.execution_id,
        ).values(data=OperationRun.data.op("||")({_EVIDENCE: evidence})).execution_options(
            synchronize_session=False,
        ))
        if saved.rowcount != 1:
            raise PermissionError("email_change_owner_mismatch")


def prepare(account_id, changes, fence, request_id):
    """在远端变更前固定当前绑定和目标。严禁事后从回执反推原绑定。"""
    from core.storage.accounts.email_change import _unfinished_recovery
    from core.storage.email.validity import lock_email_validity

    with records.transaction() as conn:
        lock_email_validity(conn, shared=True)
        op = check_execution(conn, account_id, fence, request_id)
        row = records.get_row(records.ACCOUNTS, account_id, conn=conn, for_update=True)
        if not row or row.get("email_change_status") not in ("queued", "running"):
            return False
        target, source = _norm(changes.get("email_change_target")), _norm(changes.get("email_change_source"))
        original = _norm(row.get("email"))
        if (row.get("email_change_claim_op") != op.claim_ref(row, source)
                or not original or not target or not source or original == target
                or _norm(row.get("email_change_source")) != source
                or _norm(row.get("email_change_target")) not in ("", target)
                or _unfinished_recovery(conn, account_id, original)):
            return False
        # 已出现远端意图后只能核验结果；重复准备不能授权再次执行。
        if "remote_intent" in op.data or "remote_receipt" in op.data:
            return False
        expected = op.evidence(original, target, source, _version(row))
        if row.get("email_change_pending_op"):
            return row["email_change_pending_op"] == op.reference and op.data.get(_EVIDENCE) == expected
        previous = op.data.get(_EVIDENCE)
        if previous is not None and (not isinstance(previous, dict) or previous.get("run_id") == op.run_id):
            return False
        _write_evidence(conn, op, expected)
        if not records.patch_row(records.ACCOUNTS, account_id, {
            **changes, "email_change_pending_op": op.reference,
        }, conn=conn):
            raise RuntimeError("email_change_prepare_failed")
        return True


def _receipt(op, *, committed, begin=False):
    intent, receipt = op.data.get("remote_intent"), op.data.get("remote_receipt")
    if not isinstance(intent, dict) or not isinstance(receipt, dict):
        return None
    action = "change_email.begin" if begin else _ACTION
    request = intent.get("request_id") if begin else op.request_id
    if not isinstance(request, str) or not request.strip():
        return None
    for record in (intent, receipt):
        if record.get("action") != action or record.get("request_id") != request:
            return None
    state = receipt.get("receipt_state")
    if (intent.get("kind") != "remote_write" or intent.get("receipt_state") != state
            or receipt.get("outcome") != state):
        return None
    owner = intent.get("detail")
    detail = receipt.get("detail", {})
    if (not isinstance(owner, dict) or type(owner.get("account_id")) is not int
            or owner["account_id"] != op.account_id or not isinstance(detail, dict)):
        return None
    remote = detail.get("remote_result_confirmed")
    if state == "not_submitted":
        if (detail.get("response_observed") is True or detail.get("mutation_submitted") is not False
                or detail.get("action_dispatched") is not False):
            return None
    elif any(detail.get(key) is False for key in ("response_observed", "mutation_submitted", "action_dispatched")):
        return None
    if not committed and (state == "confirmed" or any(detail.get(key) for key in (
            "local_business_writeback_confirmed", "local_writeback_confirmed", "local_commit_confirmed",
            "local_readback_confirmed", "local_readback"))):
        return None
    if state in ("response_received", "local_commit_required", "confirmed") and remote is True:
        return "confirmed"
    if state == "rejected" and detail.get("response_observed") is not True:
        return None
    if state in ("rejected", "not_submitted") and (remote is None or remote is False):
        if not any(detail.get(key) for key in ("remote_response_confirmed", "remote_confirmed")):
            return "rejected"
    return None


def _failure_allowed(op, row, target, source, *, pending):
    """失败只能收口本次占用。待核验保留占用，不授权返还邮箱。"""
    if (not source or row.get("email_change_status") not in ("queued", "running")
            or row.get("email_change_claim_op") != op.claim_ref(row, source)
            or _norm(row.get("email_change_source")) != source):
        return False
    evidence = op.data.get(_EVIDENCE)
    before_request = "remote_intent" not in op.data and "remote_receipt" not in op.data
    expected_target = _norm(row.get("email_change_target"))
    if not row.get("email_change_pending_op"):
        # 领取失败等发生在准备前。手动重跑可能带有上一 Run 的旧凭据摘要。
        inherited = isinstance(evidence, dict) and evidence.get("run_id") != op.run_id
        return (before_request and (evidence is None or inherited)
                and (not expected_target or expected_target == target))
    original = _norm(row.get("email"))
    if (not target or target == original or target != expected_target
            or row["email_change_pending_op"] != op.reference
            or evidence != op.evidence(original, target, source, _version(row))):
        return False
    if pending or before_request:
        return True
    intent = op.data.get("remote_intent")
    begin = isinstance(intent, dict) and intent.get("action") == "change_email.begin"
    return _receipt(op, committed=False, begin=begin) == "rejected"


def check_binding(operation, row, *, target, source, ok, pending=False):
    """True 为同代已提交，False 为拒写，None 只允许继续首次提交。"""
    original, target, source = _norm(row.get("email")), _norm(target), _norm(source)
    if operation is None:
        if (row.get("email_change_claim_op") or unresolved(row) or row.get("email_change_committed_op")
                or (target and original == target)
                or (not ok and row.get("email_change_status") == "success")):
            return False
        return None

    if not ok:
        return None if _failure_allowed(operation, row, target, source, pending=pending) else False
    evidence = operation.data.get(_EVIDENCE)
    if not isinstance(evidence, dict) or not source or not target:
        return False
    state = _receipt(operation, committed="committed_version" in evidence)
    version = _version(row)
    if "committed_version" in evidence:
        return bool(
            ok and state == "confirmed" and evidence.get("run_id") == operation.run_id
            and evidence.get("account_id") == operation.account_id
            and evidence.get("operation") == row.get("email_change_committed_op") == operation.reference
            and evidence.get("committed_version") == version and evidence.get("version") == version - 1
            and original == target and _norm(row.get("email_source")) == source
            and evidence.get("after") == _digest(operation.reference, target, source)
        )
    if (row.get("email_change_claim_op") != operation.claim_ref(row, source)
            or row.get("email_change_pending_op") != operation.reference or original == target
            or evidence != operation.evidence(original, target, source, version)
            or _norm(row.get("email_change_target")) != target or _norm(row.get("email_change_source")) != source):
        return False
    if state != "confirmed":
        return False
    return None


def mark_committed(conn, operation, row, changes):
    """提交标记和绑定版本与账号行、档案、邮箱分配一起提交或回滚。"""
    version = _version(row) + 1
    changes["email_binding_version"] = version
    if operation is not None:
        changes["email_change_claim_op"] = None
        changes["email_change_pending_op"] = None
        changes["email_change_committed_op"] = operation.reference
        _write_evidence(conn, operation, {
            **operation.data[_EVIDENCE], "committed_version": version,
        })
