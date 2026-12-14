"""持久交接测试共用的离线存储和运行角色。"""
from __future__ import annotations
import copy
from contextlib import contextmanager, nullcontext
from pathlib import Path
import threading
import types
import unittest
from unittest.mock import Mock, patch
import uuid
from config import email as email_config
from core.email.email_butler import manual_import as manual
from core.email.email_butler import manual_import_v2 as manual_v2
from core.maintenance import sentinel
from core.runtime import process
from core.storage import postgres
from core.storage.email import butler_manual_imports as store
from core.storage.email import butler_import_work, local_imports, butler_identity_reads
from core.storage.operations import runtime as operations
from core.storage.operations import sentinel_checks as queue
from core.operations.task_gateway import OperationResult
from tests.storage_support.ancillary_faults import offline_import_admission


class Records(types.ModuleType):
    def __init__(self):
        super().__init__("core.storage.records")
        for name in ("EMAIL_BUTLER_IMPORT_BATCHES", "EMAIL_BUTLER_IMPORT_ITEMS", "EMAIL_BUTLER_IMPORT_PREVIEWS",
                     "EMAIL_INBOX_PROFILES", "EMAIL_BUTLER_POOL", "ACCOUNTS", "EMAIL_ADDRESS_ALLOCATIONS",
                     "LOCAL_EMAIL_CLAIMS", "EMAIL_BUTLER_CLAIM_INTENTS"):
            setattr(self, name, name)
        self.rows = {}
        self.events = []
        self.current = None

    @contextmanager
    def transaction(self):
        previous, old = copy.deepcopy(self.rows), self.current
        conn = object()
        self.current = conn
        self.events.append(("begin", conn))
        try:
            yield conn
        except BaseException:
            self.rows = previous
            raise
        else:
            self.events.append(("commit", conn))
        finally:
            self.current = old

    def advisory_xact_lock(self, conn, key):
        if conn is not self.current:
            raise AssertionError("advisory lock must use current transaction")
        self.events.append(("lock", key, conn))

    def insert_row(self, spec, values, *, conn=None):
        rows = self.rows.setdefault(spec, {})
        identifier = max(rows, default=0) + 1
        rows[identifier] = {"id": identifier, **copy.deepcopy(values)}
        self.events.append(("insert", spec, conn))
        return identifier

    def insert_many(self, conn, spec, rows):
        if conn is not self.current or conn is None:
            raise AssertionError("批量写入必须沿用创建批次的事务")
        return [self.get_row(spec, self.insert_row(spec, row, conn=conn), conn=conn) for row in rows]

    def get_row(self, spec, identifier, *, conn=None):
        return copy.deepcopy(self.rows.get(spec, {}).get(identifier))

    def get_row_by(self, spec, field, value, *, conn=None, **kw):
        return next((copy.deepcopy(row) for row in self.rows.get(spec, {}).values() if row.get(field) == value), None)

    def list_rows(self, spec, *, where="", params=(), conn=None, order_by="", limit=None, **kw):
        rows = list(self.rows.get(spec, {}).values())
        if spec == self.EMAIL_BUTLER_IMPORT_ITEMS and params:
            rows = [r for r in rows if r.get("batch_id") == params[0]]
        if spec == self.EMAIL_BUTLER_IMPORT_BATCHES:
            if "dispatch_requested" in where:
                rows = [r for r in rows if r.get("dispatch_requested") is True and r["status"] not in {"cancelled", "completed"}]
            elif where == "status = %s":
                rows = [r for r in rows if r["status"] == params[0]]
        return copy.deepcopy(rows[:limit] if limit else rows)

    def patch_row(self, spec, identifier, changes, *, conn=None):
        self.rows[spec][identifier].update(copy.deepcopy(changes))
        self.events.append(("patch", spec, conn, copy.deepcopy(changes)))
        return True

    def claim_row(self, spec, identifier, *, changes, guard="", guard_params=(), conn=None):
        row = self.rows[spec][identifier]
        if "status <> 'cancelled'" in guard and row["status"] == "cancelled":
            return False
        if "worker_execution_id" in guard and row.get("worker_execution_id") != guard_params[0]:
            return False
        if "dispatch_requested" in guard and row.get("dispatch_requested") is not True:
            return False
        self.patch_row(spec, identifier, changes, conn=conn)
        return True


