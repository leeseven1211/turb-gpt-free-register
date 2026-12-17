"""普通新候选先模拟公平容量，再在一个保存点内完成完整集合写。"""
from copy import deepcopy
from uuid import uuid4
import time
from core.operations.managed_admission_contracts import COMPAT_LIMIT, GROUP_LIMIT

from sqlalchemy import update

from core.storage.operations import common, managed_admission_state as state
from core.storage.operations.managed_admission_grants import _permit_values, _same_json
from core.storage.operations.managed_admission_writes import _existing_outbox, _write
from core.storage.operations.permit_admission import _capacity_reasons
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionDispatchCursor as Cursor


class _BatchWriteRetry(Exception):
    """乐观竞争或已存在的精确 Outbox 事件，回滚后保持原逐项语义。"""


class _BatchSinkIncomplete(RuntimeError):
    """写后依赖不完整，禁止返回许可或退回未验证写入的旧分支。"""


def _eligible(prepared, policies, *, wide=False):
    if not 2 <= len(prepared) <= GROUP_LIMIT:
        return False
    if wide or len(prepared) > COMPAT_LIMIT:
        identifiers = [(item.run.get("account_id"), item.context.target.get("id"),
                        item.run.get("task_id"), item.run.get("id")) for item in prepared.values()]
        if (any(type(value) is not int or value <= 0 for row in identifiers for value in row)
                or any(len({row[column] for row in identifiers}) != len(prepared) for column in range(4))):
            return False
    families = set()
    for index, locked in prepared.items():
        run = locked.run
        scopes, _revision, _blocks = policies[index]
        families.add(run.get("resource_family"))
        if (locked.isolation != "read committed" or run["status"] != "queued"
                or run["started_at"] is not None or not run.get("account_id")
                or len(scopes) != 4 or {scope["kind"] for scope in scopes} != {"global", "type", "account", "batch"}
                or any(scope.get("units", 1) != 1 for scope in scopes)):
            return False
    return len(families) == 1 and None not in families and "" not in families


def _advance(request, scopes, counts, active, cursor, ready):
    for scope in scopes:
        identity = scope["kind"], scope["key"]
        counts[identity] = counts.get(identity, 0) + int(scope.get("units", 1))
    kind = request["task_type"]
    cursor["task_type"] = kind
    cursor["batches"] = {**(cursor["batches"] or {}), kind: str(request.get("batch_key") or "")}
    active.add(request["execution_key"])
    ready.pop(request["execution_key"], None)


def _plan(requests, indices, policies, counts, active, cursor, ready):
    counts, active, cursor, ready = deepcopy((counts, active, cursor, ready))
    selected, blocked = [], {}
    for index in indices:
        request = requests[index]
        scopes, _revision, policy_blocks = policies[index]
        reasons = list(policy_blocks) + _capacity_reasons(scopes, counts)
        if request["execution_key"] in active:
            reasons.append("execution_active")
        if not reasons and not state._turn(request, ready, counts, active, cursor):
            reasons.append("fairness_turn")
        if reasons:
            blocked[index] = list(dict.fromkeys(reasons))
            if request["execution_key"] in ready:
                ready[request["execution_key"]]["blocked_by"] = blocked[index]
        else:
            selected.append(index)
            _advance(request, scopes, counts, active, cursor, ready)
    return selected, blocked, counts, active, cursor, ready


def _scope_facts(scopes):
    return sorted((item["kind"], item["key"], int(item.get("units", 1)), int(item["limit"])) for item in scopes)


