"""受管正常终态的集合依赖写入；事务和锁由调用方拥有。"""
from sqlalchemy import BigInteger, Text, cast, column, delete, exists, extract, func, insert, literal, select, update

from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease, OperationResource as Resource
from . import common


def _statement(values):
    rows = entities.recordset(values,
        text="run_uuid execution_id task_uuid resource_family lease_token event_uuid "
             "task_type error_category error_code error_message message",
        bigint="run_id task_id account_id", json_fields="summary failure resource_ids")
    source = select(*rows.c).cte("terminal_inputs").prefix_with("MATERIALIZED")
    valid_lease = exists(select(Lease.run_id).where(
        Lease.run_id == source.c.run_id, Lease.lease_token == source.c.lease_token,
        Lease.account_id == source.c.account_id, Lease.resource_family == source.c.resource_family,
        Lease.expires_at > func.now(),
    )).correlate(source)
    lease_count = select(func.count()).select_from(Lease).where(
        Lease.run_id == source.c.run_id,
    ).correlate(source).scalar_subquery()
    finished = update(Run).where(
        Run.id == source.c.run_id, Run.run_uuid == source.c.run_uuid,
        Run.execution_id == source.c.execution_id, Run.task_id == source.c.task_id,
        Run.account_id == source.c.account_id, Run.resource_family == source.c.resource_family,
        Run.status.in_(("running", "cancelling", "settling")), valid_lease, lease_count == 1,
    ).values(status="success", completed_at=func.now(), heartbeat_at=func.now(), progress_stage="complete",
        duration_ms=func.greatest(0, cast(extract("epoch", func.now() - func.coalesce(
            Run.started_at, Run.created_at)) * 1000, BigInteger)),
        error_category=source.c.error_category, error_code=source.c.error_code,
        error_message=source.c.error_message, result_summary=source.c.summary,
        data=Run.data.op("||")(source.c.failure),
    ).returning(*entities.columns(Run)).cte("terminal_runs")
    tasks = update(Task).where(
        Task.id == finished.c.task_id, Task.last_run_id == finished.c.id,
        finished.c.id == source.c.run_id, Task.task_uuid == source.c.task_uuid,
    ).values(status="success", target_status="completed", current_stage="complete", updated_at=func.now(),
        completed_at=func.now(), error_category=source.c.error_category, error_code=source.c.error_code,
        error_message=source.c.error_message, next_actions=entities.payload([]),
        data=Task.data.op("||")(source.c.failure),
    ).returning(Task.id.label("task_id"), Task.task_uuid, Task.last_run_id).cte("terminal_tasks")
    events = insert(Event).from_select(
        ["event_uuid", "task_id", "run_id", "source_system", "source_id", "level", "stage",
         "event_type", "error_category", "error_code", "message", "detail"],
        select(source.c.event_uuid, finished.c.task_id, finished.c.id, finished.c.source_system,
            source.c.event_uuid, literal("INFO"), literal("complete"), literal("run.success"),
            source.c.error_category, source.c.error_code, source.c.message,
            literal(entities.payload({"status": "success"}), Event.detail.type),
        ).select_from(source.join(finished, finished.c.id == source.c.run_id)
            .join(tasks, tasks.c.task_id == finished.c.task_id)),
    ).returning(Event.id.label("event_id"), Event.run_id, Event.task_id, Event.event_uuid).cte("terminal_events")
    resource_ids = func.jsonb_array_elements_text(source.c.resource_ids).table_valued(
        column("value", Text),
    ).render_derived(name="resource_ids")
    locked_ids = select(cast(resource_ids.c.value, BigInteger)).select_from(resource_ids).correlate(source)
    resources = update(Resource).where(
        Resource.run_id == events.c.run_id, events.c.run_id == source.c.run_id,
        Resource.id.in_(locked_ids), Resource.state == "acquired",
    ).values(state="reconciliation_required",
        detail=Resource.detail.op("||")(entities.payload({"terminal_run_status": "success"})),
    ).returning(Resource.id).cte("terminal_resources")
    # 资源可以为零；精确 lease 删除仍显式依赖整组资源写入的执行。
    changed_resources = select(func.count()).select_from(resources).scalar_subquery()
    leases = delete(Lease).where(
        Lease.run_id == events.c.run_id, events.c.run_id == source.c.run_id,
        Lease.lease_token == source.c.lease_token, Lease.account_id == source.c.account_id,
        Lease.resource_family == source.c.resource_family, Lease.expires_at > func.now(),
        changed_resources >= 0,
    ).returning(Lease.run_id.label("run_id"), Lease.lease_token, Lease.account_id,
                Lease.resource_family).cte("terminal_leases")
    return select(source.c.run_id.label("_input_run"), *finished.c,
        tasks.c.task_id.label("_task_id"), tasks.c.task_uuid.label("_task_uuid"),
        tasks.c.last_run_id.label("_task_last_run_id"), events.c.event_id.label("_terminal_event_id"),
        events.c.run_id.label("_event_run_id"), events.c.task_id.label("_event_task_id"),
        events.c.event_uuid.label("_event_uuid"), leases.c.run_id.label("_lease_run_id"),
        leases.c.lease_token.label("_lease_token"), leases.c.account_id.label("_lease_account_id"),
        leases.c.resource_family.label("_lease_family"),
    ).select_from(source.outerjoin(finished, finished.c.id == source.c.run_id)
        .outerjoin(tasks, tasks.c.task_id == source.c.task_id)
        .outerjoin(events, events.c.run_id == source.c.run_id)
        .outerjoin(leases, leases.c.run_id == source.c.run_id))


