"""诊断清单和依赖观察共用的事务内 CAS；只修改 Run 诊断与审计。"""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
import re

from core.operations.diagnostics import validate_observation
from core.storage.operations import common
from core.storage.operations.diagnostics import prepare_diagnostic_cur, diagnostic_event_token_sql
from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur
from sqlalchemy import select
from core.storage.orm.operation_entities import DiagnosticRevision, OperationRun, OperationTask
from core.storage.orm.operation_commands import by_id, columns, first, insert_returning

_REVISION_TABLE = "operation_diagnostic_revisions"
_PROPOSAL_FIELDS = {
    "run_id", "run_uuid", "task_uuid", "execution_id", "terminal_status", "expected_revision",
    "expected_source_token", "expected_evidence_tokens", "before_diagnostic", "after_diagnostic",
    "rule_id", "rule_version", "reason", "batch_key", "rule_context", "mode", "rule_input_fingerprint",
}
_CONTEXT_IDS = {"dependency_id", "child_run_id", "child_task_id", "target_audit_id"}


DIAGNOSTIC_TERMINAL_STATUSES = common._TERMINAL_STATUSES | {"request_unknown", "manual_reconcile"}


def terminal_run(run) -> bool:
    return run["status"] in common._TERMINAL_STATUSES or (
        run.get("source_system") == "registration_jobs" and run["status"] in {"request_unknown", "manual_reconcile"})


