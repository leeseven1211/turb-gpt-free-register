"""代理到期结算的固定原资源、证据处置与保存点探针。"""
from contextlib import contextmanager
from psycopg import sql
from psycopg.rows import dict_row
from core.storage import postgres, records
from core.storage.operations import common, settlements
from core.storage.operations import proxy_resources
from tests.storage_support.isolation import require_isolated


def child_lease(lease_id):
    require_isolated()
    return records.get_row_by(records.PROXY_LEASES, "lease_id", lease_id)


def restore_original(case, payload):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_resources')} SET detail=detail || %s::jsonb WHERE id=%s",
                    (settlements._json({"execution_id": case.origin["execution_id"], "proxy_pool_child": case.binding}), case.resource["id"]))
        cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')} SET payload=%s::jsonb "
                    "WHERE permit_id=%s AND execution_id=%s AND action_kind='resource_release'",
                    (settlements._json(payload), case.origin["permit_id"], case.origin["execution_id"]))


class OrphanDisposition:
    def __init__(self, cursor, case):
        self.__cursor, self.case = cursor, case

    def interrupted_event(self):
        cur = self.__cursor
        cur.execute(f"SELECT event_uuid FROM {common._table('operation_events')} "
                    "WHERE run_id=%s AND event_type='run.interrupted' ORDER BY id DESC LIMIT 1", (self.case.run["id"],))
        return cur.fetchone()

    def write(self, event):
        return settlements.write_disposition(self.__cursor, ticket=self.case.origin,
            result={"status": "interrupted", "event_uuid": event["event_uuid"],
                "result_summary": {"outcome": "interrupted", "fixture_business_count": 1},
                "original_intent_committed": False, "recovery_reason": "worker_exit_confirmed",
                "resource_disposition": "cleanup_pending"})


@contextmanager
def orphan_disposition(case):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        yield OrphanDisposition(cur, case)


class ChildMutationProbe:
    def __init__(self, cursor, case, domain):
        self.__cursor, self.case, self.domain = cursor, case, domain

    @contextmanager
    def mutation(self, kind, replacement):
        cur, case = self.__cursor, self.case
        cur.execute("SAVEPOINT proxy_child_bad_input")
        try:
            if kind == "missing":
                cur.execute(f"DELETE FROM {postgres.qualified('proxy_leases')} WHERE lease_id=%s", (case.child.lease_id,))
            elif kind in {"resource_changed", "anchor_changed"}:
                key = {"resource_changed": "pool_resource_id", "anchor_changed": "pool_anchor_id"}[kind]
                cur.execute(f"UPDATE {postgres.qualified('proxy_leases')} SET data=data || %s::jsonb WHERE lease_id=%s",
                            (settlements._json({key: replacement}), case.child.lease_id))
            else:
                field = {"expires_missing": "expires_at", "expires_invalid": "expires_at", "expires_changed": "expires_at",
                         "acquired_changed": "acquired_at", "provider_changed": "provider",
                         "task_changed": "operation_task_id", "run_changed": "operation_run_id"}[kind]
                cur.execute(sql.SQL("UPDATE {} SET {}=%s WHERE lease_id=%s").format(
                    sql.SQL(postgres.qualified("proxy_leases")), sql.Identifier(field)), (replacement, case.child.lease_id))
            yield
        finally:
            cur.execute("ROLLBACK TO SAVEPOINT proxy_child_bad_input")
            cur.execute("RELEASE SAVEPOINT proxy_child_bad_input")

    def reconcile(self, original_resource):
        return proxy_resources.reconcile_proxy_resource(self.__cursor, resource=original_resource,
            binding=self.case.binding, origin=self.case.origin, domain=self.domain)

    def operation_resource(self):
        cur = self.__cursor
        cur.execute(f"SELECT * FROM {common._table('operation_resources')} WHERE id=%s", (self.case.resource["id"],))
        return dict(cur.fetchone())


@contextmanager
def child_mutations(case, domain):
    require_isolated()
    with common.settlement_scope(domain), common._connect() as conn, conn.cursor() as cur:
        yield ChildMutationProbe(cur, case, domain)
