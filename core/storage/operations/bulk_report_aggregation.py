"""批量任务的只读报告：固定名单、所属轮次与 Run 证据。"""

from __future__ import annotations


from collections import Counter, defaultdict
from datetime import datetime, timezone

from core.operations.presentation import public_result_status
from core.storage.operations.bulk_common import TERMINAL, public_metrics


def _timestamp(value):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (ValueError, OverflowError):
            return None
    if not isinstance(value, datetime) or value.tzinfo is None:
        return None
    return value.astimezone(timezone.utc)


def _duration(runs: list[dict], state: str, *, has_execution: bool) -> tuple[float | None, bool]:
    """每账号链首个开始至最后结束；并行子任务不重复累加。"""
    from core.storage.operations import bulk_report

    if state not in TERMINAL:
        return None, False
    started = [run for run in runs if run.get("started_at")]
    if not started:
        return None, has_execution
    ranges = [
        (bulk_report._timestamp(run.get("started_at")), bulk_report._timestamp(run.get("completed_at")))
        for run in started
    ]
    if any(start is None or end is None or end < start for start, end in ranges):
        return None, True
    if any(
        public_result_status(run.get("status"), run.get("result_summary")) not in TERMINAL
        and run.get("status") not in {"stopped", "deactivated", "unsupported", "skipped", "interrupted"}
        for run in started
    ):
        return None, True
    return (max(end for _, end in ranges) - min(start for start, _ in ranges)).total_seconds(), False


def aggregate_report(targets: list[dict], *, batch: dict, scope: dict, projection: dict) -> dict:
    """纯聚合入口，绝不读取账号表中的历史套餐或令牌。"""
    from core.storage.operations import bulk_report

    operation_key = batch["action_key"]
    if operation_key == "plan_check":
        from core.bulk_operations.plan_report_evidence import normalize_plan_report_evidence

    buckets = Counter()
    plans = Counter()
    offers = Counter()
    offer_plans = Counter()
    offer_kinds = defaultdict(Counter)
    refresh = Counter()
    elapsed = []
    missing_times = 0
    for target in targets:
        runs = target.get("runs") or []
        primary = [run for run in runs if run.get("relation") in {"owned_root", "owned_continuation"}]
        latest = max(
            primary or runs, key=lambda run: (run.get("generation") or 0, run.get("id") or 0), default={}
        )
        summary = latest.get("result_summary") or {}
        state = public_result_status(target["outcome"], summary)
        buckets[state] += 1
        duration, missing = bulk_report._duration(
            runs,
            state,
            has_execution=bool(
                target.get("chain_started_at") or (runs and state not in {"not_executed", "cancelled"})
            ),
        )
        if duration is not None:
            elapsed.append(duration)
        missing_times += int(missing)
        if operation_key != "plan_check":
            continue
        evidence = normalize_plan_report_evidence(
            runs, state=state, projected_result=(target.get("result") or {}).get("result") or {}
        )
        plans[evidence.get("plan") or "unknown"] += 1
        offer = evidence.get("offer") or {}
        offers[
            "with_offer_accounts"
            if offer.get("has_offer")
            else "confirmed_no_offer_accounts"
            if offer.get("confirmed_none")
            else "unknown_accounts"
        ] += 1
        # 同一账号在多个国家查询到同套餐/优惠，只贡献一个账号。
        account_kinds = defaultdict(set)
        for row in offer.get("by_plan") or []:
            if row.get("plan"):
                account_kinds[row["plan"]].update(row.get("kinds") or [])
        for plan, kinds in account_kinds.items():
            offer_plans[plan] += 1
            for kind in kinds:
                offer_kinds[plan][kind] += 1
        for key, value in (evidence.get("at_refresh") or {}).items():
            if value is True:
                refresh[f"{key}_accounts"] += 1
    completed = sum(buckets.get(key, 0) for key in TERMINAL)
    total = len(targets)
    complete = (
        scope.get("state") in bulk_report._COMPLETED_SCOPES
        and completed == total
        and projection["state"] == "current"
    )
    phase = "preparing" if scope.get("state") == "preparing" else "completed" if complete else "running"
    report = {
        "schema_version": bulk_report._REPORT_VERSION,
        "batch_id": batch["batch_id"],
        "operation_key": operation_key,
        "view": {"kind": scope["kind"], "round_id": scope.get("round_id"), "round_no": scope.get("round_no")},
        "phase": phase,
        "population_ready": scope.get("target_count") is not None,
        "summary_revision": scope["summary_revision"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "projection": projection,
        "totals": {
            "accounts": total,
            "completed": completed,
            "active": total - completed,
            **{
                key: buckets.get(key, 0)
                for key in ("success", "failed", "partial_success", "not_executed", "cancelled")
            },
        },
        "duration": {
            "sample_count": len(elapsed),
            "missing_count": missing_times,
            "avg_seconds": round(sum(elapsed) / len(elapsed), 3) if elapsed else None,
            "min_seconds": round(min(elapsed), 3) if elapsed else None,
            "max_seconds": round(max(elapsed), 3) if elapsed else None,
            "measurement": "account_execution_elapsed",
        },
        "business_summary": public_metrics(scope.get("metrics") or {}),
    }
    if operation_key != "plan_check":
        return report
    report.update(
        {
            "plans": [{"plan": plan, "accounts": count} for plan, count in sorted(plans.items())],
            "offers": {
                **{
                    key: offers.get(key, 0)
                    for key in ("with_offer_accounts", "confirmed_no_offer_accounts", "unknown_accounts")
                },
                "by_plan": [
                    {
                        "plan": plan,
                        "accounts": count,
                        "kinds": [
                            {"kind": kind, "accounts": n} for kind, n in sorted(offer_kinds[plan].items())
                        ],
                    }
                    for plan, count in sorted(offer_plans.items())
                ],
            },
            "at_refresh": {
                f"{key}_accounts": refresh.get(f"{key}_accounts", 0)
                for key in (
                    "expired",
                    "invalid",
                    "missing_token",
                    "attempted",
                    "succeeded",
                    "failed",
                    "pending",
                    "not_needed",
                    "unknown",
                    "not_executed",
                )
            },
        }
    )
    return report
