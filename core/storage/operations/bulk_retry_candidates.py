"""原生批量重跑的父上下文预锁、候选校验和待写入 Run 数据。"""
from __future__ import annotations

import uuid

from core.operations import run_log
from core.storage import records
from core.storage.operations import common


class _ParentChanged(Exception):
    """父 Task 代次在取得锁前变化，必须释放本波锁后重读。"""


def _mapping(value) -> dict:
    decoded = common._decode(value)
    return dict(decoded) if isinstance(decoded, dict) else {}


def _rejected(task_id: int, message: str, **extra) -> dict:
    return {"accepted": False, "busy": False, "task_id": task_id, "error": message, **extra}


def prelock_selected_parents(
    conn, specs: list[dict], *, chunk_size: int, additional_parent_task_ids=(),
) -> dict[int, int]:
    """先锁需要收口的父上下文，避免持账号/子 Task 再反向等待父 Run。"""
    ids = sorted(int(spec["task_id"]) for spec in specs)
    additional = {int(value) for value in additional_parent_task_ids}
    observed = {}
    with conn.cursor() as cur:
        for offset in range(0, len(ids), chunk_size):
            cur.execute(f"""SELECT t.id,t.task_type,t.parent_task_id,t.last_run_id,t.source_system,t.batch_id,t.data,
                    r.data AS run_data
                FROM {common._table('operation_tasks')} t
                LEFT JOIN {common._table('operation_runs')} r ON r.id=t.last_run_id
                WHERE t.id=ANY(%s) ORDER BY t.id""", (ids[offset:offset + chunk_size],))
            observed.update({int(row["id"]): dict(row) for row in cur.fetchall()})
        parent_ids = sorted(additional | {
            int(row["parent_task_id"]) for row in observed.values() if row["parent_task_id"]})
        password_ids = sorted(str(row["id"]) for row in observed.values() if row["task_type"] == "password_setup")
        if not parent_ids and not password_ids:
            return {}
        parents = {}
        for offset in range(0, max(len(parent_ids), len(password_ids)), chunk_size):
            cur.execute(f"""SELECT t.id,t.task_type,t.parent_task_id,t.last_run_id,t.source_system,t.batch_id,t.data,
                    r.data AS run_data
                FROM {common._table('operation_tasks')} t
                LEFT JOIN {common._table('operation_runs')} r ON r.id=t.last_run_id
                WHERE t.id=ANY(%s) OR (t.task_type='registration_resume' AND r.data ? 'completion_handoff'
                    AND r.data->'completion_handoff'->>'task_id'=ANY(%s))
                ORDER BY t.id""", (parent_ids[offset:offset + chunk_size],
                                   password_ids[offset:offset + chunk_size]))
            parents.update({int(row["id"]): dict(row) for row in cur.fetchall()})
        if not parents:
            return {}
        registrations = [row for task_id, row in parents.items()
            if task_id in additional
            or (row["task_type"] == "registration_resume" and _mapping(row.get("run_data")).get("completion_handoff"))
            or (row["source_system"] == "registration_chains" and any(
                int(child.get("parent_task_id") or 0) == task_id
                and _mapping(child.get("data")).get("registration_completion") is True
                for child in observed.values()))]
        batches = sorted({int(row["batch_id"]) for row in registrations if row["batch_id"]})
        if batches:
            cur.execute(f"""INSERT INTO {common._table('operation_projection_queue')}
                    (batch_id,reason,source_system,source_id,status,requested_at,available_at)
                SELECT id,'registration_completion','registration_completion','','queued',now(),now()
                FROM unnest(%s::bigint[]) AS batch(id) ORDER BY id
                ON CONFLICT(batch_id) DO NOTHING""", (batches,))
            cur.execute(f"SELECT id FROM {common._table('operation_projection_queue')} WHERE batch_id=ANY(%s) ORDER BY batch_id FOR UPDATE",
                        (batches,))
            cur.fetchall()
            cur.execute("SELECT pg_advisory_xact_lock(id) FROM unnest(%s::bigint[]) AS batch(id) ORDER BY id",
                        (batches,))
            cur.fetchall()
            cur.execute(f"SELECT id FROM {common._table('operation_batches')} WHERE id=ANY(%s) ORDER BY id FOR NO KEY UPDATE",
                        (batches,))
            cur.fetchall()
        expected = {task_id: int(row.get("last_run_id") or 0) for task_id, row in parents.items()}
        run_ids = sorted({value for value in expected.values() if value})
        if run_ids:
            cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE",
                        (run_ids,))
            cur.fetchall()
        # 不等待旧单项 retry 的 Task→account 锁；冲突整波回滚重读。
        cur.execute(f"SELECT id,last_run_id FROM {common._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED",
                    (sorted(parents),))
        locked = {int(row["id"]): int(row.get("last_run_id") or 0) for row in cur.fetchall()}
        if locked != expected:
            raise _ParentChanged()
        return expected


