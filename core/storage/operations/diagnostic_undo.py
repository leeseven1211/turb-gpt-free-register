"""按原更正审计撤销，撤销本身保留独立幂等修订。"""
from __future__ import annotations

from core.storage.operations import common, diagnostic_revisions as revisions
from sqlalchemy import select
from core.storage.orm.operation_entities import DiagnosticRevision
from core.storage.orm.operation_commands import columns, first


def undo_diagnostic_correction_cur(cur, *, run_id: int, target_audit_id: int, change_key: str,
        reason: str = "撤销诊断更正", batch_key: str = "") -> dict:
    """供已有事务使用；不接收任意前值，也不覆盖后来的修订。"""
    run_id, target_audit_id = revisions.positive_id(run_id), revisions.positive_id(target_audit_id)
    if not isinstance(change_key, str) or not change_key.strip() or len(change_key) > 240 or "\x00" in change_key:
        raise ValueError("诊断修订幂等键无效")
    # 重放在重新准备之前处理，否则本次撤销已经追加的版本会被误判为后续修改。
    cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
        (f"{common._schema_name()}:diagnostic-change:{change_key}",))
    prior = first(cur.connection, select(*columns(DiagnosticRevision)).where(DiagnosticRevision.change_key == change_key))
    if prior:
        if (str(prior["run_id"]) != run_id or prior["rule_id"] != "restore_original"
                or str((prior["rule_context"] or {}).get("target_audit_id")) != target_audit_id
                or prior["reason"] != reason or prior["batch_key"] != batch_key):
            raise ValueError("诊断幂等键对应不同撤销请求")
        return {"status": "replayed", "run_id": run_id, "revision": prior["to_revision"],
            "audit_id": str(prior["id"]), "diagnostic": prior["after_diagnostic"]}
    proposal = revisions.prepare_diagnostic_restore_cur(cur, run_id=int(run_id), target_audit_id=int(target_audit_id),
        reason=reason, batch_key=batch_key)
    if proposal.get("status") == "skipped_conflict":
        return proposal
    return revisions.apply_diagnostic_correction_cur(cur, proposal=proposal, change_key=change_key)
