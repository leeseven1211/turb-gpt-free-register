# -*- coding: utf-8 -*-
"""持久outbox增量投影；不扫描或改写注册批次。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, func
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationTargetRound as Target,
    OperationRunLink as Link,
    OperationProjectionOutbox as Outbox,
)
from core.storage.orm.operation_entities import OperationRun as Run

import hashlib
import logging
from collections import defaultdict
from core.storage.operations import bulk_schema
from core.storage.operations.bulk_projection_writes import _write_projection_changes
from core.storage.operations.bulk_common import (
    BUCKETS,
    OWNED,
    BulkError,
    connect,
    table,
    guard,
    require_row,
)
from core.storage.operations.bulk_projection_summary import (
    _complete_rounds as _complete_rounds,
    _metric_delta as _metric_delta,
    _sync_legacy as _sync_legacy,
    update_batch_summary,
    update_round_summaries,
)

logger = logging.getLogger(__name__)


from core.storage.operations.bulk_projection_dispatch import project_pending as project_pending


def project_batch(batch_id: int, *, limit: int = 200) -> int:
    from core.bulk_operations.results import project_many, selected_run
    from core.storage.operations.diagnostic_reads import (
        apply_read_state,
        diagnostic_validity_sql,
        selected_diagnostic_source_cur,
    )

    bulk_schema.init()
    with connect() as conn, conn.cursor() as cur:
        guard(cur, batch_id)
        # 汇总使用 FOR NO KEY UPDATE，精确的目标行仍由下方 FOR UPDATE 串行化。
        controls = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Control))
            .where(_mapped.Control.batch_id == batch_id)
            .with_for_update(key_share=True),
        )
        orm_result = orm.execute(
            cur,
            select(Outbox.id, Outbox.target_round_id)
            .join(Target, Target.id == Outbox.target_round_id)
            .where(
                Target.batch_id == batch_id,
                Outbox.consumer_kind == "bulk_target",
                Outbox.processed_at.is_(None),
                Outbox.available_at <= func.now(),
            )
            .order_by(Outbox.id)
            .limit(max(1, min(200, limit))),
        )
        events = list(orm_result.fetchall())
        if not events:
            return 0
        target_ids = sorted({x["target_round_id"] for x in events})
        orm_result = orm.execute(
            cur,
            select(Target.round_id, Target.canonical_target_id).distinct().where(array_member(Target.id, target_ids)),
        )
        pairs = list(orm_result.fetchall())
        round_ids = sorted({x["round_id"] for x in pairs})
        root_ids = sorted({x["canonical_target_id"] for x in pairs})
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Round))
            .where(_mapped.any_values(_mapped.Round.id, round_ids))
            .order_by(_mapped.Round.id)
            .with_for_update(),
        )
        rounds = {x["id"]: dict(x) for x in _mapped_result.fetchall()}
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Root))
            .where(_mapped.any_values(_mapped.Root.id, root_ids))
            .order_by(_mapped.Root.id)
            .with_for_update(),
        )
        roots = {x["id"]: dict(x) for x in _mapped_result.fetchall()}
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Target))
            .where(_mapped.any_values(_mapped.Target.id, target_ids))
            .order_by(_mapped.Target.id)
            .with_for_update(),
        )
        targets = [dict(x) for x in _mapped_result.fetchall()]
        orm_result = orm.execute(
            cur,
            select(
                Link.target_round_id,
                Link.relation,
                Link.execution_generation.label("generation"),
                Run.id,
                Run.task_id,
                Run.status,
                Run.source_system,
                Run.started_at,
                Run.cancel_requested_at,
                Run.cancel_reason,
                Run.progress_stage,
                Run.error_code,
                Run.result_summary,
                func.jsonb_build_object(
                    "required_steps",
                    Run.data["required_steps"],
                    "configured_steps",
                    Run.data["configured_steps"],
                    "remote_intent",
                    Run.data["remote_intent"],
                    "force_refresh",
                    Run.data["force_refresh"],
                    "blocked",
                    Run.data["blocked"],
                ).label("data"),
            )
            .join(Run, Run.id == Link.run_id)
            .where(array_member(Link.target_round_id, target_ids), Link.relation.in_(OWNED))
            .order_by(Link.target_round_id, Link.execution_generation),
        )
        owned = defaultdict(list)
        for row in orm_result.fetchall():
            owned[row["target_round_id"]].append(dict(row))
        winners = [selected_run(candidates) for candidates in owned.values()]
        if winners:
            sources = selected_diagnostic_source_cur(
                cur, run_alias="r", source_systems={row["source_system"] for row in winners}
            )
            cur.execute(
                f"""SELECT r.id,r.diagnostic,r.diagnostic_revision,{diagnostic_validity_sql(run_alias="r", sources=sources)} AS diagnostic_check
                    FROM {table("operation_runs")} r WHERE r.id=ANY(%s)""",
                ([row["id"] for row in winners],),
            )
            diagnostics = {row["id"]: apply_read_state(dict(row)) for row in cur.fetchall()}
            for winner in winners:
                winner.update(diagnostics.get(winner["id"], {}))
        cur.execute(
            f"""SELECT DISTINCT l.target_round_id,d.id,d.status,d.dependency_type,d.child_status,d.child_result,
          d.payload->>'parent_run_id' AS parent_run_id
          FROM {table("operation_batch_run_links")} l JOIN {table("operation_tasks")} t ON t.id=l.task_id
          JOIN {table("operation_task_dependencies")} d ON d.parent_source_system=t.source_system AND (d.parent_source_id=t.source_id OR (d.parent_source_system='webui_runtime' AND d.parent_source_id=t.id::text))
          WHERE l.target_round_id=ANY(%s) AND l.relation=ANY(%s)
            AND (d.payload->>'parent_run_id' IS NULL OR d.payload->>'parent_run_id'=l.run_id_snapshot::text)""",
            (target_ids, list(OWNED)),
        )
        dependencies = defaultdict(list)
        for row in cur.fetchall():
            dependencies[row["target_round_id"]].append(dict(row))
        evidence = [
            dict(
                t,
                target_round_id=t["id"],
                operation_key=controls["action_key"],
                runs=owned[t["id"]],
                dependencies=dependencies[t["id"]],
                baseline=roots[t["canonical_target_id"]]["baseline"],
            )
            for t in targets
        ]
        projections = project_many(
            evidence, operation_key=controls["action_key"], schema_version=controls["result_version"]
        )
        if len(projections) != len(targets) or any(
            int(value.get("target_round_id") or 0) != target["id"]
            for target, value in zip(targets, projections)
        ):
            raise BulkError("adapter_contract_violation", "结果适配未返回完整且对应的固定目标", 500)
        batch_delta = defaultdict(int)
        round_delta = defaultdict(lambda: defaultdict(int))
        batch_metrics = defaultdict(int)
        round_metrics = defaultdict(lambda: defaultdict(int))
        changed = 0
        target_updates = []
        root_updates = []
        audit_events = []
        for target, projection in zip(targets, projections):
            if target["source_revision"] <= target["applied_revision"]:
                continue
            state = projection["state"]
            if state not in BUCKETS:
                raise BulkError("projection_state_invalid", "投影返回非法状态", 500)
            old = target["applied_contribution"]
            new = {state: 1}
            for bucket in BUCKETS:
                delta = int(new.get(bucket, 0)) - int(old.get(bucket, 0))
                round_delta[target["round_id"]][bucket] += delta
            root = roots[target["canonical_target_id"]]
            current = (root["latest_requested_round_id"] or controls["initial_round_id"]) == target[
                "round_id"
            ]
            if current:
                for bucket in BUCKETS:
                    batch_delta[bucket] += int(new.get(bucket, 0)) - int(
                        root["current_contribution"].get(bucket, 0)
                    )
            old_metrics = target["result"].get("_metrics") or {}
            new_metrics = projection.get("contribution", {}).get("dimensions", {})
            for key in set(old_metrics) | set(new_metrics):
                delta = int(new_metrics.get(key, 0)) - int(old_metrics.get(key, 0))
                round_metrics[target["round_id"]][key] += delta
                if current:
                    batch_metrics[key] += delta
            stored = dict(projection, _metrics=new_metrics)
            reason = (projection.get("reason") or {}).get("code")
            target_updates.append(
                {
                    "id": target["id"],
                    "outcome": state,
                    "result": stored,
                    "reason_code": reason,
                    "applied_contribution": new,
                }
            )
            if current:
                root_updates.append({"id": root["id"], "current_contribution": new})
            if (
                target["applied_revision"]
                and target["outcome"]
                in ("success", "partial_success", "failed", "not_executed", "cancelled", "attention_required")
                and (
                    target["outcome"] != state
                    or (target["result"].get("result") or {}) != (projection.get("result") or {})
                )
            ):
                roots_owned = [
                    item
                    for item in owned[target["id"]]
                    if item["relation"] in ("owned_root", "owned_continuation")
                ]
                if roots_owned:
                    source = max(roots_owned, key=lambda item: item["generation"])
                    identity = f"bulk.result_revised:{target['id']}:{target['source_revision']}"
                    audit_events.append(
                        {
                            "event_uuid": hashlib.sha256(identity.encode()).hexdigest(),
                            "task_id": source["task_id"],
                            "run_id": source["id"],
                            "source_id": identity,
                            "detail": {
                                "target_round_id": target["id"],
                                "old_revision": target["applied_revision"],
                                "new_revision": target["source_revision"],
                                "old_state": target["outcome"],
                                "new_state": state,
                                "reason_code": reason,
                            },
                        }
                    )
            changed += 1
        _write_projection_changes(cur, target_updates, root_updates, audit_events, target_ids)
        update_round_summaries(cur, rounds, round_delta, round_metrics)
        if changed:
            values = update_batch_summary(cur, batch_id, controls, batch_delta, batch_metrics)
        else:
            values = controls["counts"]
        _complete_rounds(cur, batch_id)
        _sync_legacy(cur, batch_id, values)
        return len(events)