def _prepare_chunk(
    conn, specs: list[dict], *, selected_parents: dict[int, int], group_results: dict | None = None,
) -> dict:
    ids = sorted(int(spec["task_id"]) for spec in specs)
    output = {}
    with conn.cursor() as cur:
        cur.execute(f"SELECT id,account_id FROM {common._table('operation_tasks')} WHERE id=ANY(%s)", (ids,))
        identities = {int(row["id"]): row for row in cur.fetchall()}
        account_ids = sorted({int(row["account_id"]) for row in identities.values() if row["account_id"]})
        accounts = {}
        busy_accounts = set()
        if account_ids:
            cur.execute(f"""WITH locked AS MATERIALIZED (
                    SELECT * FROM {records._qualified(records.ACCOUNTS)}
                    WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED
                ) SELECT account.id AS existing_account_id,locked.*
                FROM {records._qualified(records.ACCOUNTS)} account
                LEFT JOIN locked ON locked.id=account.id WHERE account.id=ANY(%s) ORDER BY account.id""",
                (account_ids, account_ids))
            for row in cur.fetchall():
                account_id = int(row["existing_account_id"])
                if row["id"] is None:
                    busy_accounts.add(account_id)
                else:
                    accounts[account_id] = records.merge_row(records.ACCOUNTS, row)
        cur.execute(f"SELECT * FROM {common._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED", (ids,))
        tasks = {int(row["id"]): dict(row) for row in cur.fetchall()}
        for task_id, previous_run_id in selected_parents.items():
            if task_id in tasks and int(tasks[task_id].get("last_run_id") or 0) != previous_run_id:
                raise _ParentChanged()
        # 旧单项路径可在预读后补挂父任务，不能持有账号/子 Task 再去补拿未知父 Run。
        if any(task.get("parent_task_id") and int(task["parent_task_id"]) not in selected_parents
               for task in tasks.values()):
            raise _ParentChanged()
        # Task 串行化追加；最新 Run 在取得 Task 锁之后普通读取，避免旧 Run→Task 反锁。
        cur.execute(f"""SELECT DISTINCT ON (task_id) * FROM {common._table('operation_runs')}
            WHERE task_id=ANY(%s) ORDER BY task_id,run_no DESC,id DESC""", (ids,))
        previous = {int(row["task_id"]): dict(row) for row in cur.fetchall()}
        queued_at = common._now().isoformat(timespec="seconds")
        rows = []
        planned_groups, reuse = {}, {}
        for spec in specs:
            task_id = int(spec["task_id"])
            # 旧一体入口保留历史归组；公开准备接口把所有资格成立候选交给外层统一规划。
            group_key = spec.get("group_key") if group_results is not None else None
            if group_key is not None and group_key in group_results:
                output[task_id] = {**group_results[group_key], "reused": True}
                continue
            if group_key is not None and group_key in planned_groups:
                reuse[task_id] = planned_groups[group_key]
                continue
            task = tasks.get(task_id)
            if not task:
                output[task_id] = (_rejected(task_id, "任务正在变更，请稍后重试", busy=True)
                                   if task_id in identities else _rejected(task_id, "任务不存在"))
                continue
            if (task_id not in identities or int(task.get("account_id") or 0)
                    != int(identities[task_id].get("account_id") or 0)):
                output[task_id] = _rejected(task_id, "任务账号已变化，请刷新后重试", busy=True)
                continue
            expected = spec.get("expected_previous_run_id")
            if expected is not None and int(task.get("last_run_id") or 0) != int(expected):
                output[task_id] = {"accepted": False, "task_id": task_id, "dependency_stale": True,
                                   "run_id": task.get("last_run_id"), "id": task.get("last_run_id")}
                continue
            if task.get("source_system") in {"registration_jobs", "account_action_tasks"}:
                output[task_id] = _rejected(task_id, "历史兼容任务需先迁移为原生任务后再重跑")
                continue
            prior = previous.get(task_id) or {}
            task_data, prior_data = _mapping(task.get("data")), _mapping(prior.get("data"))
            if task_data.get("bulk_target_round_id") or prior_data.get("bulk_target_round_id"):
                output[task_id] = _rejected(task_id, "受管批量任务应通过新轮次重跑", managed=True)
                continue
            task_status = str(task.get("status") or "").strip().lower()
            prior_status = str(prior.get("status") or "").strip().lower()
            if task_status in common._ACTIVE_RUN_STATUSES or prior_status in common._ACTIVE_RUN_STATUSES:
                output[task_id] = _rejected(task_id, "任务仍在执行", busy=True)
                continue
            account_id = int(task.get("account_id") or 0)
            if account_id in busy_accounts:
                output[task_id] = _rejected(task_id, "账号正在变更，请稍后重试", busy=True)
                continue
            account = accounts.get(account_id)
            summary = _mapping(prior.get("result_summary"))
            summary_states = {str(summary.get(key) or "").strip().lower() for key in ("status", "requested_status")}
            if (task_status == "deactivated"
                    or str(task.get("target_status") or "").strip().lower() in {"deactivated", "account_deactivated"}
                    or "deactivated" in summary_states or common._account_is_deactivated(account)):
                output[task_id] = _rejected(task_id, "账号已废号，禁止重跑", deactivated=True)
                continue
            data = {**prior_data, **task_data, **dict(spec.get("data") or {})}
            trigger = str(spec.get("trigger") or "manual_retry")
            data["retry_trigger"] = trigger
            data.pop("remote_intent", None)
            data.pop("remote_receipt", None)
            run_no = int(prior.get("run_no") or 0) + 1
            run_uuid = uuid.uuid4().hex
            row = {"task_id": task_id, "task_type": task["task_type"], "run_no": run_no,
                "run_uuid": run_uuid, "source_system": str(task.get("source_system") or "native_operations"),
                "batch_id": prior.get("batch_id"), "account_id": account_id or None,
                "resource_family": str(prior.get("resource_family") or "openai_interactive"),
                "cancellation_token": uuid.uuid4().hex, "event_uuid": uuid.uuid4().hex,
                "log_file": str(run_log.build_path(task_uuid=task["task_uuid"], run_no=run_no, run_uuid=run_uuid)),
                "data": common._scrub(data), "trigger": trigger,
                "email": str(task.get("email_snapshot") or ""), "account_exists": bool(account),
                "codex_state": spec.get("codex_state") is True,
                "previous_batch_id": prior.get("batch_id"), "task_batch_id": task.get("batch_id"),
                "parent_task_id": task.get("parent_task_id"), "queued_at": queued_at}
            rows.append(row)
            if group_key is not None:
                planned_groups[group_key] = task_id
        return {"rows": rows, "replies": output, "planned_groups": planned_groups, "reuse": reuse}