def json_value(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def proposal_digest(value) -> str:
    return hashlib.sha256(json_value(value).encode()).hexdigest()


def positive_id(value) -> str:
    if type(value) is int and 0 < value < 2**63:
        return str(value)
    if type(value) is str and re.fullmatch(r"[1-9][0-9]{0,18}", value) and int(value) < 2**63:
        return value
    raise ValueError("诊断目标必须是正 bigint 编号")


def _metadata(*, rule_id, rule_version, reason, batch_key, rule_context):
    if not isinstance(rule_id, str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,120}", rule_id):
        raise ValueError("诊断规则编号无效")
    if type(rule_version) is not int or rule_version <= 0:
        raise ValueError("诊断规则版本无效")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
        raise ValueError("诊断修订理由无效")
    if not isinstance(batch_key, str) or len(batch_key) > 160 or "\x00" in batch_key:
        raise ValueError("诊断批次编号无效")
    context = dict(rule_context or {})
    if set(context) - _CONTEXT_IDS:
        raise ValueError("诊断规则上下文字段无效")
    return {"rule_id": rule_id, "rule_version": rule_version, "reason": reason,
            "batch_key": batch_key, "rule_context": {key: positive_id(value) for key, value in context.items()}}


def _run(cur, run_id, *, lock=False):
    statement = select(*columns(OperationRun), OperationTask.task_uuid, OperationTask.task_type).join(
        OperationTask, OperationTask.id == OperationRun.task_id,
    ).where(OperationRun.id == int(positive_id(run_id)))
    return first(cur.connection, statement.with_for_update(of=OperationRun) if lock else statement)


def prepare_diagnostic_proposal_cur(cur, *, run_id: int, observation: Mapping | None,
        rule_id: str, reason: str, rule_version: int = 1, batch_key: str = "",
        rule_context: Mapping | None = None, include_legacy: bool = True) -> dict:
    """只读生成前后值和数据库指纹，调用方决定何时应用；不持久化预览。"""
    metadata = _metadata(rule_id=rule_id, rule_version=rule_version, reason=reason,
                         batch_key=batch_key, rule_context=rule_context)
    run = _run(cur, run_id)
    if run is None:
        raise LookupError("诊断 Run 不存在")
    if not terminal_run(run):
        raise ValueError("仅终态 Run 可规范化诊断")
    after = prepare_diagnostic_cur(cur, run=run, observation=observation, legacy=run,
        include_legacy=include_legacy)
    return {
        **metadata, "mode": "normalize", "run_id": str(run["id"]), "run_uuid": run["run_uuid"],
        "task_uuid": run["task_uuid"], "execution_id": run["execution_id"], "terminal_status": run["status"],
        "expected_revision": int(run["diagnostic_revision"]),
        "expected_source_token": after["basis"]["source_token"],
        "expected_evidence_tokens": after["basis"]["evidence_tokens"],
        "before_diagnostic": run["diagnostic"], "after_diagnostic": after, "rule_input_fingerprint": None,
    }


def _restore_target(cur, run, audit_id):
    target = by_id(cur.connection, DiagnosticRevision, int(positive_id(audit_id)))
    if (not target or target["run_uuid"] != run["run_uuid"] or target["run_id"] != run["id"]
            or run["diagnostic_revision"] != target["to_revision"]
            or run["diagnostic"] != target["after_diagnostic"]):
        return None
    return dict(target)


def _restored_snapshot_check_sql(cur, run, *, run_alias):
    sources = selected_diagnostic_source_cur(cur, run_alias="restored", source_systems=(run["source_system"],))
    validity = diagnostic_validity_sql(run_alias="restored", sources=sources)
    return f"""(SELECT {validity} FROM jsonb_populate_record({common._quote(run_alias)},
        jsonb_build_object('diagnostic',%s::jsonb)) restored)"""


def _restored_snapshot_basis_cur(cur, run, diagnostic):
    check = _restored_snapshot_check_sql(cur, run, run_alias="r")
    cur.execute(f"SELECT {check} AS diagnostic_check FROM {common._table('operation_runs')} r WHERE r.id=%s",
        (json_value(diagnostic), run["id"]))
    checked = cur.fetchone()["diagnostic_check"]
    return checked if checked["state"] == "ready" else None


def prepare_diagnostic_restore_cur(cur, *, run_id: int, target_audit_id: int,
        reason="撤销诊断更正", rule_version=1, batch_key="") -> dict:
    """写端确认原快照仍适用后原样恢复；原 NULL 同样保留。"""
    run = _run(cur, run_id)
    target = _restore_target(cur, run, target_audit_id) if run else None
    if not target or not terminal_run(run):
        return {"status": "skipped_conflict", "run_id": positive_id(run_id)}
    proposal = prepare_diagnostic_proposal_cur(cur, run_id=run_id, observation=None,
        rule_id="restore_original", reason=reason, rule_version=rule_version, batch_key=batch_key,
        rule_context={"target_audit_id": target_audit_id})
    if target["before_diagnostic"] is not None:
        basis = _restored_snapshot_basis_cur(cur, run, target["before_diagnostic"])
        if basis is None:
            return {"status": "skipped_conflict", "run_id": positive_id(run_id)}
        proposal.update(expected_source_token=basis["source_token"], expected_evidence_tokens=basis["evidence_tokens"])
    proposal.update(mode="restore_original", after_diagnostic=target["before_diagnostic"])
    return proposal


def _receipt(row, status):
    return {"status": status, "run_id": str(row["run_id"]) if row["run_id"] else None,
            "revision": row["to_revision"], "audit_id": str(row["id"]), "diagnostic": row["after_diagnostic"]}


def apply_diagnostic_correction_cur(cur, *, proposal: Mapping, change_key: str, include_legacy: bool = True) -> dict:
    """在原事务锁定目标 Run，重验来源及前值，并原子追加修订；不改 Task/回执。"""
    if not isinstance(proposal, Mapping) or set(proposal) != _PROPOSAL_FIELDS:
        raise ValueError("诊断修订清单字段无效")
    if not isinstance(change_key, str) or not change_key.strip() or len(change_key) > 240 or "\x00" in change_key:
        raise ValueError("诊断修订幂等键无效")
    metadata = _metadata(**{key: proposal[key] for key in ("rule_id", "rule_version", "reason", "batch_key", "rule_context")})
    run_id = positive_id(proposal["run_id"])
    if type(proposal["expected_revision"]) is not int or proposal["expected_revision"] < 0:
        raise ValueError("诊断修订版本无效")
    digest = proposal_digest(proposal)
    # 幂等键锁不锁业务 Task，也不改变准入或重跑资格。
    cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                (f"{common._schema_name()}:diagnostic-change:{change_key}",))
    prior = first(cur.connection, select(*columns(DiagnosticRevision)).where(DiagnosticRevision.change_key == change_key))
    if prior:
        if prior["proposal_hash"] != digest:
            raise ValueError("诊断幂等键对应不同清单")
        return _receipt(prior, "replayed")
    run = _run(cur, run_id, lock=True)
    conflict = {"status": "skipped_conflict", "run_id": run_id}
    if (not run or not terminal_run(run)
            or run["run_uuid"] != proposal["run_uuid"] or run["task_uuid"] != proposal["task_uuid"]
            or run["execution_id"] != proposal["execution_id"] or run["status"] != proposal["terminal_status"]
            or run["diagnostic_revision"] != proposal["expected_revision"]
            or run["diagnostic"] != proposal["before_diagnostic"]):
        return conflict
    after = proposal["after_diagnostic"]
    if proposal["mode"] == "restore_original":
        target = _restore_target(cur, run, metadata["rule_context"].get("target_audit_id"))
        if not target or after != target["before_diagnostic"]:
            return conflict
        if after is None:
            check_basis = prepare_diagnostic_cur(cur, run=run, observation=None, legacy=run)["basis"]
        else:
            check_basis = _restored_snapshot_basis_cur(cur, run, after)
            if check_basis is None:
                return conflict
    elif proposal["mode"] == "normalize":
        after = validate_observation(after)
        check = prepare_diagnostic_cur(cur, run=run, observation=after, legacy=run, include_legacy=include_legacy)
        if check != after:
            return conflict
        check_basis = check["basis"]
    else:
        raise ValueError("诊断修订模式无效")
    if (check_basis["source_token"] != proposal["expected_source_token"]
            or check_basis["evidence_tokens"] != proposal["expected_evidence_tokens"]):
        return conflict
    rule_fingerprint = proposal["rule_input_fingerprint"]
    if rule_fingerprint is not None:
        from core.storage.operations.diagnostic_history_sources import history_input_fingerprint_sql
        cur.execute(f"SELECT {history_input_fingerprint_sql(run_alias='r')} AS fingerprint "
                    f"FROM {common._table('operation_runs')} r WHERE r.id=%s", (run["id"],))
        if cur.fetchone()["fingerprint"] != rule_fingerprint:
            return conflict
    version = int(run["diagnostic_revision"]) + 1
    # 最后一条 UPDATE 再从同一数据库快照比较源指纹和采用的主证据，
    # 不依赖前面 Python 比较与实际写入之间来源仍然没有变化。
    join, basis = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=(run["source_system"],))
    token = diagnostic_event_token_sql(event_alias="e")
    expected_tokens = proposal["expected_evidence_tokens"]
    evidence_ids = [int(value.split(":", 1)[0]) for value in expected_tokens]
    from core.storage.operations.diagnostic_history_sources import history_input_fingerprint_sql
    rule_basis = history_input_fingerprint_sql(run_alias="r") if rule_fingerprint is not None else "NULL::text"
    restore_valid, restore_args = "TRUE", ()
    if proposal["mode"] == "restore_original" and after is not None:
        restore_valid = f"({_restored_snapshot_check_sql(cur, run, run_alias='r')})->>'state'='ready'"
        restore_args = (json_value(after),)
    cur.execute(f"""WITH current_basis AS (
        SELECT r.id,{basis} AS source,{rule_basis} AS rule_input,{restore_valid} AS restore_valid,
            (SELECT COALESCE(jsonb_agg({token} ORDER BY e.id),'[]'::jsonb)
             FROM {common._table('operation_events')} e WHERE e.id=ANY(%s::bigint[])
                 AND e.run_id=r.id AND e.task_id=r.task_id) AS evidence
        FROM {common._table('operation_runs')} r {join} WHERE r.id=%s)
        UPDATE {common._table('operation_runs')} target SET diagnostic=%s::jsonb,
            diagnostic_revision=%s,diagnostic_updated_at=now() FROM current_basis b
        WHERE target.id=b.id AND b.source=%s AND b.evidence=%s::jsonb
            AND b.rule_input IS NOT DISTINCT FROM %s AND b.restore_valid RETURNING target.id""",
        (*restore_args, evidence_ids, run["id"], None if after is None else json_value(after), version,
         proposal["expected_source_token"], json_value(expected_tokens), rule_fingerprint))
    if cur.fetchone() is None:
        return conflict
    fingerprint = {"source": proposal["expected_source_token"], "evidence": proposal["expected_evidence_tokens"],
                   "rule_input": proposal["rule_input_fingerprint"]}
    revision = insert_returning(cur.connection, DiagnosticRevision, {
        "change_key": change_key, "batch_key": metadata["batch_key"], "run_id": run["id"],
        "run_uuid": run["run_uuid"], "task_uuid": run["task_uuid"], "from_revision": version-1,
        "to_revision": version, "before_diagnostic": proposal["before_diagnostic"], "after_diagnostic": after,
        "basis_fingerprint": fingerprint, "reason": metadata["reason"], "rule_id": metadata["rule_id"],
        "rule_version": metadata["rule_version"], "rule_context": metadata["rule_context"], "proposal_hash": digest,
    })
    return _receipt(revision, "applied")


# 纯数据契约供业务清单校验使用，不暴露数据库能力。
PROPOSAL_FIELDS = frozenset(_PROPOSAL_FIELDS)
validate_metadata = _metadata
