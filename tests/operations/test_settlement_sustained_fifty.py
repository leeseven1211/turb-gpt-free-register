"""真实 PostgreSQL、真实调度和结算验证队列充足时持续补满 50。"""
import json
import os
import time
from threading import Event, Thread
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.accounts.operation_routes import own_account_route
from core.bulk_operations import service
from core.operations import settlement, task_gateway
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.operations.settlement_saturation_metrics import SaturationMeter
from tests.storage_support import bulk_lifecycle_facts
from tests.storage_support.settlement_saturation import prepare_batch, read_batch_facts, read_queue_size


class _SyntheticRoute:
    provider = "synthetic"
    lease = None

    def release(self, **_kwargs):
        return True


class SustainedFiftyTests(SettlementClaimReadinessCase):
    def test_full_queue_refills_fifty_while_many_accounts_settle(self):
        total = 250
        self.enterContext(patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}))
        self.fixture.timeout = 60
        bulk_lifecycle_facts.reset_bulk_readiness()
        bulk_lifecycle_facts.initialize_bulk_store()
        batch_id, accounts = prepare_batch(total)
        positions = {account: index for index, account in enumerate(accounts)}
        meter, stop, abort = SaturationMeter(total), Event(), Event()
        errors = []

        def pending_count():
            counts = settlement.active_counts()
            return sum(counts[key] for key in ("settlement_pending", "resource_pending", "permit_pending"))

        def handler(context):
            meter.start(context.run_id, context.account_id, pending_count())
            try:
                context.acquire_lease(scope_kind="final")
                route = own_account_route(context, _SyntheticRoute(), purpose="test", actor_scope="owner_process")
                # 每个账号从自己的开始时刻计时，不等待其他账号凑满并发。
                abort.wait(8 + .4 * (positions[context.account_id] % 5))
                route.release()
            finally:
                meter.end(context.run_id)
            return {"status": "success", "message": "合成业务执行完成"}

        def observe_supply():
            next_progress = time.monotonic() + 10
            try:
                while not stop.is_set():
                    meter.sample_tails(pending_count(), read_queue_size(batch_id))
                    if time.monotonic() >= next_progress:
                        with meter.condition:
                            print("持续并发进度 " + json.dumps({
                                "started": len(meter.starts), "completed": len(meter.ends),
                                "business": len(meter.starts) - len(meter.ends),
                                "peak": meter.peak,
                            }), flush=True)
                        next_progress = time.monotonic() + 10
                    for item in service.worker_status()["workers"].values():
                        if item.get("error_code"):
                            errors.append(item["error_code"])
                            stop.set()
                    stop.wait(.1)
            except BaseException as error:
                errors.append(type(error).__name__)
                stop.set()

        for name in ("_OPERATION_HANDLERS", "_OPERATION_HANDLER_ALLOWLISTS", "_DISPATCH_HANDLERS",
                     "_DISPATCH_CAPACITY_HANDLERS", "_OPERATION_ACTIONS", "_OPERATION_ACTION_SOURCES"):
            self.enterContext(patch.dict(getattr(task_gateway, name), {}))
        task_gateway.register_operation_handler("plan_check", handler, source_systems=None)
        feeder = Thread(target=observe_supply, name="saturation-observer", daemon=True)
        report = {}
        try:
            self.assertTrue(service.start_workers())
            self.assertTrue(task_gateway.start_dispatcher())
            feeder.start()
            deadline = time.monotonic() + 150
            with meter.condition:
                while len(meter.ends) < total and not errors and time.monotonic() < deadline:
                    meter.condition.wait(.1)
            report = meter.snapshot()
            report["supply_errors"] = list(errors)
            print("持续50并发验收 " + json.dumps(report, ensure_ascii=False), flush=True)
        finally:
            stop.set()
            try:
                if not service.stop_workers(timeout=30):
                    errors.append("批次协调器未退出")
                if feeder.is_alive():
                    feeder.join(15)
                if feeder.is_alive():
                    errors.append("批次供给未退出")
            finally:
                try:
                    if not task_gateway.stop_dispatcher(timeout=15):
                        errors.append("任务派发未退出")
                finally:
                    if report.get("completed") != total:
                        abort.set()
                    try:
                        for future in tuple(self.fixture.futures):
                            try:
                                future.result(timeout=60)
                            except BaseException as error:
                                errors.append(type(error).__name__)
                    finally:
                        task_gateway.unregister_operation_handler("plan_check")
        try:
            self.fixture.close()
        finally:
            # 清理超时也保留独立落库事实，不能只留下业务回调完成数。
            facts = read_batch_facts(batch_id)
            print("持续50并发落库 " + json.dumps(facts, ensure_ascii=False), flush=True)
        self.assertFalse(errors)
        self.assertFalse(report["errors"])
        self.assertEqual(total, report["completed"])
        self.assertEqual(50, report["peak_business"])
        self.assertGreaterEqual(report["steady_seconds"], 20)
        self.assertGreaterEqual(report["steady_mean_business"], 47.5)
        self.assertGreaterEqual(len(report["restored_full_groups"]), 3)
        self.assertLessEqual(report["refill_seconds"]["p95"], 1)
        self.assertGreaterEqual(report["max_parallel_tails"], 3)
        self.assertGreaterEqual(report["started_while_other_accounts_settling"], 20)
        self.assertGreaterEqual(report["started_while_at_least_three_accounts_settling"], 10)
        self.assertGreaterEqual(report["steady_queue_min"], 1)
        self.assertEqual({"success": total}, facts["run_states"])
        self.assertEqual(total, facts["runs"])
        self.assertEqual(total, facts["permits"])
        self.assertLessEqual(facts["peak_permits"], 50)
        for field in ("active_permits", "active_leases", "unreleased_resources", "requeues", "cleanup_retries"):
            self.assertEqual(0, facts[field], field)
        self.assertEqual({"done"}, set(facts["cleanup_states"]))
        self.assertEqual(3, len(facts["scope_limits"]))
        self.assertTrue(all(row["limit_snapshot"] == 50 for row in facts["scope_limits"]))
        self.assertGreaterEqual(facts["resources"], total)
        self.assertLessEqual(facts["terminal_to_release_seconds"]["p95"], 1)
