"""同回执正常清理快路径的隔离建数、独立断言及事务计量。"""
from contextlib import contextmanager
from time import monotonic
from unittest.mock import patch
from uuid import uuid4

from psycopg import Connection
from sqlalchemy import insert, select, update

from core.storage import postgres
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationTask as Task
from core.storage.orm.operation_runtime_entities import OperationDependency as Dependency
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementCleanup as Cleanup, SettlementHandoff as Handoff
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt
from core.storage.operations import settlements
from tests.storage_support.isolation import require_isolated


def seed_handoff(ticket):
    require_isolated()
    with postgres.connect() as connection:
        row = entities.first(connection, select(Receipt.id).where(Receipt.permit_id == ticket["permit_id"]))
        entities.change(connection, insert(Handoff).values(
            receipt_id=row["id"], **{key: ticket[key] for key in (
                "domain_id", "run_uuid", "execution_id", "permit_id", "ticket_id")},
            owner=dict(ticket["owner"]), callback_exited=True, actors_stopped=True, handoff_uuid=uuid4().hex,
        ))


def read_facts(ticket):
    require_isolated()
    with postgres.connect() as connection:
        jobs = entities.rows(connection, select(Cleanup.action_kind, Cleanup.resource_identity,
            Cleanup.blocks_permit, Cleanup.payload, Cleanup.state, Cleanup.attempts,
            Cleanup.claim_token, Cleanup.claim_until, Cleanup.completed_at).where(
            Cleanup.permit_id == ticket["permit_id"]).order_by(Cleanup.id))
        dependencies = entities.rows(connection, select(Dependency.status).where(
            Dependency.child_source_system == "native_operations", Dependency.child_source_id == str(ticket["task_id"])))
    return {"jobs": jobs, "dependencies": [row["status"] for row in dependencies]}


def alter_job(ticket, kind, changes):
    require_isolated()
    with postgres.connect() as connection:
        entities.change(connection, update(Cleanup).where(
            Cleanup.permit_id == ticket["permit_id"], Cleanup.action_kind == kind).values(**changes))


def replace_current_run(ticket):
    require_isolated()
    with postgres.connect() as connection:
        entities.change(connection, update(Task).where(Task.id == ticket["task_id"]).values(last_run_id=None))


def measure_cleanup(ticket, domain):
    require_isolated()
    commits = 0
    before_notify = []
    original = Connection.commit
    from core.operations import task_gateway
    notify = task_gateway.notify_dependency_ready

    def measured(connection):
        nonlocal commits
        commits += 1
        return original(connection)

    def observed_notify(dependency):
        before_notify.append(commits)
        return notify(dependency)

    with patch.object(Connection, "commit", measured), \
            patch.object(task_gateway, "notify_dependency_ready", observed_notify):
        result = settlements.cleanup_receipt_blocking(ticket, domain=domain, deadline=monotonic() + 3)
    # 通知钩子的独立读回使用自己的事务，不计入原快路径的提交次数。
    return result, before_notify[0] if before_notify else commits


@contextmanager
def rollback_after_dependency():
    require_isolated()
    from core.storage.operations import settlement_receipt_cleanup as fast
    actual = fast._dependencies

    def execute_then_fail(*args, **kwargs):
        actual(*args, **kwargs)
        raise ValueError("模拟批量确认前失败")

    with patch.object(fast, "_dependencies", execute_then_fail):
        yield


@contextmanager
def reject_builtin_dependency_insert():
    require_isolated()
    from core.storage.operations import common

    with postgres.connect() as connection:
        connection.execute(f"""CREATE FUNCTION {common._table('test_reject_builtin_dependency')}()
            RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
            IF NEW.action_kind='dependency_ready' THEN RAISE EXCEPTION 'synthetic dependency insert failure'; END IF;
            RETURN NEW; END $$""")
        connection.execute(f"""CREATE TRIGGER test_reject_builtin_dependency BEFORE INSERT
            ON {common._table('operation_settlement_cleanup')} FOR EACH ROW
            EXECUTE FUNCTION {common._table('test_reject_builtin_dependency')}()""")
    try:
        yield
    finally:
        with postgres.connect() as connection:
            connection.execute(f"DROP TRIGGER test_reject_builtin_dependency ON {common._table('operation_settlement_cleanup')}")
            connection.execute(f"DROP FUNCTION {common._table('test_reject_builtin_dependency')}()")


@contextmanager
def hold_confirmed_resource(resource_id):
    require_isolated()
    from core.storage.operations import common

    with postgres.connect() as connection:
        connection.execute(f"SELECT id FROM {common._table('operation_resources')} WHERE id=%s FOR UPDATE",
                           (resource_id,))
        owner_pid = connection.info.backend_pid

        def blocked():
            with postgres.connect() as observer:
                return observer.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity "
                    "WHERE %s=ANY(pg_blocking_pids(pid)))", (owner_pid,)).fetchone()[0]
        yield blocked


def replace_resource_detail(resource_id, detail):
    require_isolated()
    with postgres.connect() as connection:
        entities.change(connection, update(Resource).where(Resource.id == resource_id).values(detail=detail))
