"""原执行代次的独立数据库观测，保留历史断言和事务边界。"""
from __future__ import annotations


from core.operations import settlement, task_gateway

from core.storage.operations import common, permits, settlements
from tests.storage_support.isolation import require_isolated


class NativeSettlementReadback:
    def _cleanup_counts(self, deadline, *, execution=None):
        require_isolated()
        selector = "domain_id=%s"
        params = (self.domain.domain_id,)
        if execution is not None:
            selector += " AND permit_id=%s AND execution_id=%s"
            params += (execution.permit_id, execution.execution_id)
        with common.settlement_scope(self.domain, deadline=deadline), common._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT state,count(*) AS n FROM {common._table('operation_settlement_cleanup')} "
                f"WHERE {selector} AND state NOT IN ('done','superseded') GROUP BY state",
                params,
            )
            counts = {row["state"]: int(row["n"]) for row in cur.fetchall()}
        assert not counts.get("reconciliation_required"), "native fixture cleanup requires reconciliation"
        return counts

    def _readback(self, deadline, *, executions=None, whole_domain=True):
        require_isolated()
        executions = tuple(self.contexts.values()) if executions is None else executions
        with common.settlement_scope(self.domain, deadline=deadline), common._connect() as conn, conn.cursor() as cur:
            for execution in executions:
                item = settlement.responsibility(execution)
                assert item is not None and item.released and execution.released
                assert not item.callback_active and item.callback_exited
                cur.execute(
                    f"SELECT permit_id,execution_id,run_id,released_at,metadata "
                    f"FROM {permits._permit_table(self.domain.permit_schema)} "
                    "WHERE permit_id=%s AND execution_id=%s",
                    (execution.permit_id, execution.execution_id),
                )
                permit = cur.fetchone()
                assert permit and permit["released_at"] is not None
                assert int(permit["run_id"]) == int(execution.claimed_run["id"])
                ticket = common._decode(permit["metadata"])["settlement_ticket"]
                assert ticket == dict(execution.settlement_ticket)
                assert item.intent is not None
                with common.settlement_scope(self.domain, deadline=deadline, conn=conn):
                    receipt = settlements.read_receipt(item.intent, domain=self.domain, deadline=deadline)
                if item.receipt is not None:
                    assert receipt is not None and receipt["transition_id"] == item.intent.transition_id
                else:
                    assert receipt is None and item.disposition is not None
                    disposition = settlements.read_disposition(
                        item.ticket, domain=self.domain, conn=conn, deadline=deadline,
                    )
                    assert disposition and disposition["disposition_kind"] == "live_superseded"
                    result = disposition["result"]
                    assert disposition["original_intent_committed"] is result["original_intent_committed"] is False
                    assert result["transition_id"] == item.intent.transition_id
                    assert result["request_digest"] == item.intent.request_digest
                    assert result["lease_disposition"] == "exact_original_token_absent"
                    for key in ("domain_id", "permit_id", "execution_id", "ticket_id", "run_id", "run_uuid"):
                        assert str(disposition[key]) == str(item.intent.origin[key])
                assert not settlements.cleanup_blocks_permit(
                    execution.permit_id, execution.execution_id,
                    domain=self.domain, conn=conn, deadline=deadline,
                )
                renewal = getattr(execution, "_permit_renewal", None)
                if renewal is not None:
                    assert renewal.release_confirmed and not renewal.thread.is_alive()
                leases = [lease for lease, _ in item._leases]
                leases.extend(cleanup.handle for cleanup in item._cleanups
                              if isinstance(cleanup.handle, task_gateway.OperationLease))
                for lease in leases:
                    assert lease.released
                    assert lease.join(deadline=deadline)
                    assert not lease._heartbeat_thread.is_alive()
                    cur.execute(
                        f"SELECT 1 FROM {common._table('account_operation_leases')} "
                        "WHERE run_id=%s AND lease_token=%s",
                        (lease.run_id, lease.token),
                    )
                    assert cur.fetchone() is None
            if whole_domain:
                cur.execute(
                    f"SELECT count(*) AS n FROM {permits._permit_table(self.domain.permit_schema)} "
                    "WHERE released_at IS NULL",
                )
                assert cur.fetchone()["n"] == 0
        if whole_domain:
            assert not self._cleanup_counts(deadline)
