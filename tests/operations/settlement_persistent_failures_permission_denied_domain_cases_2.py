"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
import json
from types import SimpleNamespace
from unittest.mock import patch
from psycopg import errors
from core.operations import settlement
from core.operations.settlement_contracts import SettlementDomain
from core.runtime.readiness import component_ready
from core.storage import postgres
from core.storage.operations import settlements
from tests.operations.settlement_persistent_failures_support import (
    _Admission,
    _Clock,
)


class PersistentDomainScannerFaultTestsPart1:
    def test_permission_denied_domain_scan_is_sticky_sanitized_and_not_retried(self):
        clock, admission = _Clock(), _Admission()
        domain = SettlementDomain("postgresql://unit.invalid/not-contacted", "s14_scan", "s14_scan", "s14-domain")
        attempts = []
        healthy = [False]
        def cleanup(**kwargs):
            attempts.append(kwargs)
            if not healthy[0]:
                raise errors.InsufficientPrivilege("synthetic scanner password=do-not-export")
            return None
        with ExitStack() as stack:
            for field, value in (
                ("_DOMAINS", {domain.domain_id: domain}), ("_SCAN_NEXT", {}),
                ("_SCAN_FAILURES", {}), ("_SCAN_ERROR", ""), ("_SCAN_BLOCKED", {}),
                ("_SCAN_INFLIGHT", 0), ("_ADMISSION", admission), ("_STOP", False), ("_DEADLINE", None),
            ):
                stack.enter_context(patch.object(settlement, field, value, create=True))
            stack.enter_context(patch.object(settlement, "time", clock))
            stack.enter_context(patch.object(postgres, "connect", side_effect=AssertionError("offline DB forbidden")))
            stack.enter_context(patch.object(postgres, "database_url", side_effect=AssertionError("offline config forbidden")))
            stack.enter_context(patch.object(settlements, "run_cleanup_once", side_effect=cleanup))
            settlement._scan_domains()
            self.assertEqual("settlement_storage_permission_denied", settlement.runtime_status()["cleanup_scan_error_code"])
            for _ in range(1200):
                clock.value += .05
                settlement._scan_domains()
            self.assertEqual(1, len(attempts))
            status = settlement.runtime_status()
            self.assertFalse(component_ready("settlement", status))
            self.assertNotIn("do-not-export", json.dumps(status))
            self.assertIn("settlement", admission.blocked)
            self.assertGreaterEqual(sum(status["counts"].values()), 1)
            self.assertFalse(settlement.drain_runtime(clock.value))
            # Capability verification is the original public remediation seam;
            # this offline test substitutes only that repository I/O.
            healthy[0] = True
            live_thread = SimpleNamespace(is_alive=lambda: True)
            with patch.object(settlement, "_THREAD", live_thread), \
                    patch.object(settlements, "verify_domain", return_value={"schema_version": 1}):
                self.assertTrue(settlement.start_runtime(domain=domain))
            clock.value += 10
            settlement._scan_domains()
            self.assertEqual(2, len(attempts))
            self.assertEqual("", settlement.runtime_status()["cleanup_scan_error_code"])
            self.assertNotIn("settlement", admission.blocked)
