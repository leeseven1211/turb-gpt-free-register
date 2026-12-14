"""真实代理进程验收的进程所有权与失败保留保护。"""
from __future__ import annotations
import subprocess
from core.storage.operations import common, permits
from tests.support_settlement import NativeSettlementAbort
from tests.operations.proxy_process_protocol import _RETAINED_PROCESS_FIXTURES, _read, _write
from tests.storage_support.operations_proxy_process import original_permit as _permit, original_resource as _resource, original_business as _business, shared_proxy_snapshot as _proxy_rows, owned_process_snapshot
from tests.operations.proxy_process_actors import _drain


class OwnedProxyProcessCases:
    def _install_owned_cleanup(self):
        self._owned_processes = []
        self._owned_closed = False
        self._owned_cleanup_error = None
        self._owned_blocked_dependencies = []
        test_class = type(self)
        if "_owned_proxy_fixtures" not in test_class.__dict__:
            test_class._owned_proxy_fixtures = []
        test_class._owned_proxy_fixtures.append(self)

        def schema_guard():
            for owner in test_class._owned_proxy_fixtures:
                if (not owner._owned_closed or owner._owned_blocked_dependencies
                        or id(owner) in _RETAINED_PROCESS_FIXTURES):
                    raise NativeSettlementAbort(
                        "owned proxy process/permit cleanup incomplete; schema cleanup refused",
                    )

        test_class._native_settlement_before_schema_use = staticmethod(schema_guard)

        def after_run(stack, directory):
            if self._owned_closed and not self._owned_blocked_dependencies:
                return
            directory._finalizer.detach()
            self._owned_retained_export_scope = (stack, directory)
            _RETAINED_PROCESS_FIXTURES[id(self)] = self
            raise NativeSettlementAbort(
                "owned proxy process/permit cleanup incomplete; schema and artifacts retained",
            )

        self._native_settlement_after_run = after_run
        original_add_cleanup = self.addCleanup

        def guarded_cleanup(function, *args, **kwargs):
            def after_owned_cleanup():
                try:
                    self._close_owned()
                except BaseException:
                    self._owned_blocked_dependencies.append((function, args, kwargs))
                    raise
                return function(*args, **kwargs)
            return after_owned_cleanup

        self._cleanups[:] = [
            (guarded_cleanup(function, *args, **kwargs), (), {})
            for function, args, kwargs in self._cleanups
        ]

        def add_cleanup(function, *args, **kwargs):
            original_add_cleanup(guarded_cleanup(function, *args, **kwargs))

        self.addCleanup = add_cleanup
        original_add_cleanup(self._close_owned)


    def _owned_database_snapshot(self):
        return owned_process_snapshot(self.schema)


    def _close_owned_peer(self, entry):
        process, directory, role = entry["process"], entry["directory"], entry["role"]
        gate_path = directory / ("started.json" if role == "replacement" else "gate.json")
        gate = _read(gate_path) if gate_path.exists() else None
        owner = (gate or {}).get("owner")
        if owner is not None:
            if (owner["pid"] != process.pid
                    or owner["process_start"] != entry["process_start"]):
                raise AssertionError("owned cleanup child identity differs from the captured spawn")
        was_running = process.poll() is None
        fallback = False
        if was_running and role == "successor" and gate is not None:
            self._alive(process, owner)
            if not (directory / "finish.json").exists():
                _write(directory / "finish.json", {"reason": "owned_failure_cleanup"})
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        if process.poll() is None:
            if (not entry["process_start"]
                    or permits._process_start(process.pid) != entry["process_start"]):
                raise AssertionError("owned cleanup refused an unverified process signal")
            process.kill()
            process.wait(timeout=10)
            fallback = True
        process.wait(timeout=0)
        if owner is not None and permits.owner_liveness(owner) != "exited":
            raise AssertionError("owned cleanup has not proven original process exit")
        receipt = {
            "role": role, "pid": process.pid, "process_start": entry["process_start"],
            "actual_returncode": process.returncode, "reaped": True,
            "was_running_at_cleanup": was_running, "fallback_sigkill": fallback,
            "acceptance_gate_kill": False,
        }
        _write(directory / "owned-cleanup-exit.json", receipt)
        return receipt


    def _close_owned(self):
        if self._owned_closed:
            return
        if self._owned_cleanup_error is not None:
            raise AssertionError("owned cleanup remains unconfirmed; exact schema retained")
        peers = []
        before = None
        try:
            # Preserve source/schema/log overrides until every actual actor
            # has exited and every original native permit has closed.
            for entry in reversed(self._owned_processes):
                peers.append(self._close_owned_peer(entry))
            before = self._owned_database_snapshot()
            known = {
                (entry["process"].pid, entry["process_start"]): entry
                for entry in self._owned_processes
                if entry["role"] in {"original", "successor"}
            }
            for permit in before["permits"]:
                owner = permit["owner"]
                entry = known.get((owner.get("pid"), owner.get("process_start")))
                if entry is None:
                    raise AssertionError("owned schema contains an unaccounted native permit")
                gate_path = entry["directory"] / "gate.json"
                if not gate_path.exists():
                    raise AssertionError("claimed native owner has no saved exact resource gate")
                identity = _read(gate_path)
                origin = identity["origin"]
                ticket = common._decode(permit["metadata"])["settlement_ticket"]
                if (ticket != origin or permit["permit_id"] != origin["permit_id"]
                        or permit["execution_id"] != origin["execution_id"]
                        or owner != identity["owner"]):
                    raise AssertionError("failure cleanup cannot bind the exact original ticket")
                business_before = _business(identity)
                if len(business_before["receipts"]) != 1:
                    raise AssertionError("failure cleanup has no original committed terminal receipt")
                proxy_before = _proxy_rows()
                _drain(identity, directory=entry["directory"])
                if (business_before != _business(identity) or proxy_before != _proxy_rows()
                        or _resource(identity)["state"] != "released"
                        or _permit(origin)["released_at"] is None):
                    raise AssertionError("failure cleanup altered original business or proxy facts")
            after = self._owned_database_snapshot()
            if (any(row["released_at"] is None for row in after["permits"])
                    or any(row["state"] != "released" for row in after["resources"])
                    or any(row["state"] not in {"done", "superseded"} for row in after["cleanup"])
                    or any(row["status"] in {"queued", "running", "cancelling", "settling",
                                             "stopping", "waiting"} for row in after["runs"])):
                raise AssertionError("owned schema still holds active original responsibility")
            _write(self.artifacts / "owned-cleanup.json", {
                "closed": True, "retained_for_diagnosis": False,
                "peers": peers, "before": before, "after": after,
            })
            self._owned_closed = True
        except BaseException as exc:
            self._owned_cleanup_error = type(exc).__name__
            _write(self.artifacts / "owned-cleanup.json", {
                "closed": False, "retained_for_diagnosis": True, "schema": self.schema,
                "peers": peers, "before": before, "error_type": type(exc).__name__,
                "schema_cleanup_refused": True,
            })
            raise
