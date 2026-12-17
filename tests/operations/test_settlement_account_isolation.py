"""在真实认领事务中，暂停一个账号的结算，核对其他账号能否开工。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from functools import partial
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.accounts.operation_routes import own_account_route
from core.bulk_operations import service
from core.operations import concurrency, settlement, task_gateway
from core.storage.operations import bulk, permits, settlements, store
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import bulk_lifecycle_facts, bulk_record_facts


class AccountIsolationTests(SettlementClaimReadinessCase):
    @contextmanager
    def pending_without_scan(self, *args, **kwargs):
        # 故障断言期间暂停独立扫描，恢复后由真实扫描器归还非阻塞日志义务。
        with ExitStack() as scanning:
            scanning.enter_context(patch.object(settlement, "_scan_domains"))
            with self.pending_settlement(*args, **kwargs) as original:
                try:
                    yield original
                finally:
                    scanning.close()

    def test_batch_expansion_replenishes_queue_during_other_account_handoff(self):
        bulk_lifecycle_facts.reset_bulk_readiness()
        bulk_lifecycle_facts.initialize_bulk_store()
        accounts = bulk_record_facts.seed_accounts([
            {"email": "original@example.test", "access_token": "isolated-value", "status": "success"},
            {"email": "expand@example.test", "access_token": "isolated-value", "status": "success"},
        ])
        self.account_ids[0] = accounts[0]
        settings = {"config_revision": "test-v1", "effective_settings": {}}
        with patch("core.bulk_operations.catalog.capture_settings", return_value=settings):
            selection = bulk.create_selection(
                request_key="expand-selection", source={"kind": "ids", "ids": accounts},
                operation_key="plan_check", parameters={}, config_revision="test-v1",
                config_snapshot={"auto_refresh_at_enabled": False, "config_snapshot_revision": 1},
            )
            freeze_account_selection(selection["id"])
            batch = bulk.create_batch(
                request_key="expand-batch", selection_id=selection["id"], selection_revision=1,
                operation_key="plan_check", parameters={}, config_revision="test-v1", max_concurrency=50,
            )
        with self.pending_without_scan(
            settlements, "mark_cleanup_handoff", "resource_pending", transition=self.finish_routes,
        ) as original:
            for reason in ("draining", "settlement"):
                settlement._ADMISSION.block(reason)
                try:
                    self.assertEqual(0, service.run_once("expand"))
                finally:
                    settlement._ADMISSION.unblock(reason)
            self.assertGreater(service.run_once("expand"), 0)
            runs = store.list_dispatchable_runs(limit=10, task_types=("plan_check",))
            self.assertCountEqual([(batch["id"], account) for account in accounts],
                                  [(run["batch_id"], run["account_id"]) for run in runs])
            candidates = {run["account_id"]: run for run in runs}
            self.assert_queued(candidates[accounts[0]])
            other = task_gateway.admit_operation_run(candidates[accounts[1]])
            self.assertTrue(other, other.blocked_by)
            result = task_gateway.execute_admitted(other.context, lambda: self.finish(other.context))
            self.assertEqual("success", result["status"])
            self.assertTrue(permits.validate(original.permit_id, original.execution_id))
        self.fixture.wait_for_execution_released(other.context)

    def finish_routes(self, execution, *, held=False):
        def callback():
            handler = task_gateway.OperationHandlerContext(
                execution.claimed_run, execution_id=execution.execution_id,
            )
            handler.acquire_lease(scope_kind="final")
            self.routes = []
            for index in range(2):
                route = SimpleNamespace(provider="synthetic", lease=None, release=Mock(return_value=True))
                owned = own_account_route(handler, route, purpose="test", actor_scope="owner_process")
                self.routes.append(owned)
                if not held or index == 0:
                    owned.release()
            return handler.finish(status="success")

        result = task_gateway.execute_admitted(execution, callback)
        self.assertEqual("success", result["status"])

    def exercise_other_account(self, original, candidate):
        if settlement.responsibility(original).receipt is not None:
            self.assert_queued(self.create_run(0))
        self.assert_queued(self.create_run(2, "other"))
        other = task_gateway.admit_operation_run(candidate)
        self.assertTrue(other, other.blocked_by)
        self.assertEqual(("settlement_scope",), settlement._ADMISSION.reasons())
        result = task_gateway.execute_admitted(other.context, lambda: self.finish(other.context))
        self.assertEqual("success", result["status"])
        self.assertTrue(permits.validate(original.permit_id, original.execution_id))
        return other.context

    def test_other_account_starts_while_terminal_receipt_is_being_submitted(self):
        candidate = self.create_run(1)
        with self.pending_settlement(settlements, "submit_intent", "settlement_pending",
                                     transition=self.finish_routes) as original:
            self.assertTrue(settlement.responsibility(original).callback_active)
            other = self.exercise_other_account(original, candidate)
        self.fixture.wait_for_execution_released(other)

    def test_other_account_starts_while_owned_route_is_being_released(self):
        candidate = self.create_run(1)
        with self.pending_without_scan(
            settlement, "_run_cleanups", "resource_pending",
            transition=partial(self.finish_routes, held=True),
        ) as original:
            self.assertFalse(self.routes[-1].release_confirmed)
            other = self.exercise_other_account(original, candidate)
        self.fixture.wait_for_execution_released(other)
        for route in self.routes:
            route.route.release.assert_called_once()

    def check_pending_release(self, step):
        candidate = self.create_run(1)
        with self.pending_without_scan(
            settlements, step, "resource_pending", transition=self.finish_routes,
        ) as original:
            self.assertTrue(all(route.release_confirmed for route in self.routes))
            self.assertTrue(settlements.cleanup_blocks_permit(
                original.permit_id, original.execution_id, domain=original.settlement_domain,
            ))
            other = self.exercise_other_account(original, candidate)
        self.fixture.wait_for_execution_released(other)

    def test_other_account_starts_while_release_handoff_is_pending(self):
        self.check_pending_release("mark_cleanup_handoff")

    def test_other_account_starts_while_release_jobs_wait_for_confirmation(self):
        self.check_pending_release("run_cleanup_once")

    def test_dispatch_skips_same_account_and_starts_two_other_callbacks(self):
        resume = Event()
        ready = {self.create_run(index)["id"]: Event() for index in (1, 2)}

        def handler(run_id):
            ready[run_id].set()
            if not resume.wait(5):
                raise AssertionError("派发回调等待超时")
            return self.finish(concurrency.current_execution())

        handlers = {"plan_check": (handler, None)}
        with self.pending_without_scan(
            settlements, "mark_cleanup_handoff", "resource_pending", transition=self.finish_routes,
        ) as original, patch.object(task_gateway, "_run_handler_snapshot", return_value=(handlers, {})):
            same = self.create_run(0)
            try:
                self.assertEqual(2, task_gateway.dispatch_registered_once())
                self.assertTrue(all(event.wait(2) for event in ready.values()))
                self.assertTrue(permits.validate(original.permit_id, original.execution_id))
                self.assertEqual("queued", store.get_run(same["id"])["status"])
                self.assertEqual(["running", "running"], [store.get_run(key)["status"] for key in ready])
            finally:
                resume.set()
            for future in tuple(self.fixture.futures):
                self.assertEqual("success", future.result(timeout=5)["status"])
        for run_id in ready:
            self.fixture.wait_for_run_released(run_id)

    def test_new_unrelated_resource_revokes_route_isolation(self):
        candidate = self.create_run(1)
        with self.pending_without_scan(
            settlements, "mark_cleanup_handoff", "resource_pending", transition=self.finish_routes,
        ) as original:
            self.assertEqual(("settlement_scope",), settlement._ADMISSION.reasons())
            resource = store.register_resource(original.claimed_run["id"], resource_type="browser",
                                               external_id="late-browser")
            try:
                self.assertIn("settlement", settlement._ADMISSION.reasons())
                self.assert_queued(candidate)
            finally:
                self.assertTrue(store.release_resource(resource["id"]))

    def test_finished_tail_during_recheck_no_longer_blocks_candidate(self):
        candidate = self.create_run(1)
        scopes = ({"kind": "account", "key": f"{candidate['account_id']}:openai_interactive", "limit": 1},)
        entered, resume = Event(), Event()
        actual = settlements.account_tail_isolated

        def wait_for_release(*args, **kwargs):
            entered.set()
            if not resume.wait(5):
                raise AssertionError("原执行未及时归还许可")
            return actual(*args, **kwargs)

        with ThreadPoolExecutor(1) as pool:
            try:
                with self.pending_settlement(settlement, "_release_execution", "permit_pending",
                                             transition=self.finish_routes):
                    with patch.object(settlements, "account_tail_isolated", wait_for_release):
                        check = pool.submit(settlement.claim_allowed, f"operation_run:{candidate['id']}",
                                            scopes, conn=None)
                        self.assertTrue(entered.wait(2))
            finally:
                resume.set()
            self.assertTrue(check.result(timeout=2))