def _validate_rows(conn, values, rows):
    if len(rows) != len(values) or len({row["_input_run"] for row in rows}) != len(values):
        raise _BatchSinkIncomplete("受管组写缺少唯一候选结果")
    by_run, retry = {row["_input_run"]: row for row in rows}, False
    for value in values:
        row = by_run.get(value["run_id"])
        if row is None:
            raise _BatchSinkIncomplete("受管组写缺少候选身份")
        if row["_busy"] or row.get("id") is None:
            retry = True
            continue
        if (row["id"] != value["run_id"] or row["run_uuid"] != value["run_uuid"]
                or row["task_id"] != value["task_id"]
                or row["execution_id"] != value["execution_id"] or row["status"] != "running"
                or row["account_id"] != value["account_id"] or row["resource_family"] != value["resource_family"]
                or row["_task"] != value["task_id"] or row["_task_uuid"] != value["task_uuid"]
                or row["_event_run"] != value["run_id"]
                or row["_event_task"] != value["task_id"] or row["_event_uuid"] != value["event_uuid"]
                or row["_target"] != value["target_id"] or row["_revision"] != value["target_revision"] + 1):
            raise _BatchSinkIncomplete("受管组写缺少精确任务、事件或目标事实")
        if row["_outbox"] is None:
            if not _existing_outbox(conn, value["target_id"], row["_revision"]):
                raise _BatchSinkIncomplete("受管组写缺少精确投影事件")
            retry = True
            continue
        if (row["_outbox_key"] != f"bulk_target:target_round:{value['target_id']}:{row['_revision']}:fact_changed"
                or row["_outbox_consumer"] != "bulk_target" or row["_outbox_source_kind"] != "target_round"
                or row["_outbox_source"] != value["target_id"] or row["_outbox_event"] != "fact_changed"
                or row["_outbox_revision"] != row["_revision"]):
            raise _BatchSinkIncomplete("受管组写投影事件身份不匹配")
        if (row["_permit"] != value["permit_id"] or row["_permit_run"] != value["run_id"]
                or row["_permit_execution"] != value["execution_id"] or row["_permit_key"] != value["execution_key"]
                or row["_permit_type"] != value["task_type"] or row["_permit_policy"] != value["policy_revision"]
                or not _same_json(row["_permit_owner"], value["owner"])
                or not _same_json(row["_permit_metadata"], value["metadata"])
                or row["_request"] != value["execution_key"]
                or _scope_facts(row["_scopes"] or []) != _scope_facts(value["scopes"])):
            raise _BatchSinkIncomplete("受管组写缺少精确许可、作用域或请求删除事实")
    if retry:
        raise _BatchWriteRetry()
    return by_run


def _try_group(conn, requests, prepared, policies, counts, active, cursor, ready, *, work, domain,
               owner, verify_group, deadline, soft_seconds, rejected):
    if verify_group is None or not _eligible(prepared, policies):
        return None
    started = time.monotonic()
    selected, blocked, next_counts, next_active, next_cursor, next_ready = _plan(
        requests, tuple(prepared), policies, counts, active, cursor, ready)
    if len(selected) < 2 or time.monotonic() - started >= soft_seconds:
        return None
    candidates = tuple(dict(index=index, execution_key=requests[index]["execution_key"],
                            scopes=policies[index][0], claimed=None) for index in prepared)
    temporary, values, granted = {}, [], []
    try:
        with conn.transaction():
            if not verify_group(work, candidates, phase="pre", deadline=deadline):
                raise rejected()
            for index in selected:
                candidate = candidates[tuple(prepared).index(index)]
                if not verify_group(work, (candidate,), phase="memory", deadline=deadline):
                    raise _BatchWriteRetry()
                locked, request = prepared[index], requests[index]
                scopes, revision, _blocks = policies[index]
                claimed = common._row(dict(locked.run, **locked.context.task))
                permit_values, result = _permit_values(request, claimed, revision, domain=domain, owner=owner)
                metadata = permit_values.pop("metadata_payload")
                values.append({**permit_values, "metadata": metadata,
                    "task_id": claimed["task_id"], "task_uuid": claimed["task_uuid"], "run_uuid": claimed["run_uuid"],
                    "target_id": locked.context.target["id"],
                    "target_revision": locked.context.target["source_revision"], "account_id": claimed["account_id"],
                    "resource_family": claimed["resource_family"], "worker_pid": int(request["worker_pid"]),
                    "event_uuid": uuid4().hex,
                    "scopes": [dict(scope, units=1) for scope in scopes]})
                temporary[index] = result
            if time.monotonic() >= deadline:
                raise TimeoutError("批量准入总期限已到")
            rows = _validate_rows(conn, values, _write(conn, values, schema=domain.permit_schema))
            for index in selected:
                row = {key: value for key, value in rows[int(requests[index]["run_id"])].items() if not key.startswith("_")}
                claimed = common._row(dict(row, **prepared[index].context.task))
                temporary[index]["claimed_run"] = claimed
                candidate = dict(index=index, execution_key=requests[index]["execution_key"],
                                 scopes=policies[index][0], claimed=claimed)
                if not verify_group(work, (candidate,), phase="memory", deadline=deadline):
                    raise _BatchWriteRetry()
                granted.append(candidate)
    except _BatchWriteRetry:
        return None
    # 保存点确认完整后才发布本事务公平账本和结果；失败分支从未修改原账本。
    if next_cursor != cursor:
        kind = next_cursor["task_type"]
        entities.change(conn, update(Cursor).where(Cursor.id == 1).values(task_type=kind,
            batches=Cursor.batches.op("||")({kind: next_cursor["batches"][kind]})), permit_schema=domain.permit_schema)
    for index, reasons in blocked.items():
        state._blocked(conn, requests[index]["execution_key"], reasons, ready, domain.permit_schema)
    counts.clear()
    counts.update(next_counts)
    active.clear()
    active.update(next_active)
    cursor.clear()
    cursor.update(next_cursor)
    ready.clear()
    ready.update(next_ready)
    return temporary, blocked, granted
