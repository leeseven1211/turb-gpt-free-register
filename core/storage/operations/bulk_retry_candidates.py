"""原生批量重跑的父上下文预锁、候选校验和待写入 Run 数据。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run

import uuid

from core.operations import run_log
from core.storage import records
from core.storage.operations import common


from core.storage.operations.bulk_retry_prelock import prelock_selected_parents as prelock_selected_parents


class _ParentChanged(Exception):
    """父 Task 代次在取得锁前变化，必须释放本波锁后重读。"""


def _mapping(value) -> dict:
    decoded = common._decode(value)
    return dict(decoded) if isinstance(decoded, dict) else {}


def _rejected(task_id: int, message: str, **extra) -> dict:
    return {"accepted": False, "busy": False, "task_id": task_id, "error": message, **extra}


def _prepare_chunk(
    conn,
    specs: list[dict],
    *,
    selected_parents: dict[int, int],
    group_results: dict | None = None,
) -> dict:
    ids = sorted(int(spec["task_id"]) for spec in specs)
    output = {}
    with conn.cursor() as cur:
        orm_result = orm.execute(cur, select(Task.id, Task.account_id).where(array_member(Task.id, ids)))
        identities = {int(row["id"]): row for row in orm_result.fetchall()}
        account_ids = sorted({int(row["account_id"]) for row in identities.values() if row["account_id"]})
        accounts = {}
        busy_accounts = set()
        if account_ids:
            cur.execute(
                f"""WITH locked AS MATERIALIZED (
                    SELECT * FROM {records._qualified(records.ACCOUNTS)}
                    WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED
                ) SELECT account.id AS existing_account_id,locked.*
                FROM {records._qualified(records.ACCOUNTS)} account
                LEFT JOIN locked ON locked.id=account.id WHERE account.id=ANY(%s) ORDER BY account.id""",
                (account_ids, account_ids),
            )
            for row in cur.fetchall():
                account_id = int(row["existing_account_id"])
                if row["id"] is None:
                    busy_accounts.add(account_id)
                else:
                    accounts[account_id] = records.merge_row(records.ACCOUNTS, row)
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Task))
            .where(_mapped.any_values(_mapped.Task.id, ids))
            .order_by(_mapped.Task.id)
            .with_for_update(skip_locked=True),
        )
        tasks = {int(row["id"]): dict(row) for row in _mapped_result.fetchall()}
        for task_id, previous_run_id in selected_parents.items():
            if task_id in tasks and int(tasks[task_id].get("last_run_id") or 0) != previous_run_id:
                raise _ParentChanged()
        # 旧单项路径可在预读后补挂父任务，不能持有账号/子 Task 再去补拿未知父 Run。
        if any(
            task.get("parent_task_id") and int(task["parent_task_id"]) not in selected_parents
            for task in tasks.values()
        ):
            raise _ParentChanged()
        # Task 串行化追加；最新 Run 在取得 Task 锁之后普通读取，避免旧 Run→Task 反锁。
        orm_result = orm.execute(
            cur,
            orm.all_columns(Run)
            .distinct(Run.task_id)
            .where(array_member(Run.task_id, ids))
            .order_by(Run.task_id, Run.run_no.desc(), Run.id.desc()),
        )
        previous = {int(row["task_id"]): dict(row) for row in orm_result.fetchall()}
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
                output[task_id] = (
                    _rejected(task_id, "任务正在变更，请稍后重试", busy=True)
                    if task_id in identities
                    else _rejected(task_id, "任务不存在")
                )
                continue
            if task_id not in identities or int(task.get("account_id") or 0) != int(
                identities[task_id].get("account_id") or 0
            ):
                output[task_id] = _rejected(task_id, "任务账号已变化，请刷新后重试", busy=True)
                continue
            expected = spec.get("expected_previous_run_id")
            if expected is not None and int(task.get("last_run_id") or 0) != int(expected):
                output[task_id] = {
                    "accepted": False,
                    "task_id": task_id,
                    "dependency_stale": True,
                    "run_id": task.get("last_run_id"),
                    "id": task.get("last_run_id"),
                }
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
            summary_states = {
                str(summary.get(key) or "").strip().lower() for key in ("status", "requested_status")
            }
            if (
                task_status == "deactivated"
                or str(task.get("target_status") or "").strip().lower()
                in {"deactivated", "account_deactivated"}
                or "deactivated" in summary_states
                or common._account_is_deactivated(account)
            ):
                output[task_id] = _rejected(task_id, "账号已废号，禁止重跑", deactivated=True)
                continue
            data = {**prior_data, **task_data, **dict(spec.get("data") or {})}
            trigger = str(spec.get("trigger") or "manual_retry")
            data["retry_trigger"] = trigger
            data.pop("remote_intent", None)
            data.pop("remote_receipt", None)
            run_no = int(prior.get("run_no") or 0) + 1
            run_uuid = uuid.uuid4().hex
            row = {
                "task_id": task_id,
                "task_type": task["task_type"],
                "run_no": run_no,
                "run_uuid": run_uuid,
                "source_system": str(task.get("source_system") or "native_operations"),
                "batch_id": prior.get("batch_id"),
                "account_id": account_id or None,
                "resource_family": str(prior.get("resource_family") or "openai_interactive"),
                "cancellation_token": uuid.uuid4().hex,
                "event_uuid": uuid.uuid4().hex,
                "log_file": str(
                    run_log.build_path(task_uuid=task["task_uuid"], run_no=run_no, run_uuid=run_uuid)
                ),
                "data": common._scrub(data),
                "trigger": trigger,
                "email": str(task.get("email_snapshot") or ""),
                "account_exists": bool(account),
                "codex_state": spec.get("codex_state") is True,
                "previous_batch_id": prior.get("batch_id"),
                "task_batch_id": task.get("batch_id"),
                "parent_task_id": task.get("parent_task_id"),
                "queued_at": queued_at,
            }
            rows.append(row)
            if group_key is not None:
                planned_groups[group_key] = task_id
        return {"rows": rows, "replies": output, "planned_groups": planned_groups, "reuse": reuse}
