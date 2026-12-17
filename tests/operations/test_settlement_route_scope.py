"""代理结算必须先确认原资源，再允许同资源族的其他账号认领。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.accounts.operation_routes import own_account_route
from core.operations import settlement, task_gateway
from core.storage.operations import settlements, store
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase


class RouteScopeTests(SettlementClaimReadinessCase):
    def finish_with_routes(self, execution, count=1):
        def callback():
            handler = task_gateway.OperationHandlerContext(
                execution.claimed_run, execution_id=execution.execution_id,
            )
            handler.acquire_lease(scope_kind="final")
            for _ in range(count):
                route = SimpleNamespace(provider="synthetic", lease=None, release=Mock(return_value=True))
                self.routes.append(own_account_route(handler, route, purpose="test"))
            return handler.finish(status="success")

        self.routes = []
        result = task_gateway.execute_admitted(execution, callback)
        self.assertEqual("success", result["status"])

    def test_pending_physical_or_durable_release_keeps_gate_closed(self):
        candidate = self.create_run(1)
        for step in ("mark_cleanup_handoff", "run_cleanup_once"):
            with self.subTest(step=step), patch.object(settlement, "_scan_domains"):
                with self.pending_settlement(settlements, step, "resource_pending",
                                             transition=self.finish_with_routes) as original:
                    self.assertTrue(self.routes[0].release_confirmed)
                    self.assertIsNone(settlement.responsibility(original)._account_scope)
                    self.assertIn("settlement", settlement._ADMISSION.reasons())
                    self.assert_queued(candidate)

    def test_two_confirmed_routes_admit_other_account_before_remaining_receipt_jobs(self):
        candidate, other_family = self.create_run(1), self.create_run(2, "other")
        actual_cleanup = settlements.run_cleanup_once
        original_permit, steps, resume = [None], [0], [False]

        def pause_remaining_jobs(**kwargs):
            if original_permit[0] is None:
                original_permit[0] = kwargs.get("permit_id")
            if kwargs.get("permit_id") == original_permit[0]:
                if steps[0] >= 2 and not resume[0]:
                    return None
                steps[0] += 1
            return actual_cleanup(**kwargs)

        with patch.object(settlement, "_scan_domains"), \
                patch.object(settlements, "cleanup_receipt_blocking", return_value=None), patch.object(
            settlements, "run_cleanup_once", pause_remaining_jobs,
        ), self.pending_settlement(
            settlements, "cleanup_blocks_permit", "resource_pending",
            transition=lambda execution: self.finish_with_routes(execution, count=2),
        ) as original:
            try:
                item = settlement.responsibility(original)
                self.assertFalse(original.released)
                self.assertTrue(item._durable_pending)
                self.assertEqual(0, item.attempts)
                self.assertTrue(all(route.release_confirmed for route in self.routes))
                jobs = settlements.pending_cleanup(domain=original.settlement_domain)
                pending = [job["action_kind"] for job in jobs if job["permit_id"] == original.permit_id]
                self.assertIn("dependency_ready", pending)
                self.assertNotIn("resource_release", pending)
                self.assertEqual(("settlement_scope",), settlement._ADMISSION.reasons())
                self.probe(200)
                self.assert_queued(self.create_run(0))
                self.assert_queued(other_family)
                other = task_gateway.admit_operation_run(candidate)
                self.assertTrue(other, other.blocked_by)
                result = task_gateway.execute_admitted(other.context, lambda: self.finish(other.context))
                self.assertEqual("success", result["status"])
            finally:
                resume[0] = True
        self.fixture.wait_for_execution_released(other.context)
        for route in self.routes:
            route.route.release.assert_called_once()

    def test_one_cleanup_round_finishes_blocking_jobs_before_permit_release(self):
        actual_progress = settlement._progress
        rounds = {}

        def observe_progress(item):
            if (item.callback_exited and item._receipt is not None and not item.inflight
                    and not item.released and item.next_attempt <= settlement.time.monotonic()):
                key = item.execution.permit_id
                rounds[key] = rounds.get(key, 0) + 1
            return actual_progress(item)

        for resources in (0, 1, 3):
            with self.subTest(resources=resources), patch.object(settlement, "_progress", observe_progress), \
                    self.pending_settlement(
                        settlement, "_release_execution", "permit_pending",
                        transition=lambda execution: self.finish_with_routes(execution, count=resources),
                    ) as original:
                jobs = settlements.pending_cleanup(domain=original.settlement_domain)
                remaining = [job for job in jobs if job["permit_id"] == original.permit_id]
                self.assertFalse(any(job["blocks_permit"] for job in remaining))
                self.assertTrue(all(job["action_kind"] == "run_log" for job in remaining))
                self.assertEqual(1, rounds[original.permit_id])
                self.assertFalse(original.released)
        self.fixture.close()
        self.assertEqual([], settlements.pending_cleanup(domain=original.settlement_domain))

    def test_new_resource_revokes_scope_before_permit_release(self):
        candidate = self.create_run(1)
        with self.pending_settlement(settlement, "_release_execution", "permit_pending",
                                     transition=self.finish_with_routes) as original:
            self.assertEqual(("settlement_scope",), settlement._ADMISSION.reasons())
            resource = store.register_resource(original.claimed_run["id"], resource_type="browser",
                                               external_id="late-browser")
            try:
                self.assertIsNone(settlement.responsibility(original)._account_scope)
                self.assert_queued(candidate)
            finally:
                self.assertTrue(store.release_resource(resource["id"]))

    def test_proof_lost_during_snapshot_keeps_other_account_queued(self):
        candidate = self.create_run(1)
        original_probe = settlements.account_tail_isolated
        verified = []

        def stale_snapshot(ticket, **kwargs):
            result = original_probe(ticket, **kwargs)
            if result:
                verified.append(ticket["run_id"])
                with settlement.resource_change(ticket["run_id"], domain=kwargs["domain"]):
                    pass
            return result

        with patch.object(settlements, "account_tail_isolated", stale_snapshot), self.pending_settlement(
            settlements, "cleanup_blocks_permit", "resource_pending", transition=self.finish_with_routes,
        ) as original:
            self.assertEqual([original.claimed_run["id"]], verified)
            self.assertIsNone(settlement.responsibility(original)._account_scope)
            self.assert_queued(candidate)

    def test_scope_read_failure_does_not_stop_original_resource_cleanup(self):
        candidate = self.create_run(1)
        with patch.object(settlements, "account_tail_isolated", side_effect=TimeoutError()), self.pending_settlement(
            settlements, "cleanup_blocks_permit", "resource_pending", transition=self.finish_with_routes,
        ) as original:
            item = settlement.responsibility(original)
            self.assertEqual("settlement_storage_unavailable", item._scope_error)
            self.assertIsNone(item._account_scope)
            self.assert_queued(candidate)
        self.assertTrue(original.released)
        self.probe(200)
