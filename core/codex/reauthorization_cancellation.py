"""按集合读取原生 Codex 授权 Run 并提交精确的取消请求。"""
from __future__ import annotations

from core.storage import records
from core.storage.codex import bulk_submission as storage


def cancel(ids, skipped, emails):
    """一次集合预取账号与活动 Run，再按精确 Run 发出取消信号。"""
    from core.storage.operations import cancellation
    normalized_emails = list(dict.fromkeys(
        str(value or "").strip() for value in emails if isinstance(value, str) and str(value or "").strip()
    ))
    records.init()
    with records.transaction() as conn:
        rows = storage.accounts(conn, account_ids=ids, emails=[value.casefold() for value in normalized_emails],
                                for_update=False)
        by_id = {int(row["id"]): row for row in rows}
        by_email = {str(row.get("email") or "").strip().casefold(): row for row in rows}
        active = storage.reauthorization_runs(conn, by_id)
        targets = [(("id", number), by_id.get(number)) for number in ids]
        targets.extend((("email", email), by_email.get(email.casefold())) for email in normalized_emails)
        targets.sort(key=lambda entry: (
            (active.get(int(entry[1]["id"])) or {}).get("id", 2**63) if entry[1] else 2**63,
            int(entry[1]["id"]) if entry[1] else 2**63,
        ))
        target_ids = {int(account["id"]) for _, account in targets if account is not None}
        cancellations = cancellation.cancel_runs_many(conn, [
            {"id": int(run["id"]), "expected_status": run["status"], "reason": "用户手动停止 Codex 补跑"}
            for account_id, run in active.items() if account_id in target_ids
        ])
        stopped = []
        seen = set()
        for (kind, value), account in targets:
            key = int(account["id"]) if account else f"{kind}:{value}"
            if key in seen:
                continue
            seen.add(key)
            shown_email = str((account or {}).get("email") or (value if kind == "email" else "")).strip()
            if account is None:
                skipped.append({kind: value, "reason": "账号不存在", "reason_code": "account_missing"})
                continue
            run = active.get(int(account["id"]))
            if not run:
                skipped.append({"id": int(account["id"]), "email": shown_email,
                                "reason": "未处于补跑中", "reason_code": "run_not_active"})
                continue
            result = cancellations.get(int(run["id"]))
            if result is None:
                skipped.append({"id": int(account["id"]), "email": shown_email,
                                "reason": "执行实例不存在", "reason_code": "run_missing"})
                continue
            if result.get("cancel_skipped"):
                skipped.append({"id": int(account["id"]), "email": shown_email,
                                "reason": result.get("message") or "任务状态已变化",
                                "reason_code": "run_state_changed"})
                continue
            cancelled = result.get("status") == "cancelled"
            stopped.append({"id": int(account["id"]), "email": shown_email,
                            "run_id": int(result["id"]), "running": not cancelled})
        storage.project_cancel_requested(conn, stopped)
    return {"ok": True, "stopped": stopped, "stopped_count": len(stopped),
            "skipped": skipped, "skipped_count": len(skipped)}
