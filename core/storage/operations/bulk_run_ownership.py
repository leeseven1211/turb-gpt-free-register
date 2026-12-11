"""受管 Run 延续归属、账号链状态与持久投影通知。"""
from __future__ import annotations


def record_managed_change(conn, target_round_id: int, *, event_kind: str = "fact_changed") -> int:
    """调用方必须已持target锁；与业务事实同事务追加持久投影事件。"""
    from core.storage.operations import bulk_runtime as runtime

    with conn.cursor() as cur:
        target = runtime.require_row(
            cur, f"SELECT * FROM {runtime.table('operation_batch_target_rounds')} WHERE id=%s FOR UPDATE", (target_round_id,)
        )
        cur.execute(
            f"""SELECT r.id,r.status,r.started_at,r.result_summary,l.relation,l.execution_generation
          FROM {runtime.table("operation_batch_run_links")} l
          JOIN {runtime.table("operation_runs")} r ON r.id=l.run_id WHERE l.target_round_id=%s AND l.relation=ANY(%s)""",
            (target_round_id, list(runtime.OWNED)),
        )
        runs = list(cur.fetchall())
        started = target["chain_started_at"] is not None or any(
            x["started_at"] is not None or x["status"] in ("running", "waiting", "cancelling", "settling", "stopping")
            for x in runs
        )
        active = any(x["status"] in runtime.ACTIVE_RUNS for x in runs)
        cur.execute(
            f"""SELECT d.status,d.payload->>'parent_run_id' AS parent_run_id FROM {runtime.table("operation_task_dependencies")} d
          JOIN {runtime.table("operation_tasks")} task ON task.source_system=d.parent_source_system AND (task.source_id=d.parent_source_id OR (d.parent_source_system='webui_runtime' AND task.id::text=d.parent_source_id))
          JOIN {runtime.table("operation_batch_run_links")} l ON l.task_id=task.id AND l.target_round_id=%s
          WHERE (d.payload->>'parent_run_id' IS NULL OR d.payload->>'parent_run_id'=l.run_id_snapshot::text)""",
            (target_round_id,),
        )
        dependency_rows = list(cur.fetchall())
        dependencies = any(item["status"] in ("waiting", "ready", "running") for item in dependency_rows)
        roots = [item for item in runs if item["relation"] in ("owned_root", "owned_continuation")]
        latest = max(roots, key=lambda item: item["execution_generation"]) if roots else None
        if latest and (latest.get("result_summary") or {}).get("awaiting_steps"):
            # 父Run先落partial、再登记handoff，崩溃或快速子任务不得提前关闭账号链。
            completed = any(
                item["status"] == "completed" and item["parent_run_id"] == str(latest["id"]) for item in dependency_rows
            )
            dependencies = dependencies or not completed
        closed = (bool(runs) and not active and not dependencies) or target["admission_state"] in (
            "not_executed",
            "cancelled",
        )
        state = "closed" if closed else "started" if started else target["chain_state"]
        cur.execute(
            f"""UPDATE {runtime.table("operation_batch_target_rounds")}
          SET source_revision=source_revision+1,chain_state=%s,
            chain_started_at=CASE WHEN %s THEN COALESCE(chain_started_at,now()) ELSE chain_started_at END,
            chain_closed_at=CASE WHEN %s THEN COALESCE(chain_closed_at,now()) ELSE NULL END
          WHERE id=%s RETURNING source_revision""",
            (state, started, closed, target_round_id),
        )
        revision = int(cur.fetchone()["source_revision"])
        cur.execute(
            f"""INSERT INTO {runtime.table("operation_projection_outbox")}
          (event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind)
          VALUES (%s,'bulk_target',%s,'target_round',%s,%s,%s) ON CONFLICT(event_key) DO NOTHING""",
            (
                f"bulk_target:target_round:{target_round_id}:{revision}:{event_kind}",
                target_round_id,
                target_round_id,
                revision,
                event_kind,
            ),
        )
        return revision


