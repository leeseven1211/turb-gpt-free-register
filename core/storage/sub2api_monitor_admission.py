"""Sub2API 巡检的集合受理及提交中的锁定读取。"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import json
from sqlalchemy import any_, bindparam, column, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB, insert
from core.storage.orm.domain_commands import all_rows, columns, equal, execute
from core.storage.orm.domain_entities import Sub2apiRepair as Repair
from core.storage.orm.integration_entities import Sub2apiJob as Job, Sub2apiDisconnection as Deleted
from core.storage.orm.record_entities import AccountIdentity as Account, MODELS
from core.storage.orm.operation_entities import OperationRun

Credential = MODELS['codex_credentials']


from psycopg.rows import dict_row

from core.storage import postgres as pg, records, sub2api
from core.storage.operations import bulk_submission, common, schema
from core.storage.sub2api_repair_ownership import job_binding_matches, locked_credentials

_INTERACTIVE_ACTIVE = ("queued", "running", "cancelling", "settling", "stopping")
_CHUNK_SIZE = 500


def initialize():
    records.init()
    sub2api.init()
    schema.init_operation_schema()


def submission_transaction():
    """调用方可在同一连接提交补传、子任务和修复状态。"""
    return pg.connect(row_factory=dict_row)


def save_repairs(conn, backend, states):
    if not states:
        return
    with conn.cursor() as cur:
        existing = {row["account_id"]: dict(row["data"] or {}) for row in all_rows(conn,
            select(Repair.account_id, Repair.data).where(equal(Repair.backend, backend), Repair.account_id == any_(sorted(int(value) for value in states)))
            .order_by(Repair.account_id).with_for_update())}
        payload = []
        for account_id, state in states.items():
            fields = {key: value for key, value in state.items() if key in sub2api._REPAIR_FIELDS}
            data = existing.get(int(account_id), {})
            _, mapping = sub2api._repair_targets(data, fields.get("superseded_targets"))
            if "remote_account_ids" in fields:
                incoming = {**data, "remote_account_ids": fields["remote_account_ids"],
                            "superseded_targets": mapping}
                fields["remote_account_ids"], _ = sub2api._repair_targets(incoming)
            if mapping:
                fields["superseded_targets"] = mapping
            payload.append({"account_id": int(account_id), "data": fields})
        for offset in range(0, len(payload), _CHUNK_SIZE):
            chunk = json.loads(json.dumps(payload[offset:offset + _CHUNK_SIZE], ensure_ascii=False, default=str))
            source = func.jsonb_to_recordset(bindparam("payload", chunk, type_=JSONB)).table_valued(
                column("account_id", Repair.account_id.type), column("data", JSONB)).render_derived(name="s", with_types=True)
            statement = insert(Repair).from_select(("backend", "account_id", "data"), select(literal(backend), source.c.account_id, source.c.data))
            execute(conn, statement.on_conflict_do_update(index_elements=[Repair.backend, Repair.account_id],
                set_={"data": Repair.data.op("||")(statement.excluded.data), "updated_at": func.now()}))


def _update_jobs(conn, patches):
    if not patches:
        return
    fields = ("filename", "credential_id", "account_id", "email", "generation", "credential_scope", "status", "stage",
              "error_code", "error", "trigger", "dispatch_requested", "attempt_count", "dispatch_no",
              "task_id", "run_id", "next_attempt_at")
    for offset in range(0, len(patches), _CHUNK_SIZE):
        chunk = json.loads(json.dumps(patches[offset:offset + _CHUNK_SIZE], ensure_ascii=False, default=str))
        source = func.jsonb_to_recordset(bindparam("patches", chunk, type_=JSONB)).table_valued(
            *(column(name, getattr(Job, name).type) for name in ("id", *fields))).render_derived(name="s", with_types=True)
        execute(conn, update(Job).where(Job.id == source.c.id).values(
            **{name: source.c[name] for name in fields}, updated_at=func.now()))


def queue_sync_many(conn, backend, intents):
    """集合保存原凭证行、后端、目标和代际；保持同代际成功与取消的幂等性。"""
    if not intents:
        return
    by_credential = {int(item["credential_id"]): item for item in intents}
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(value,0)) "
                    "FROM unnest(%s::text[]) AS value ORDER BY value",
                    ([sub2api._table() + str(key) + backend for key in sorted(by_credential)],))
        scoped_ids = {item["credential_id"] for item in intents if "credential_scope" in item}
        current = locked_credentials(cur, scoped_ids) if scoped_ids else {}
        validated = []
        for item in intents:
            if "credential_scope" not in item:
                validated.append(item)
                continue
            credential = current.get(item["credential_id"])
            if (not credential or credential.get("archived") or not item["credential_scope"]
                    or not job_binding_matches(item, credential)):
                continue
            validated.append({**item, "filename": credential["filename"],
                              "generation": sub2api.credential_generation(credential["content"])})
        if not validated:
            return
        existing = all_rows(conn, select(*columns(Job)).where(equal(Job.backend, backend), or_(
            Job.credential_id == any_(list(by_credential)), Job.filename == any_([item["filename"] for item in validated])))
            .order_by(Job.id).with_for_update())
        deleted = defaultdict(set)
        for row in all_rows(conn, select(Deleted.credential_id, Deleted.remote_account_id).where(
                equal(Deleted.backend, backend), Deleted.credential_id == any_(list(by_credential)))):
            deleted[row["credential_id"]].add(row["remote_account_id"])
        patches, fresh = [], []
        now = datetime.now(timezone.utc)
        for item in validated:
            credential = current.get(item["credential_id"])
            candidates = [row for row in existing if row["credential_id"] == item["credential_id"]
                          or row["filename"] == item["filename"]]
            foreign = set()
            if credential:
                matching = [row for row in candidates if row["credential_id"] in (None, item["credential_id"])
                            and job_binding_matches(row, credential)]
                foreign = {row["target_key"] for row in candidates if row not in matching}
                candidates = matching
            for target in item["remote_account_ids"]:
                if target in deleted[item["credential_id"]] or target in foreign:
                    continue
                prior = next((row for row in candidates if row["target_key"] == target
                              or row["remote_account_id"] == target), None)
                if prior is None:
                    fresh.append({**item, "target": target})
                    continue
                row = dict(prior)
                row.update(filename=item["filename"], credential_id=item["credential_id"])
                if row["status"] in {"superseded", "disconnected"} or sub2api._cancelled_replacement(row):
                    patches.append(row)
                    continue
                if item.get("credential_scope") is not None:
                    row["credential_scope"] = item["credential_scope"]
                changed = row["generation"] != item["generation"]
                if changed or row["status"] == "linked":
                    row.update(generation=item["generation"], account_id=item["account_id"], email=item["email"],
                               status="pending", stage="pending", error_code=None, error=None,
                               trigger="sub2api_monitor", dispatch_requested=True,
                               attempt_count=0 if changed else row["attempt_count"],
                               task_id=None, run_id=None, next_attempt_at=now)
                elif item["account_id"] and not row["account_id"]:
                    row.update(account_id=item["account_id"], email=item["email"], stage="pending",
                               error_code=None, error=None, next_attempt_at=now)
                if row["status"] in {"pending", "blocked_backend"}:
                    row["dispatch_requested"] = True
                patches.append(row)
        _update_jobs(conn, patches)
        for offset in range(0, len(fresh), _CHUNK_SIZE):
            fields = ("filename", "target", "account_id", "credential_id", "email", "generation", "credential_scope")
            source = func.jsonb_to_recordset(bindparam("fresh", fresh[offset:offset + _CHUNK_SIZE], type_=JSONB)).table_valued(
                *(column(name, Job.target_key.type if name == "target" else getattr(Job, name).type) for name in fields)
            ).render_derived(name="s", with_types=True)
            execute(conn, insert(Job).from_select(
                ("filename", "backend", "target_key", "remote_account_id", "account_id", "credential_id", "email", "generation", "credential_scope", "trigger"),
                select(source.c.filename, literal(backend), source.c.target, source.c.target, source.c.account_id, source.c.credential_id,
                       source.c.email, source.c.generation, source.c.credential_scope, literal("sub2api_monitor"))))


def active_runs(conn, account_ids):
    if not account_ids:
        return {}
    rows = all_rows(conn, select(OperationRun.id, OperationRun.task_id, OperationRun.account_id, OperationRun.status).where(
        OperationRun.account_id == any_(list(account_ids)), OperationRun.resource_family == "openai_interactive", OperationRun.status == any_(list(_INTERACTIVE_ACTIVE)))
        .order_by(OperationRun.id), schema=common._schema_name())
    return {row["account_id"]: row for row in rows}


def locked_accounts(conn, account_ids):
    if not account_ids:
        return {}, set()
    with conn.cursor() as cur:
        existing = {row["id"] for row in all_rows(conn, select(Account.id).where(Account.id == any_(sorted(set(account_ids)))))}
        # 旧 Worker 收尾按 Run→账号→sync Job 取锁；持 Job 的生产者不得反向等待账号锁。
        cur.execute(f"SELECT * FROM {pg.qualified(records.ACCOUNTS.name)} WHERE id=ANY(%s) "
                    "ORDER BY id FOR UPDATE SKIP LOCKED", (sorted(set(account_ids)),))
        locked = {row["id"]: records.merge_row(records.ACCOUNTS, row) for row in cur.fetchall()}
        return locked, existing - set(locked)


def enqueue_due_many(backend, *, include_retries, conn=None, held_accounts=()):
    """补传生产者的本地准入集合化，远端返回仍由原 sub2api_sync handler 保存。"""
    if conn is None:
        initialize()
        with submission_transaction() as current:
            return enqueue_due_many(backend, include_retries=include_retries, conn=current)
    with conn.cursor() as cur:
        # 调用者可能已持有本轮补传 Job；全局收口不能等待其他扫描持有的 Job。
        cur.execute(f"WITH selected AS (SELECT id FROM {sub2api._table()} "
                    "WHERE backend<>%s AND status='pending' ORDER BY id FOR UPDATE SKIP LOCKED) "
                    f"UPDATE {sub2api._table()} j SET status='blocked_backend',stage='configuration',"
                    "error_code='sub2api_backend_changed',error='Sub2API 后端已变化，旧目标保留等待原后端',updated_at=now() "
                    "FROM selected s WHERE j.id=s.id", (backend,))
        cur.execute(f"WITH selected AS (SELECT j.id FROM {sub2api._table()} j "
                    f"JOIN {common._table('operation_runs')} r ON r.id=j.run_id "
                    "WHERE j.status=ANY(%s) AND r.status IN ('cancelled','stopped','terminated') "
                    "ORDER BY j.id FOR UPDATE OF j SKIP LOCKED) "
                    f"UPDATE {sub2api._table()} j SET status='cancelled',stage='cancelled',dispatch_requested=FALSE,"
                    "error_code='sub2api_sync_cancelled',error='用户已停止补传，可手动再次排队',updated_at=now() "
                    "FROM selected s WHERE j.id=s.id",
                    (list((*sub2api.ACTIVE, "pending", "blocked_backend")),))
        cur.execute(f"WITH selected AS (SELECT j.id FROM {sub2api._table()} j WHERE j.status=ANY(%s) AND NOT EXISTS "
                    f"(SELECT 1 FROM {common._table('operation_runs')} r WHERE r.id=j.run_id AND r.status=ANY(%s)) "
                    "ORDER BY j.id FOR UPDATE OF j SKIP LOCKED) "
                    f"UPDATE {sub2api._table()} j SET status='pending',stage='recovered',task_id=NULL,run_id=NULL,"
                    "dispatch_requested=TRUE,next_attempt_at=now(),updated_at=now() FROM selected s WHERE j.id=s.id",
                    (list(sub2api.ACTIVE), list((*sub2api.ACTIVE, "cancelled", "stopped", "terminated"))))
        cur.execute(f"SELECT j.* FROM {sub2api._table()} j "
                    "WHERE j.backend=%s AND j.status IN ('pending','blocked_backend') "
                    f"AND (j.trigger='manual' OR NOT {sub2api.associations.deleted_job_sql('j')}) "
                    "AND (j.dispatch_requested OR %s) AND j.next_attempt_at<=now() "
                    f"AND NOT EXISTS (SELECT 1 FROM {common._table('operation_runs')} r "
                    "WHERE r.id=j.run_id AND r.status IN ('cancelled','stopped','terminated')) "
                    "ORDER BY j.next_attempt_at,j.id FOR UPDATE OF j SKIP LOCKED LIMIT 100",
                    (backend, bool(include_retries)))
        rows = [dict(row) for row in cur.fetchall()]
        if not rows:
            return {"queued": 0, "pending": 0}
        owners = [row["account_id"] for row in rows if row["account_id"]]
        accounts, unavailable = locked_accounts(conn, owners)
        active = active_runs(conn, owners)
        taken = set(active) | set(held_accounts)
        credentials = [records.merge_row(records.CODEX_CREDENTIALS, row) for row in all_rows(conn, select(*columns(Credential)).where(or_(
            Credential.id == any_([row["credential_id"] for row in rows if row["credential_id"]]), Credential.filename == any_([row["filename"] for row in rows]))))]
        by_id = {row["id"]: row for row in credentials}
        by_name = {row["filename"]: row for row in credentials}
        specs, accepted, patches = [], [], []
        for row in rows:
            credential = by_id.get(row["credential_id"]) if row["credential_id"] else by_name.get(row["filename"])
            blocked, code, message = None, None, None
            if not row["account_id"]:
                code, message = "sub2api_local_account_missing", "本地账号暂不存在，等待账号恢复后继续补传"
                row["stage"] = "waiting_account"
            elif row["account_id"] in unavailable:
                code, message = "sub2api_account_busy", "账号正在收口，稍后补传"
            elif not credential or not isinstance(credential.get("content"), dict):
                blocked, code, message = "blocked_missing_credential", "sub2api_credential_missing", "本地凭证已不存在"
            elif credential.get("archived"):
                blocked, code, message = "blocked_archived", "sub2api_target_archived", "凭证已归档，已停止补传"
            elif (str(credential["content"].get("email") or "").casefold() != str(row["email"]).casefold()
                  or ((row.get("credential_scope") is not None or not row.get("credential_id") or row.get("remote_account_id"))
                      and not job_binding_matches(row, credential))):
                blocked, code, message = "blocked_credential_identity", "sub2api_credential_identity_mismatch", "本地凭证身份已变化"
            elif common._account_is_deactivated(accounts.get(row["account_id"])):
                code, message = "account_deactivated", "账号已废号，禁止创建任务"
            elif row["account_id"] in taken:
                code, message = "sub2api_account_busy", "账号已有操作，稍后补传"
            if code:
                row.update(error_code=code, error=message)
                if blocked:
                    row.update(status=blocked, stage="blocked", dispatch_requested=False)
                elif row["account_id"]:
                    row["stage"] = "waiting_lease"
                patches.append(row)
                continue
            taken.add(row["account_id"])
            generation = sub2api.credential_generation(credential["content"])
            key = f"sub2api:{row['id']}:{generation}:{row['dispatch_no'] + 1}"
            specs.append({"task_type": "sub2api_sync", "account_id": row["account_id"], "email": row["email"],
                          "trigger": row["trigger"], "source_id": key, "idempotency_key": key,
                          "resource_family": "openai_interactive", "data": {"sync_job_id": row["id"], "generation": generation}})
            accepted.append((row, credential, generation))
        receipts = bulk_submission.create_specs(specs, conn=conn)
        for (row, credential, generation), result in zip(accepted, receipts, strict=True):
            row.update(status="queued", stage="queued", task_id=result["task_id"], run_id=result["run_id"],
                       filename=credential["filename"], credential_id=credential["id"],
                       attempt_count=0 if row["generation"] != generation else row["attempt_count"],
                       generation=generation, dispatch_requested=False, dispatch_no=row["dispatch_no"] + 1)
            patches.append(row)
        _update_jobs(conn, patches)
        return {"queued": len(receipts), "pending": len(rows) - len(receipts)}
