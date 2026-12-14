"""真实代理进程三种终态清理窗口的业务验收。"""
from __future__ import annotations
from datetime import datetime
import signal
import time
import uuid
from core.storage.operations import permits, settlements
from tests.operations.proxy_process_protocol import WINDOWS, _read, _write, _wait_file, _sources
from tests.storage_support.operations_proxy_process import original_permit as _permit, original_resource as _resource, original_business as _business, shared_proxy_snapshot as _proxy_rows, original_cleanup_jobs as _jobs
from tests.operations.proxy_process_actors import _drain
from tests.storage_support.operations_proxy_process import release_owned_permit


class ProxyProcessReconciliationCases:
    def _run(self, window):
        self.assertIn(window, WINDOWS)
        profile = f"proxy-process-{uuid.uuid4().hex}"
        original_process, original_dir = self._start("original", {
            "window": window, "profile": profile,
        })
        original = _wait_file(original_dir / "gate.json", process=original_process)
        self._alive(original_process, original["owner"])
        successor_process, successor_dir = self._start("successor", {"profile": profile})
        successor = _wait_file(successor_dir / "gate.json", process=successor_process)
        self._alive(successor_process, successor["owner"])
        self.assertNotEqual(original["origin"]["run_id"], successor["origin"]["run_id"])
        self.assertNotEqual(original["binding"]["lease_id"], successor["binding"]["lease_id"])
        self.assertEqual(original["binding"]["pool_anchor_id"], successor["binding"]["pool_anchor_id"])
        self.assertEqual(original["binding"]["pool_resource_id"], successor["binding"]["pool_resource_id"])
        before_business = _business(original)
        successor_before = {"business": _business(successor), "permit": _permit(successor["origin"]),
                            "resource": _resource(successor)}
        before_proxy = _proxy_rows()
        _write(self.artifacts / "before-kill.json", {
            "original": original, "business": before_business,
            "resource": _resource(original), "permit": _permit(original["origin"]),
            "proxy": before_proxy, "successor": successor_before,
        })
        self.assertEqual(1, len(before_business["receipts"]))
        self.assertEqual("success", before_business["runs"][0]["status"])
        self.assertEqual(1, before_business["runs"][0]["result_summary"]["fixture_business_count"])
        self.assertTrue(all(job["state"] == "pending" for job in _jobs(original)))
        if window == "resource_confirmed":
            self.assertEqual("released", _resource(original)["state"])
        else:
            self.assertIn(_resource(original)["state"], {"acquired", "reconciliation_required"})
        if window == "child_expires":
            self.assertGreater(datetime.fromisoformat(original["binding"]["expires_at"]), datetime.now())
        self.assertFalse(release_owned_permit(original["origin"], self.schema))
        self._alive(original_process, original["owner"])
        killed_at = time.monotonic()
        original_process.send_signal(signal.SIGKILL)
        self.assertEqual(-signal.SIGKILL, original_process.wait(timeout=10))
        self.assertEqual("exited", permits.owner_liveness(original["owner"]))
        _write(original_dir / "exit.json", {
            "owner": original["owner"], "actual_returncode": original_process.returncode,
            "reaped": True, "formal_sigkill": True, "killed_monotonic": killed_at,
        })
        _write(self.artifacts / "after-death.json", {
            "business": _business(original), "resource": _resource(original),
            "permit": _permit(original["origin"]), "proxy": _proxy_rows(),
            "successor": {"business": _business(successor), "permit": _permit(successor["origin"]),
                          "resource": _resource(successor)},
        })
        replacement_process, replacement_dir = self._start("replacement", {"original": original})
        started = _wait_file(replacement_dir / "started.json", process=replacement_process)
        self._alive(replacement_process, started["owner"])
        _write(replacement_dir / "go.json", {"parent_confirmed_physical_identity": True})
        self.assertEqual(0, replacement_process.wait(timeout=45))
        result = _read(replacement_dir / "result.json")
        self.assertEqual(replacement_process.pid, result["owner"]["pid"])
        self.assertEqual(started["owner"], result["owner"])
        self.assertEqual("exited", permits.owner_liveness(result["owner"]))
        _write(replacement_dir / "exit.json", {
            "owner": result["owner"], "actual_returncode": replacement_process.returncode,
            "reaped": True, "formal_sigkill": False,
        })
        self.assertEqual("released", _resource(original)["state"])
        self.assertIsNotNone(_permit(original["origin"])["released_at"])
        self.assertTrue(all(job["state"] in {"done", "superseded"} for job in _jobs(original)))
        self.assertEqual(before_business, _business(original))
        self.assertEqual(before_proxy, _proxy_rows())
        self.assertEqual(successor_before, {
            "business": _business(successor), "permit": _permit(successor["origin"]),
            "resource": _resource(successor),
        })
        self._alive(successor_process, successor["owner"])
        _write(self.artifacts / "after-reconcile.json", {
            "business": _business(original), "resource": _resource(original),
            "permit": _permit(original["origin"]), "proxy": _proxy_rows(),
            "successor": {"business": _business(successor), "permit": _permit(successor["origin"]),
                          "resource": _resource(successor)},
        })
        self.assertEqual({"callback_count": 1, "remote_count": 0},
                         _read(original_dir / "business.json"))
        self.assertEqual([], result["forbidden_calls"])
        if window == "child_expires":
            observations = _read(replacement_dir / "cleanup-observations.json")
            expires_at = datetime.fromisoformat(original["binding"]["expires_at"])
            self.assertTrue(any(
                datetime.fromisoformat(sample["observed_at"]) < expires_at
                and sample["resource_state"] != "released" and sample["permit_blocked"]
                for sample in observations
            ), "must observe the exact unexpired child blocking passive reconciliation")
            self.assertGreaterEqual(datetime.fromisoformat(observations[-1]["observed_at"]), expires_at)
        for _ in range(2):
            self.assertIsNone(settlements.run_cleanup_once(
                domain=permits._settlement_domain(), permit_id=original["origin"]["permit_id"],
                execution_id=original["origin"]["execution_id"],
            ))
            self.assertTrue(release_owned_permit(original["origin"], self.schema))
        self.assertEqual(before_business, _business(original))
        self.assertEqual(before_proxy, _proxy_rows())
        _write(successor_dir / "finish.json", {"reason": "normal_successor_finish_after_acceptance"})
        self.assertEqual(0, successor_process.wait(timeout=15))
        self.assertTrue((successor_dir / "normal-finish.json").exists())
        self.assertEqual("exited", permits.owner_liveness(successor["owner"]))
        _drain(successor, directory=successor_dir)
        self.assertIsNotNone(_permit(successor["origin"])["released_at"])
        source_after = _sources()
        self.assertEqual(_read(self.artifacts / "source-before.json"), source_after)
        self.assertEqual(original["source"], source_after)
        self.assertEqual(result["source"], source_after)
        _write(self.artifacts / "source-after.json", source_after)
        _write(self.artifacts / "result.json", {
            "window": window, "accepted": True, "already_committed_terminal_receipt": True,
            "original_exit": -9, "replacement_exit": 0, "successor_exit": 0,
            "no_receipt_orphan_900_tested": False, "sql_ack_loss_tested": False,
            "source_before_after_equal": True,
        })


    def test_original_child_return_committed_before_operation_resource_confirmation(self):
        self._run("child_released")


    def test_unreturned_original_child_expires_naturally_and_preserves_shared_successor(self):
        self._run("child_expires")


    def test_operation_resource_confirmation_committed_before_cleanup_job_confirmation(self):
        self._run("resource_confirmed")