def record_managed_changes_many(conn, target_round_ids, *, event_kind: str = "fact_changed") -> dict[int, int]:
    """调用方先持 controls/target 锁；集合写入同一事务的链事实及持久通知。"""
    from core.storage.operations import bulk_runtime as runtime

    ids = sorted({int(value) for value in target_round_ids})
    if not ids:
        return {}
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {runtime.table('operation_batch_target_rounds')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE",
            (ids,),
        )
        targets = list(cur.fetchall())
        if len(targets) != len(ids):
            raise runtime.BulkError("managed_target_missing", "批量目标不存在", 404)
        cur.execute(
            f"""SELECT l.target_round_id,r.id,r.status,r.started_at,r.result_summary,l.relation,l.execution_generation
            FROM {runtime.table('operation_batch_run_links')} l JOIN {runtime.table('operation_runs')} r ON r.id=l.run_id
            WHERE l.target_round_id=ANY(%s) AND l.relation=ANY(%s)""",
            (ids, list(runtime.OWNED)),
        )
        owned = runtime.defaultdict(list)
        for row in cur.fetchall():
            owned[row["target_round_id"]].append(row)
        cur.execute(
            f"""SELECT l.target_round_id,d.status,d.payload->>'parent_run_id' AS parent_run_id
            FROM {runtime.table('operation_task_dependencies')} d
            JOIN {runtime.table('operation_tasks')} task ON task.source_system=d.parent_source_system
              AND (task.source_id=d.parent_source_id
                   OR (d.parent_source_system='webui_runtime' AND task.id::text=d.parent_source_id))
            JOIN {runtime.table('operation_batch_run_links')} l ON l.task_id=task.id AND l.target_round_id=ANY(%s)
            WHERE d.payload->>'parent_run_id' IS NULL OR d.payload->>'parent_run_id'=l.run_id_snapshot::text""",
            (ids,),
        )
        dependencies = runtime.defaultdict(list)
        for row in cur.fetchall():
            dependencies[row["target_round_id"]].append(row)
        changes = []
        for target in targets:
            runs = owned[target["id"]]
            started = target["chain_started_at"] is not None or any(
                row["started_at"] is not None
                or row["status"] in ("running", "waiting", "cancelling", "settling", "stopping")
                for row in runs
            )
            active = any(row["status"] in runtime.ACTIVE_RUNS for row in runs)
            dependency_rows = dependencies[target["id"]]
            pending = any(row["status"] in ("waiting", "ready", "running") for row in dependency_rows)
            roots = [row for row in runs if row["relation"] in ("owned_root", "owned_continuation")]
            latest = max(roots, key=lambda row: row["execution_generation"]) if roots else None
            if latest and (latest.get("result_summary") or {}).get("awaiting_steps"):
                # 与单项钩子一致：只认当前父Run对应的完成依赖，不提前关闭partial链。
                pending = pending or not any(
                    row["status"] == "completed" and row["parent_run_id"] == str(latest["id"])
                    for row in dependency_rows
                )
            closed = (bool(runs) and not active and not pending) or target["admission_state"] in (
                "not_executed", "cancelled",
            )
            changes.append({"id": target["id"], "started": started, "closed": closed,
                "state": "closed" if closed else "started" if started else target["chain_state"]})
        cur.execute(
            f"""WITH changed AS (
                UPDATE {runtime.table('operation_batch_target_rounds')} target SET
                    source_revision=target.source_revision+1,chain_state=item.state,
                    chain_started_at=CASE WHEN item.started
                        THEN COALESCE(target.chain_started_at,now()) ELSE target.chain_started_at END,
                    chain_closed_at=CASE WHEN item.closed
                        THEN COALESCE(target.chain_closed_at,now()) ELSE NULL END
                FROM jsonb_to_recordset(%s::jsonb) AS item(id bigint,state text,started boolean,closed boolean)
                WHERE target.id=item.id RETURNING target.id,target.source_revision
            ), events AS (
                INSERT INTO {runtime.table('operation_projection_outbox')}
                    (event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind)
                SELECT 'bulk_target:target_round:'||id||':'||source_revision||':'||%s,
                    'bulk_target',id,'target_round',id,source_revision,%s FROM changed
                ON CONFLICT(event_key) DO NOTHING
            ) SELECT id,source_revision FROM changed""",
            (runtime.dumps(changes), event_kind, event_kind),
        )
        return {row["id"]: row["source_revision"] for row in cur.fetchall()}


def inherit_managed_run(
    conn,
    run_id: int,
    *,
    source_run_id: int | None = None,
    parent_task_id: int | None = None,
    step_key: str | None = None,
) -> dict | None:
    from core.storage.operations import bulk_runtime as runtime

    if not runtime._enabled():
        return None
    with conn.cursor() as cur:
        if source_run_id is None:
            # 只有来源Task仍只有一个活动归属时才接受；绝不按邮箱或时间猜测。
            cur.execute(
                f"""SELECT l.run_id FROM {runtime.table("operation_batch_run_links")} l
              JOIN {runtime.table("operation_batch_target_rounds")} t ON t.id=l.target_round_id
              WHERE l.task_id=%s AND l.relation=ANY(%s) AND t.chain_state<>'closed'
              ORDER BY l.execution_generation DESC LIMIT 2""",
                (parent_task_id, list(runtime.OWNED)),
            )
            refs = list(cur.fetchall())
            if not refs:
                return None
            source_run_id = refs[0]["run_id"]
        target = runtime.lock_managed_target(conn, source_run_id)
        if not target:
            return None
        cur.execute(f"SELECT task_id FROM {runtime.table('operation_runs')} WHERE id=%s", (run_id,))
        run = cur.fetchone()
        if not run:
            raise runtime.BulkError("managed_run_missing", "新执行不存在", 500)
        cur.execute(
            f"""SELECT * FROM {runtime.table("operation_batch_run_links")} WHERE run_id=%s AND relation=ANY(%s)""",
            (run_id, list(runtime.OWNED)),
        )
        existing = cur.fetchone()
        if existing:
            if existing["target_round_id"] != target["id"]:
                raise runtime.BulkError("managed_ownership_conflict", "执行已属于其他目标", 500)
            return dict(existing)
        if target["chain_state"] == "closed":
            raise runtime.BulkError("bulk_chain_closed", "已关闭账号链不能追加自动执行")
        generation = target["next_execution_generation"]
        relation = "owned_child" if parent_task_id else "owned_continuation"
        cur.execute(
            f"""INSERT INTO {runtime.table("operation_batch_run_links")}
          (target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation)
          VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                target["id"],
                run["task_id"],
                run_id,
                run["task_id"],
                run_id,
                step_key or "continuation",
                generation,
                relation,
            ),
        )
        result = dict(cur.fetchone())
        cur.execute(
            f"UPDATE {runtime.table('operation_batch_target_rounds')} SET next_execution_generation=next_execution_generation+1 WHERE id=%s",
            (target["id"],),
        )
        cur.execute(f"UPDATE {runtime.table('operation_runs')} SET batch_id=%s WHERE id=%s", (target["batch_id"], run_id))
        runtime.record_managed_change(conn, target["id"])
        return result
