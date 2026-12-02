"""历史诊断的只读预览和有审计的原批量命令入口。"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
import re
import uuid

from core.operations import bulk_mutation_worker as worker, task_gateway
from core.operations.contracts import BulkItemResult
from core.operations.diagnostics import validate_observation, normalize_diagnostic
from core.operations.diagnostics.correction_rules import propose_historical_correction
from core.storage.operations import common, diagnostic_manifests as manifests
from core.storage.operations import diagnostic_revisions as revisions
from core.storage.operations.diagnostic_correction_source import read_rule_events_cur
from core.storage.operations.diagnostic_history_sources import read_domain_events_cur, attach_registration_source_cur, history_input_fingerprint_sql
from core.storage.operations.diagnostic_reads import diagnostic_validity_sql, selected_diagnostic_source_cur

OPERATION = "task_diagnostic_correct"
MAX_MANIFEST_RUNS = 1000


def _run_cur(cur, run_id, *, lock=False):
    identity = int(revisions.positive_id(run_id))
    cur.execute(f"SELECT r.source_system FROM {common._table('operation_runs')} r WHERE r.id=%s" +
                (" FOR UPDATE OF r" if lock else ""), (identity,))
    owner = cur.fetchone()
    if owner is None:
        return None
    # 与最终 CAS 共用来源选择；原生 Run 不依赖任何可选旧来源表。
    sources = selected_diagnostic_source_cur(cur, run_alias="r", source_systems=(owner["source_system"],))
    source_join, _ = sources
    summary = "s.source_summary" if source_join else "r.result_summary"
    message = "s.effective_error_message" if source_join else "r.error_message"
    cur.execute(f"SELECT r.*, t.task_type, t.attempt_id, {summary} AS effective_summary, "
        f"{message} AS effective_message, {diagnostic_validity_sql(run_alias='r', sources=sources)} AS diagnostic_check "
        f"FROM {common._table('operation_runs')} r JOIN {common._table('operation_tasks')} t ON t.id=r.task_id {source_join} "
        "WHERE r.id=%s", (identity,))
    row = cur.fetchone()
    return attach_registration_source_cur(cur, dict(row)) if row else None


def _entry_cur(cur, run, *, batch_key):
    rule_events = read_rule_events_cur(cur, run)
    domain_events = read_domain_events_cur(cur, run)
    events = sorted({event["id"]: event for event in [*rule_events, *domain_events]}.values(), key=lambda event: event["id"])
    # 事件 token 来自数据库统一表达式；规则前提的集合变化也使清单失效。
    cur.execute(f"SELECT {history_input_fingerprint_sql(run_alias='r')} AS fingerprint "
                f"FROM {common._table('operation_runs')} r WHERE r.id=%s", (run["id"],))
    fingerprint = cur.fetchone()["fingerprint"]
    state = run["diagnostic_check"]["state"]
    effective = {**run, "result_summary": run["effective_summary"] if run.get("effective_summary") is not None else run.get("result_summary"),
        "error_message": run.get("effective_message") if run.get("effective_message") is not None else run.get("error_message")}
    correction = propose_historical_correction(effective, rule_events)
    if state == "ready" and correction is None:
        return None
    if correction:
        observed = correction["diagnostic"]
        rule_id, reason, version = correction["rule_id"], correction["reason"], correction["rule_version"]
        classification = "retract_location" if correction["kind"] == "retract_location" else "certain"
    else:
        # 历史业务适配器返回已有受控事实；缺少事实时交给纯旧兼容规则如实记录缺口。
        from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic
        observed = adapt_historical_diagnostic(effective, domain_events or events)
        rule_id, reason, version = "historical_normalize", "按当前证据规范化历史诊断", 1
        classification = "certain"
    observed = normalize_diagnostic(context={**run, "run_id": run["id"]}, observation=observed,
        evidence=events, legacy=effective)
    proposal = revisions.prepare_diagnostic_proposal_cur(cur, run_id=run["id"], observation=observed,
        rule_id=rule_id, reason=reason, rule_version=version, batch_key=batch_key)
    proposal["rule_input_fingerprint"] = fingerprint
    primary = proposal["after_diagnostic"].get("primary")
    if proposal["before_diagnostic"] == proposal["after_diagnostic"]:
        return None
    if classification != "retract_location" and primary and primary["resolution"] in {"missing", "conflict"}:
        classification = "evidence_missing"
    return {"proposal": proposal, "classification": classification, "input_fingerprint": fingerprint}


def _manifest(entries, batch_key, mode):
    value = {"version": 1, "batch_key": batch_key, "mode": mode, "entries": entries}
    return {**value, "digest": revisions.proposal_digest(value)}


def validate_manifest(value):
    if not isinstance(value, Mapping) or set(value) != {"version", "batch_key", "mode", "entries", "digest"}:
        raise ValueError("诊断清单字段无效")
    if (type(value["version"]) is not int or value["version"] != 1 or value["mode"] not in ("normalize", "undo")
            or not isinstance(value["batch_key"], str) or not 1 <= len(value["batch_key"]) <= 160
            or not isinstance(value["entries"], list) or not 1 <= len(value["entries"]) <= MAX_MANIFEST_RUNS):
        raise ValueError("诊断清单范围无效")
    if value["digest"] != revisions.proposal_digest({key: item for key, item in value.items() if key != "digest"}):
        raise ValueError("诊断清单内容已改变，请重新预览")
    ids = []
    for entry in value["entries"]:
        if not isinstance(entry, dict) or set(entry) != {"proposal", "classification", "input_fingerprint"}:
            raise ValueError("诊断清单条目无效")
        proposal = entry["proposal"]
        if not isinstance(proposal, dict) or set(proposal) != revisions._PROPOSAL_FIELDS:
            raise ValueError("诊断清单修订字段无效")
        ids.append(revisions.positive_id(proposal["run_id"]))
        if proposal["batch_key"] != value["batch_key"]:
            raise ValueError("诊断清单批次不一致")
        revisions._metadata(**{key: proposal[key] for key in ("rule_id", "rule_version", "reason", "batch_key", "rule_context")})
        if type(proposal["expected_revision"]) is not int or proposal["expected_revision"] < 0:
            raise ValueError("诊断清单版本无效")
        if proposal["mode"] not in ("normalize", "restore_original") or not isinstance(proposal["terminal_status"], str) or proposal["terminal_status"] not in revisions.DIAGNOSTIC_TERMINAL_STATUSES:
            raise ValueError("诊断清单状态无效")
        for key in ("run_uuid", "task_uuid", "execution_id"):
            item = proposal[key]
            if item is not None and (not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", item)):
                raise ValueError("诊断清单身份无效")
        if not isinstance(proposal["expected_source_token"], str) or not re.fullmatch(r"[0-9a-f]{32}", proposal["expected_source_token"]):
            raise ValueError("诊断清单来源指纹无效")
        tokens = proposal["expected_evidence_tokens"]
        if not isinstance(tokens, list) or len(tokens) > 4 or any(not isinstance(token, str) or
                not re.fullmatch(r"[1-9][0-9]{0,18}:[0-9a-f]{32}", token) for token in tokens):
            raise ValueError("诊断清单证据指纹无效")
        fingerprint = entry["input_fingerprint"]
        if proposal["rule_input_fingerprint"] != fingerprint:
            raise ValueError("诊断清单规则依据不一致")
        if fingerprint is not None and (not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9a-f]{32}", fingerprint)):
            raise ValueError("诊断清单规则指纹无效")
        if entry["classification"] not in ("certain", "retract_location", "evidence_missing", "restore_original"):
            raise ValueError("诊断清单分类无效")
        for key in ("before_diagnostic", "after_diagnostic"):
            if proposal[key] is not None:
                validate_observation(proposal[key])
    if len(set(ids)) != len(ids):
        raise ValueError("诊断清单有重复 Run")
    return dict(value)


def preview_diagnostics(run_ids=None, *, after_run_id=None, limit=100, batch_key=None):
    """每页最多一千 Run；覆盖统计明确限定本页，不把缺口当成已证实根因。"""
    if type(limit) is not int or not 1 <= limit <= MAX_MANIFEST_RUNS:
        raise ValueError("诊断预览每页需在 1 至 1000 条之间")
    batch = batch_key or f"diagnostic-{uuid.uuid4().hex}"
    if not isinstance(batch, str) or not 1 <= len(batch) <= 160:
        raise ValueError("诊断批次编号无效")
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        if run_ids is None:
            after = int(revisions.positive_id(after_run_id)) if after_run_id is not None else 0
            cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE id>%s "
                        f"AND (status IN ({common._TERMINAL_STATUS_SQL}) OR "
                        "(source_system='registration_jobs' AND status IN ('request_unknown','manual_reconcile'))) ORDER BY id LIMIT %s", (after, limit+1))
            found = [str(row["id"]) for row in cur.fetchall()]
            has_more, ids = len(found) > limit, found[:limit]
        else:
            if not isinstance(run_ids, (list, tuple)) or len(run_ids) > limit:
                raise ValueError("诊断预览目标超过本页范围")
            ids = list(dict.fromkeys(revisions.positive_id(value) for value in run_ids))
            has_more = False
        entries, states, classes = [], Counter(), Counter()
        for run_id in ids:
            run = _run_cur(cur, run_id)
            if run is None or not revisions.terminal_run(run):
                states["unavailable"] += 1
                continue
            states[run["diagnostic_check"]["state"]] += 1
            entry = _entry_cur(cur, run, batch_key=batch)
            if entry:
                entries.append(entry)
                classes[entry["classification"]] += 1
        return {"manifest": _manifest(entries, batch, "normalize"), "batch_key": batch,
                "coverage": {"scope": "selected_runs" if run_ids is not None else "page", "total": len(ids),
                    **{name: states[name] for name in ("ready", "legacy", "stale", "unavailable")},
                    "classified_count": len(entries), "identified_count": classes["certain"],
                    "evidence_missing_count": classes["evidence_missing"]},
                "classifications": dict(classes), "next_run_id": ids[-1] if has_more and ids else None}


def preview_undo(audit_ids, *, batch_key=None):
    if not isinstance(audit_ids, (list, tuple)) or not 1 <= len(audit_ids) <= MAX_MANIFEST_RUNS:
        raise ValueError("撤销预览目标数量无效")
    batch = batch_key or f"diagnostic-undo-{uuid.uuid4().hex}"
    entries, skipped = [], 0
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        for value in dict.fromkeys(revisions.positive_id(value) for value in audit_ids):
            cur.execute(f"SELECT run_id FROM {common._table('operation_diagnostic_revisions')} WHERE id=%s", (int(value),))
            row = cur.fetchone()
            if not row or not row["run_id"]:
                skipped += 1
                continue
            proposal = revisions.prepare_diagnostic_restore_cur(cur, run_id=row["run_id"], target_audit_id=int(value), batch_key=batch)
            if proposal.get("status") == "skipped_conflict":
                skipped += 1
            else:
                entries.append({"proposal": proposal, "classification": "restore_original", "input_fingerprint": None})
    return {"manifest": _manifest(entries, batch, "undo"), "batch_key": batch,
            "requested_count": len(audit_ids), "eligible_count": len(entries), "skipped_count": skipped}


def _recompute_entry_cur(cur, entry, *, batch_key, lock=False):
    proposal = entry["proposal"]
    run = _run_cur(cur, proposal["run_id"], lock=lock)
    if run is None or not revisions.terminal_run(run):
        return None
    if proposal["mode"] == "restore_original":
        result = revisions.prepare_diagnostic_restore_cur(cur, run_id=run["id"],
            target_audit_id=proposal["rule_context"]["target_audit_id"], reason=proposal["reason"],
            rule_version=proposal["rule_version"], batch_key=batch_key)
        return None if "status" in result else {"proposal": result, "classification": "restore_original", "input_fingerprint": None}
    return _entry_cur(cur, run, batch_key=batch_key)


def apply_manifest(manifest, *, idempotency_key, trigger="manual"):
    """重新计算审批内容，原子保存窄清单与原命令；业务不执行远端请求。"""
    value = validate_manifest(manifest)
    register_handlers()
    worker.commands.init()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{common._schema_name()}:diagnostic-manifest:{value['batch_key']}",))
        existing = manifests.find_cur(cur, value["batch_key"], lock=True)
        if not existing:
            for entry in value["entries"]:
                expected = entry["proposal"]
                current = _recompute_entry_cur(cur, entry, batch_key=value["batch_key"])
                # 来源或版本变化交给块回执明确跳过；同依据的新值变化说明清单被编辑。
                if current and current["input_fingerprint"] == entry["input_fingerprint"] and all(
                        current["proposal"][key] == expected[key] for key in
                        ("expected_source_token", "expected_evidence_tokens", "expected_revision", "before_diagnostic", "run_uuid")) and current != entry:
                    raise ValueError("诊断清单与当前规则不一致，请重新预览")
        saved, _ = manifests.save_cur(cur, value)
        submitted = worker.submit_bulk_mutation(OPERATION,
            [entry["proposal"]["run_id"] for entry in value["entries"]], {"manifest_id": str(saved["id"])},
            idempotency_key=idempotency_key, trigger=trigger, conn=conn)
        if saved["command_id"] is not None and saved["command_id"] != submitted["command_id"]:
            raise ValueError("诊断清单已提交，请使用原幂等键恢复")
        manifests.attach_cur(cur, saved["id"], command_id=submitted["command_id"], task_id=submitted["task_id"])
    if not submitted.get("reused"):
        task_gateway.notify_dispatch()
    return {**submitted, "manifest_id": str(saved["id"]), "batch_key": value["batch_key"], "target_count": len(value["entries"])}


def _apply_chunk(chunk, parameters, *, conn):
    results = []
    with conn.cursor() as cur:
        entries = manifests.entries_cur(cur, parameters["manifest_id"], chunk)
        for run_id in chunk:
            entry = entries.get(str(run_id))
            if entry is None:
                raise ValueError("诊断清单缺少命令目标")
            key = f"manifest:{parameters['manifest_id']}:{run_id}"
            cur.execute(f"SELECT * FROM {common._table('operation_diagnostic_revisions')} WHERE change_key=%s", (key,))
            prior = cur.fetchone()
            if prior:
                applied = revisions.apply_diagnostic_correction_cur(cur, proposal=entry["proposal"], change_key=key)
            elif _recompute_entry_cur(cur, entry, batch_key=entry["proposal"]["batch_key"], lock=True) != entry:
                applied = {"status": "skipped_conflict", "run_id": str(run_id)}
            else:
                applied = revisions.apply_diagnostic_correction_cur(cur, proposal=entry["proposal"], change_key=key)
            skipped = applied["status"] == "skipped_conflict"
            results.append(BulkItemResult(run_id, "skipped" if skipped else "updated",
                reason_code="diagnostic_revision_conflict" if skipped else None,
                reason="证据或版本已变化，保留当前诊断" if skipped else "诊断修订已保存",
                data={name: applied[name] for name in ("status", "run_id", "revision", "audit_id") if name in applied}))
    return results


def register_handlers(register=None):
    (register or worker.register_bulk_mutation_handler)(OPERATION, _apply_chunk,
        parameter_allowlist=("manifest_id",), chunk_size=100)


def manifest_status(manifest_id):
    with common._connect() as conn, conn.cursor() as cur:
        row = manifests.get_cur(cur, manifest_id)
        count = len(row["manifest"]["entries"])
        cur.execute(f"SELECT to_revision FROM {common._table('operation_diagnostic_revisions')} WHERE batch_key=%s", (row["batch_key"],))
        applied = len(cur.fetchall())
    command = worker.commands.get_command(row["command_id"]) if row["command_id"] else None
    return {"manifest_id": str(row["id"]), "batch_key": row["batch_key"], "command_id": str(row["command_id"]) if row["command_id"] else None,
            "target_count": count, "applied_count": applied, "result": command.get("result") if command else None}
