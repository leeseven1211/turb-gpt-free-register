"""批量目标准备、展开与回执持久化。"""
from __future__ import annotations


def prepare_targets(batch_id: int, *, limit: int = 100) -> list[dict]:
    from core.storage.operations import bulk_runtime as runtime

    runtime.bulk_schema.init()
    with runtime.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""SELECT tr.*,tr.id AS target_round_id,m.target_id,m.target_id AS account_id,
          m.display_snapshot,m.baseline,m.source_run_id_snapshot,source.task_id AS source_task_id,
          root.ordinal AS root_ordinal
          FROM {runtime.table("operation_batch_target_rounds")} tr
          JOIN {runtime.table("operation_batch_rounds")} r ON r.id=tr.round_id
          JOIN {runtime.table("operation_batch_controls")} c ON c.batch_id=tr.batch_id
          JOIN {runtime.table("operation_selection_targets")} m ON m.id=tr.member_target_id
          JOIN {runtime.table("operation_selection_targets")} root ON root.id=tr.canonical_target_id
          LEFT JOIN {runtime.table("operation_runs")} source ON source.id=m.source_run_id_snapshot
          WHERE tr.batch_id=%s AND tr.admission_state IN ('pending_submit','waiting_account')
            AND tr.chain_state='not_started' AND tr.next_prepare_at<=now() AND r.control_action='none' AND NOT c.is_paused
          ORDER BY tr.next_prepare_at,tr.id LIMIT %s""",
            (batch_id, max(1, min(1000, limit))),
        )
        return [dict(x) for x in cur.fetchall()]


def submit_targets(target_round_ids, submitter) -> list[dict]:
    from core.storage.operations import bulk_runtime as runtime

    ids = sorted(set(int(x) for x in target_round_ids))
    if not ids:
        return []
    runtime.bulk_schema.init()
    with runtime.connect() as conn, conn.cursor() as cur:
        # 只协调新批量根任务的准备窗口；不参与原业务准入或注册调度。
        cur.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"bulk_submit_window:{runtime.store._schema_name()}",)
        )
        cur.execute(f"SELECT DISTINCT batch_id FROM {runtime.table('operation_batch_target_rounds')} WHERE id=ANY(%s)", (ids,))
        batches = [x["batch_id"] for x in cur.fetchall()]
        if len(batches) != 1:
            raise runtime.BulkError("mixed_submission_batch", "一个提交事务只能处理一个批次", 422)
        context = runtime.require_row(
            cur, f"SELECT * FROM {runtime.table('operation_batch_controls')} WHERE batch_id=%s FOR SHARE", (batches[0],)
        )
        if context["is_paused"]:
            return []
        capacity = runtime._submission_capacity(cur, context["batch_id"], context["desired_workers"])
        cur.execute(
            f"""SELECT tr.*,tr.id AS target_round_id,m.target_id,m.target_id AS account_id,m.baseline,
          m.display_snapshot,m.source_run_id_snapshot,source.task_id AS source_task_id,r.control_action
          FROM {runtime.table("operation_batch_target_rounds")} tr JOIN {runtime.table("operation_batch_rounds")} r ON r.id=tr.round_id
          JOIN {runtime.table("operation_selection_targets")} m ON m.id=tr.member_target_id
          LEFT JOIN {runtime.table("operation_runs")} source ON source.id=m.source_run_id_snapshot
          WHERE tr.id=ANY(%s) ORDER BY tr.id FOR UPDATE OF tr""",
            (ids,),
        )
        candidates = [dict(x) for x in cur.fetchall()]
        eligible = [
            x
            for x in candidates
            if x["admission_state"] in ("pending_submit", "waiting_account") and x["control_action"] == "none"
        ]
        if not eligible:
            return []
        cur.execute(
            f"""SELECT DISTINCT current.id FROM {runtime.table("operation_batch_target_rounds")} current
          JOIN {runtime.table("operation_batch_rounds")} own_round ON own_round.id=current.round_id
          JOIN {runtime.table("operation_batch_rounds")} earlier ON earlier.batch_id=current.batch_id AND earlier.round_no<own_round.round_no
          JOIN {runtime.table("operation_selection_targets")} member ON member.selection_id=earlier.member_selection_id
            AND COALESCE(member.canonical_target_id,member.id)=current.canonical_target_id
          LEFT JOIN {runtime.table("operation_batch_target_rounds")} old ON old.round_id=earlier.id AND old.canonical_target_id=current.canonical_target_id
          WHERE current.id=ANY(%s) AND ((old.id IS NULL AND earlier.unmaterialized_bucket<>'cancelled')
            OR (old.id IS NOT NULL AND old.chain_state<>'closed'))""",
            ([x["id"] for x in eligible],),
        )
        blocked = {x["id"] for x in cur.fetchall()}
        ready = [x for x in eligible if x["id"] not in blocked][:capacity]
        blocked_receipts = [
            {"target_round_id": x["id"], "disposition": "waiting_account", "reason_code": "earlier_round_pending"}
            for x in eligible
            if x["id"] in blocked
        ]
        receipts = []
        if ready:
            cur.execute(
                f"SELECT id FROM {runtime.records._qualified(runtime.records.ACCOUNTS)} WHERE id=ANY(%s) ORDER BY id FOR UPDATE",
                (sorted({x["account_id"] for x in ready}),),
            )
            cur.fetchall()
            context["operation_key"] = context["action_key"]
            from core.storage.operations.bulk_execution_work import execution_scope
            with execution_scope(conn) as work:
                receipts = list(submitter(work, ready, context))
            expected = {x["id"]: x for x in ready}
            if {int(x["target_round_id"]) for x in receipts} != set(expected) or len(receipts) != len(expected):
                raise runtime.BulkError("invalid_submission_receipts", "领域提交未为每个固定目标返回唯一回执", 500)
        receipts.extend(blocked_receipts)
        valid = {"created", "idempotent_owned", "waiting_account", "not_executed"}
        if any(item.get("disposition") not in valid for item in receipts):
            raise runtime.BulkError("invalid_submission_receipts", "不支持的领域提交回执", 500)
        runtime._save_receipts(cur, receipts, context)
        return receipts


def _submission_capacity(cur, batch_id: int, desired_workers: int) -> int:
    """在新批量窗口锁内重检；多进程不能各自读到相同空位后过量展开。"""
    from core.storage.operations import bulk_runtime as runtime

    cur.execute(
        f"""SELECT count(*) AS total,count(*) FILTER(WHERE tr.batch_id=%s) AS own_count
      FROM {runtime.table("operation_batch_run_links")} l JOIN {runtime.table("operation_runs")} r ON r.id=l.run_id
      JOIN {runtime.table("operation_batch_target_rounds")} tr ON tr.id=l.target_round_id
      WHERE l.relation=ANY(%s) AND r.status=ANY(%s)""",
        (batch_id, list(runtime.OWNED), list(runtime.ACTIVE_RUNS)),
    )
    usage = cur.fetchone()
    return min(max(0, min(128, max(8, desired_workers * 2)) - usage["own_count"]), max(0, 384 - usage["total"]))


def _save_receipts(cur, receipts: list[dict], context: dict) -> None:
    """一次集合保存链接、准入事实和outbox，正常块SQL次数不随目标数增长。"""
    from core.storage.operations import bulk_runtime as runtime

    body = runtime.dumps(receipts)
    record = "jsonb_to_recordset(%s::jsonb) AS x(target_round_id bigint,disposition text,task_id bigint,run_id bigint,step_key text,relation text,reason_code text,blocker_run_id bigint)"
    cur.execute(
        f"""SELECT 1 FROM {record} JOIN {runtime.table("operation_batch_run_links")} l ON l.run_id_snapshot=x.run_id
      WHERE x.disposition IN ('created','idempotent_owned') AND l.relation=ANY(%s)
        AND l.target_round_id<>x.target_round_id LIMIT 1""",
        (body, list(runtime.OWNED)),
    )
    if cur.fetchone():
        raise runtime.BulkError("managed_ownership_conflict", "复用执行属于其他轮次，禁止接管", 500)
    cur.execute(
        f"""INSERT INTO {runtime.table("operation_batch_run_links")}
      (target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation)
      SELECT x.target_round_id,x.task_id,x.run_id,x.task_id,x.run_id,COALESCE(x.step_key,%s),
        tr.next_execution_generation,COALESCE(x.relation,'owned_root')
      FROM {record} JOIN {runtime.table("operation_batch_target_rounds")} tr ON tr.id=x.target_round_id
      WHERE x.disposition IN ('created','idempotent_owned')
        AND NOT EXISTS(SELECT 1 FROM {runtime.table("operation_batch_run_links")} l WHERE l.run_id_snapshot=x.run_id AND l.relation=ANY(%s))""",
        (context["action_key"], body, list(runtime.OWNED)),
    )
    cur.execute(
        f"""UPDATE {runtime.table("operation_runs")} r SET batch_id=%s FROM {record}
      WHERE r.id=x.run_id AND x.disposition IN ('created','idempotent_owned')""",
        (context["batch_id"], body),
    )
    cur.execute(
        f"""UPDATE {runtime.table("operation_tasks")} t SET batch_id=%s FROM {record}
      WHERE t.id=x.task_id AND x.disposition IN ('created','idempotent_owned')""",
        (context["batch_id"], body),
    )
    cur.execute(
        f"""WITH incoming AS MATERIALIZED (
      SELECT x.*,ROW(tr.admission_state,tr.reason_code,tr.blocker_run_id_snapshot) IS DISTINCT FROM
        ROW(CASE WHEN x.disposition IN ('created','idempotent_owned') THEN 'submitted' ELSE x.disposition END,
            x.reason_code,x.blocker_run_id) AS fact_changed
      FROM {record} JOIN {runtime.table("operation_batch_target_rounds")} tr ON tr.id=x.target_round_id
    ), changed AS (
      UPDATE {runtime.table("operation_batch_target_rounds")} tr SET
        admission_state=CASE WHEN x.disposition IN ('created','idempotent_owned') THEN 'submitted' ELSE x.disposition END,
        reason_code=x.reason_code,blocker_run_id_snapshot=x.blocker_run_id,
        next_prepare_at=CASE WHEN x.disposition='waiting_account' THEN
          now()+(CASE WHEN tr.prepare_attempts=0 THEN 2 WHEN tr.prepare_attempts=1 THEN 5
                     WHEN tr.prepare_attempts=2 THEN 10 ELSE 30 END
                 + (tr.id %% 5)*0.1)*interval '1 second' ELSE now() END,
        prepare_attempts=CASE WHEN x.disposition='waiting_account' THEN LEAST(tr.prepare_attempts+1,1000) ELSE 0 END,
        owner_id=NULL,lease_until=NULL,
        chain_state=CASE WHEN x.disposition='not_executed' THEN 'closed' ELSE tr.chain_state END,
        chain_closed_at=CASE WHEN x.disposition='not_executed' THEN now() ELSE tr.chain_closed_at END,
        next_execution_generation=CASE WHEN x.disposition IN ('created','idempotent_owned') THEN
          (SELECT COALESCE(max(l.execution_generation),0)+1 FROM {runtime.table("operation_batch_run_links")} l WHERE l.target_round_id=tr.id)
          ELSE tr.next_execution_generation END,
        source_revision=source_revision+CASE WHEN x.fact_changed THEN 1 ELSE 0 END
      FROM incoming x WHERE tr.id=x.target_round_id RETURNING tr.id,tr.source_revision,x.fact_changed)
      INSERT INTO {runtime.table("operation_projection_outbox")}
        (event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind)
      SELECT 'bulk_target:target_round:'||id||':'||source_revision||':submitted','bulk_target',id,'target_round',id,source_revision,'submitted'
      FROM changed WHERE fact_changed ON CONFLICT(event_key) DO NOTHING""",
        (body,),
    )


def process_batch(batch_id: int, submitter, *, limit: int = 100) -> dict:
    from core.storage.operations import bulk_runtime as runtime

    runtime.bulk_schema.init()
    # 仅此独立短事务touch公平游标；不能在target持锁事务升级controls SHARE锁。
    with runtime.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {runtime.table('operation_batch_controls')} SET last_expand_at=clock_timestamp() WHERE batch_id=%s",
            (batch_id,),
        )
    materialized = runtime.materialize_targets(batch_id, limit=limit)
    with runtime.connect() as conn, conn.cursor() as cur:
        controls = runtime.require_row(
            cur, f"SELECT desired_workers FROM {runtime.table('operation_batch_controls')} WHERE batch_id=%s", (batch_id,)
        )
        cur.execute(
            f"""SELECT count(*) AS total,count(*) FILTER(WHERE tr.batch_id=%s) AS own_count
          FROM {runtime.table("operation_batch_run_links")} l JOIN {runtime.table("operation_runs")} r ON r.id=l.run_id
          JOIN {runtime.table("operation_batch_target_rounds")} tr ON tr.id=l.target_round_id
          WHERE l.relation=ANY(%s) AND r.status=ANY(%s)""",
            (batch_id, list(runtime.OWNED), list(runtime.ACTIVE_RUNS)),
        )
        usage = cur.fetchone()
    capacity = min(
        max(0, min(128, max(8, controls["desired_workers"] * 2)) - usage["own_count"]),
        max(0, 384 - usage["total"]),
        max(1, min(100, limit)),
    )
    targets = runtime.prepare_targets(batch_id, limit=capacity) if capacity else []
    receipts = runtime.submit_targets([x["id"] for x in targets], submitter) if targets else []
    return {
        "materialized": len(materialized),
        "submitted": sum(x["disposition"] in ("created", "idempotent_owned") for x in receipts),
        "waiting": sum(x["disposition"] == "waiting_account" for x in receipts),
        "not_executed": sum(x["disposition"] == "not_executed" for x in receipts),
    }
