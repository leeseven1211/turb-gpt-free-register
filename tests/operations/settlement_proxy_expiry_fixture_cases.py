"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import copy
from contextlib import ExitStack, contextmanager
from datetime import datetime, timedelta
from types import SimpleNamespace
import uuid
from unittest.mock import patch
from psycopg.rows import dict_row
from core.operations import settlement
from core.operations.settlement_contracts import seal_intent
from core.proxy.provider import ProxyLease
from core.storage import postgres, records
from core.storage.operations import common, legacy_task_store, permits, settlements, store
from core.storage.proxy import leases as proxy_leases
from core.storage.proxy import pool
from tests.storage_support import proxy_expiry_snapshots as snapshots
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class ProxyExpirySettlementPostgresTestsPart1:
    """Synthetic ownership, real pool/settlement SQL, no live actor."""

    def setUp(self):
        super().setUp()
        self.assertTrue(all(value == 0 for value in settlement.active_counts().values()))
        self.assertFalse(settlement._THREAD is not None and settlement._THREAD.is_alive())
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.stack.enter_context(patch.object(legacy_task_store, "_READY_KEY", ""))
        self.stack.enter_context(patch(
            "requests.sessions.Session.request",
            side_effect=AssertionError("proxy expiry SQL cases cannot call a remote service"),
        ))
        legacy_task_store.init()
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        lifecycle.initialize_execution_permits()
        lifecycle.initialize_account_records()
        self.domain = permits._settlement_domain()
        self.owner = {
            **permits.current_owner(),
            "pid": 1073741823,
            "process_start": "proxy-expiry-sql-fixture",
        }
        self.cases = []
        self.addCleanup(self._close_originals)

    @contextmanager
    def _owner_state(self, state):
        original = permits.owner_liveness
        identity = tuple(self.owner[key] for key in ("host_id", "pid", "process_start"))

        def classify(owner):
            actual = tuple(owner.get(key) for key in ("host_id", "pid", "process_start"))
            return state if actual == identity else original(owner)

        with patch.object(permits, "owner_liveness", side_effect=classify):
            yield

    @contextmanager
    def _passive_only(self):
        with (
            patch("core.proxy.provider.release_proxy",
                  side_effect=AssertionError("recovery must not release a provider")),
            patch("core.proxy.pool.release",
                  side_effect=AssertionError("recovery must not return a pool child")),
            patch.object(pool, "release",
                         side_effect=AssertionError("recovery must not mutate the pool")),
            patch.object(proxy_leases, "release",
                         side_effect=AssertionError("recovery must not release a proxy child")),
        ):
            yield


    def _operation_resource(self, case):
        return snapshots.operation_resource(case.resource["id"])

    def _permit(self, case):
        return snapshots.execution_permit(case.origin["permit_id"])

    def _proxy_snapshot(self):
        return snapshots.proxy_state()

    def _business_snapshot(self, case):
        return snapshots.business_state(case.task["id"], case.run["id"])

    def _seed_ready_pool(self, *, ttl_seconds=1800):
        profile = "proxy-expiry-" + uuid.uuid4().hex
        slot = pool.reserve_slot(profile, "1024proxy", max_size=30, timeout=60)
        self.assertIsNotNone(slot)
        acquired = datetime.now()
        endpoint = f"192.0.2.{len(self.cases) + 1}:8080"
        anchor = ProxyLease(
            uuid.uuid4().hex, "1024proxy", f"http://{endpoint}", endpoint, acquired,
            expires_at=acquired + timedelta(seconds=ttl_seconds),
            exit_ip=f"198.51.100.{len(self.cases) + 1}", region="US",
            metadata={"persistent_lease": True},
        )
        proxy_leases.reserve_pending(
            lease_id=anchor.lease_id, provider=anchor.provider, endpoint=anchor.endpoint,
            proxy_url=anchor.proxy_url, acquired_at=acquired.isoformat(),
            expires_at=anchor.expires_at.isoformat(), purpose="pool-reserve",
        )
        proxy_leases.activate(
            lease_id=anchor.lease_id, exit_ip=anchor.exit_ip, region="US",
            expires_at=anchor.expires_at.isoformat(),
        )
        self.assertTrue(pool.publish(slot, anchor))
        return slot, anchor

    def _case(self, *, shared_pool=None, ttl_seconds=1800, min_ttl=300):
        task = store.create_runtime_task(
            task_type="plan_check", account_id=None, email="proxy-expiry@example.test",
            resource_family="proxy-expiry-sql", trigger="synthetic_proxy_expiry",
        )
        run = task["run"]
        execution_id = uuid.uuid4().hex
        self.assertTrue(store.claim_run(
            run["id"], execution_id=execution_id, worker_pid=self.owner["pid"],
        ))
        origin = {
            "version": 1, "domain_id": self.domain.domain_id,
            "operation_schema": self.domain.operation_schema,
            "permit_schema": self.domain.permit_schema,
            "task_id": task["id"], "run_id": run["id"], "run_uuid": run["run_uuid"],
            "execution_id": execution_id, "permit_id": uuid.uuid4().hex,
            "ticket_id": uuid.uuid4().hex, "owner": dict(self.owner),
            "lease_requirement": "accountless",
        }
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""INSERT INTO {permits._permit_table(self.schema)}
                (permit_id,execution_key,execution_id,run_id,task_type,owner,metadata)
                VALUES (%s,%s,%s,%s,'plan_check',%s::jsonb,%s::jsonb)""",
                (origin["permit_id"], f"operation_run:{run['id']}", execution_id, run["id"],
                 settlements._json(self.owner), settlements._json({"settlement_ticket": origin})),
            )
        slot, anchor = shared_pool or self._seed_ready_pool(ttl_seconds=ttl_seconds)
        child = pool.claim(
            slot["profile_key"], min_ttl=min_ttl, allow_reuse=True, reuse_limit=100,
            correlation={"purpose": "plan-check", "operation_task_id": task["id"],
                         "operation_run_id": run["id"]},
        )
        self.assertIsNotNone(child)
        self.assertEqual(slot["resource_id"], child.metadata["pool_resource_id"])
        self.assertEqual(anchor.lease_id, child.metadata["pool_anchor_id"])
        self.assertTrue(pool.mark_delivered(child))
        child_row = records.get_row_by(records.PROXY_LEASES, "lease_id", child.lease_id)
        binding = {
            "version": 1, "domain_id": self.domain.domain_id,
            "task_id": task["id"], "run_id": run["id"], "run_uuid": run["run_uuid"],
            "execution_id": execution_id, "provider": child.provider,
            "lease_id": child.lease_id, "pool_resource_id": slot["resource_id"],
            "pool_anchor_id": anchor.lease_id,
            "acquired_at": child_row["acquired_at"], "expires_at": child_row["expires_at"],
            "actor_scope": "owner_process",
        }
        resource = store.register_resource(
            run["id"], resource_type="proxy_lease", provider=child.provider,
            external_id=f"proxy-expiry:{execution_id}",
            detail={"execution_id": execution_id, "proxy_pool_child": binding},
        )
        case = SimpleNamespace(
            task=task, run=run, origin=origin, slot=slot, anchor=anchor, child=child,
            binding=binding, resource=resource, receipt=None, disposition=None, intent=None,
        )
        self.cases.append(case)
        return case

    def _payload(self, case):
        return {
            "resource_id": case.resource["id"], "resource_uuid": case.resource["resource_uuid"],
            "run_id": case.run["id"], "execution_id": case.origin["execution_id"],
            "external_id": case.resource["external_id"],
            "proxy_pool_child": copy.deepcopy(case.binding),
        }

    def _terminal(self, case, *, payload=None, kind="terminal"):
        case.intent = seal_intent(
            kind=kind, origin=case.origin,
            payload=({"status": "success", "message": "original confirmed synthetic result",
                      "result_summary": {"fixture_business_count": 1}}
                     if kind == "terminal" else
                     {"reason": "synthetic continuation", "delay_seconds": 60, "stage": "waiting"}),
            obligations=({
                "action_kind": "resource_release",
                "resource_identity": case.resource["resource_uuid"],
                "payload": payload if payload is not None else self._payload(case),
                "blocks_permit": True,
            },),
        )
        case.receipt = settlements.submit_intent(case.intent, domain=self.domain)
        return case.receipt

    def _orphan_disposition(self, case):
        """Start after legal independent recovery, without timing claims."""
        store.finish_run(
            case.run["id"], status="interrupted", execution_id=case.origin["execution_id"],
            message="synthetic already recovered original",
            result_summary={"outcome": "interrupted", "fixture_business_count": 1},
        )
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(
                f"""SELECT event_uuid FROM {common._table('operation_events')}
                WHERE run_id=%s AND event_type='run.interrupted' ORDER BY id DESC LIMIT 1""",
                (case.run["id"],),
            )
            event = cur.fetchone()
            self.assertIsNotNone(event)
            case.disposition = settlements.write_disposition(
                cur, ticket=case.origin,
                result={"status": "interrupted", "event_uuid": event["event_uuid"],
                        "result_summary": {"outcome": "interrupted", "fixture_business_count": 1},
                        "original_intent_committed": False,
                        "recovery_reason": "worker_exit_confirmed",
                        "resource_disposition": "cleanup_pending"},
            )
        return case.disposition