class HandoffFixture(unittest.TestCase):
    def setUp(self):
        self.records = Records()
        self.role = "web"
        self.open = False
        self.manual, self.v2, self.store = manual, manual_v2, store
        self.sentinel, self.operations, self.queue = sentinel, operations, queue
        self.concurrency = types.SimpleNamespace(
            owner_liveness=lambda owner: "exited",
            ConcurrencyStoreUnavailable=type("ConcurrencyStoreUnavailable", (Exception,), {}),
            ConcurrencyPolicyError=type("ConcurrencyPolicyError", (Exception,), {}),
            AdmissionResult=lambda **kw: types.SimpleNamespace(context=None, **kw),
            admission_transaction=self.records.transaction,
            admission_scope=lambda: offline_import_admission(self.records),
            active_execution_keys=lambda **kw: (),
            try_admit_and_claim=Mock(side_effect=AssertionError("unexpected permit acquisition")),
            execution_scope=lambda ctx: nullcontext(),
            release_execution=Mock(),
        )
        self.api = types.SimpleNamespace(
            normalize_base=lambda base: base,
            me=Mock(return_value={"client_id": "fixture-client", "permissions": ["*"], "allowed_services": ["openai"]}),
            availability=Mock(return_value={"service": "openai", "available": 2}),
            create_lease=Mock(side_effect=AssertionError("request must not allocate")),
            get_lease=Mock(), list_leases=Mock(),
            ButlerV2Error=type("ButlerV2Error", (Exception,), {}),
        )
        self.imports = types.SimpleNamespace(
            _fixed_butler_profile=lambda conn, **kw: {"id": 17},
            butler_forward_address=lambda value: value,
        )
        self.gateway = types.SimpleNamespace(
            OperationResult=OperationResult,
            register_operation_handler=Mock(), notify_dispatch=Mock(),
            register_operation_actions=Mock(), default_operation_terminate=Mock(),
            default_operation_cancel=Mock(return_value={"accepted": True}),
            submit_durable_operation=Mock(return_value={"accepted": True, "task_id": 11, "run_id": 19, "status": "queued"}),
            _execute_operation_handler=Mock(side_effect=AssertionError("request must not execute")),
        )
        self.assetcheck = lambda status, reason=None, artifact=None: types.SimpleNamespace(
            status=status, reason=reason, artifact=artifact)
        for guard in (
            patch.object(postgres, "connect", side_effect=AssertionError("real database forbidden")),
            patch.object(process, "get_runtime_context", side_effect=lambda: types.SimpleNamespace(mode=self.role, executes=self.role != "web")),
            patch.object(process, "execution_admitted", side_effect=lambda: self.open and self.role in {"worker", "combined"}),
            patch.object(email_config, "EMAIL_BUTLER_API_BASE", "https://butler.invalid/v2"),
            patch.object(email_config, "EMAIL_BUTLER_API_KEY", "fixture"),
            patch("core.storage.email.collections.insert_many", self.records.insert_many),
            patch.object(store, "record_store", self.records),
            patch.object(butler_import_work, "records", self.records),
            patch.object(butler_import_work, "insert_many", self.records.insert_many),
            patch.object(local_imports, "_fixed_butler_profile", self.imports._fixed_butler_profile),
            patch.object(manual, "concurrency", self.concurrency),
            patch.object(manual, "current_owner", return_value={"pid": 123, "process_start": "fixture"}),
            patch.object(manual, "_DISPATCH_STOP", threading.Event()),
            patch.object(manual, "_DISPATCH_WAKE", threading.Event()),
            patch.object(manual, "_DISPATCH_THREAD", None),
            patch.object(manual, "_BATCH_THREADS", {}),
            patch.object(manual, "_FINISHED_BATCH_EXECUTIONS", set()),
            patch.object(manual, "_OWNER_RELEASE_PENDING", {}),
            patch.object(manual, "_DISPATCH_ERROR", None),
            patch.object(manual_v2, "concurrency", self.concurrency),
            patch.object(manual_v2, "v2", self.api),
            patch.object(sentinel, "task_gateway", self.gateway),
            patch.object(sentinel, "_SERVICE", None),
            patch.object(sentinel, "_SERVICE_INSTANCES", {}),
            patch.object(sentinel, "_CACHE_DIRECTORY", None),
            patch.object(sentinel, "SentinelAssetManager", side_effect=lambda path: types.SimpleNamespace(cache_dir=Path(path))),
            patch.object(queue, "active_check", return_value=None),
            patch.object(queue, "request_check", side_effect=lambda key, create: create(object())),
            patch.object(operations, "retry_runtime_task", return_value={"id": 23, "task_id": 11}),
        ):
            guard.start()
            self.addCleanup(guard.stop)

    def create_batch(self):
        preview = self.manual.preview({"provider": "icloud_hme", "count": 2})
        request = {"preview_token": preview["preview_token"], "request_id": str(uuid.uuid4())}
        with patch.object(threading, "Thread", side_effect=AssertionError("Web must not start a thread")):
            batch = self.manual.create(request)
        return batch, request

    def sentinel_service(self):
        manager = types.SimpleNamespace(cache_dir=Path("/fixture/stable/cache"))
        service = self.sentinel.SentinelMaintenanceService(
            manager=manager, builtin_path="/fixture/builtin.js", builtin_version="fixture",
            executor=Mock(side_effect=AssertionError("request must not dispatch")))
        service._load_local = Mock()
        service._lease = Mock(side_effect=AssertionError("request must not acquire a file lease"))
        service._external_running = Mock(return_value=False)
        service._persist_check = Mock()
        return service