def _values(values):
    values = [dict(value) for value in values]
    if not 1 <= len(values) <= 8:
        raise ValueError("受管终态集合必须包含一至八项")
    for key in ("run_id", "task_id", "account_id"):
        if any(type(value[key]) is not int or not 0 < value[key] < 2**63 for value in values):
            raise ValueError("受管终态集合缺少有效身份")
    for key in ("run_id", "run_uuid", "task_id", "account_id", "event_uuid"):
        if len({value[key] for value in values}) != len(values):
            raise ValueError("受管终态集合不能重复执行、任务、账号或事件")
    for value in values:
        value["message"] = common._text(value["message"], 1400)
        for key in ("summary", "failure"):
            value[key] = entities.payload(value[key])
        ids = value["resource_ids"]
        if (not isinstance(ids, (list, tuple))
                or any(type(item) is not int or not 0 < item < 2**63 for item in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("受管终态集合缺少精确资源身份")
        value["resource_ids"] = list(ids)
    resources = [item for value in values for item in value["resource_ids"]]
    if len(resources) != len(set(resources)):
        raise ValueError("受管终态集合不能重复资源")
    return values


def _validated(values, rows):
    if len(rows) != len(values) or len({row["_input_run"] for row in rows}) != len(values):
        raise RuntimeError("受管终态集合缺少唯一候选返回")
    by_run, results = {row["_input_run"]: row for row in rows}, []
    for value in values:
        found = by_run.get(value["run_id"])
        expected = {
            "id": value["run_id"], "run_uuid": value["run_uuid"], "execution_id": value["execution_id"],
            "task_id": value["task_id"], "account_id": value["account_id"],
            "resource_family": value["resource_family"], "status": "success", "_task_id": value["task_id"],
            "_task_uuid": value["task_uuid"], "_task_last_run_id": value["run_id"],
            "_event_run_id": value["run_id"], "_event_task_id": value["task_id"],
            "_event_uuid": value["event_uuid"], "_lease_run_id": value["run_id"],
            "_lease_token": value["lease_token"], "_lease_account_id": value["account_id"],
            "_lease_family": value["resource_family"],
        }
        if (found is None or any(found.get(key) != expected_value for key, expected_value in expected.items())
                or type(found.get("_terminal_event_id")) is not int or found["_terminal_event_id"] <= 0):
            raise RuntimeError("受管终态集合的依赖写入缺少执行、任务、事件或精确租约事实")
        result = common._row({key: item for key, item in found.items() if not key.startswith("_")}) or {}
        result.update(task_type=value["task_type"], parent_task_id=None,
                      terminal_event_id=found["_terminal_event_id"], terminal_event_uuid=value["event_uuid"])
        results.append(result)
    return results


def _write(conn, values):
    """只消费已锁定和复验的正常候选；写后缺失事实必须使外事务失败。"""
    values = _values(values)
    return _validated(values, entities.rows(conn, _statement(values)))
