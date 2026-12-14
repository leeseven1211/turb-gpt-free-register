"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
from dataclasses import replace
import hashlib
import json
from unittest.mock import patch
from core.operations.settlement_contracts import OperationSettlementFenced, SettlementDomain, seal_intent
from core.storage import postgres
from core.storage.operations import common, settlements
from tests.storage_support import settlement_orm_boundary as offline_orm


class PersistentSettlementIdentityBoundaryTestsPart1:
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.checkouts = []
        def forbidden_checkout(*args, **kwargs):
            self.checkouts.append((args, kwargs))
            raise AssertionError("identity rejection must occur before checkout")
        self.stack.enter_context(patch.object(postgres, "connect", side_effect=forbidden_checkout))
        self.stack.enter_context(patch.object(postgres, "database_url", side_effect=AssertionError("offline config forbidden")))
        url, operation_schema, permit_schema = "postgresql://unit.invalid/not-contacted", "s14_operation", "s14_permit"
        identity = hashlib.sha256(json.dumps([url, operation_schema, permit_schema],
            ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
        self.domain = SettlementDomain(url, operation_schema, permit_schema, identity)
        self.origin = {"domain_id": identity, "operation_schema": operation_schema, "permit_schema": permit_schema,
                       "run_id": 7, "run_uuid": "s14-run", "task_id": 8, "execution_id": "s14-execution",
                       "permit_id": "s14-permit", "ticket_id": "s14-ticket", "lease_requirement": "accountless"}

    def test_wrong_database_domain_and_schema_are_rejected_before_any_target_write(self):
        original = seal_intent(kind="terminal", origin=self.origin, payload={"status": "success"})
        cases = (
            (original, replace(self.domain, database_url="postgresql://different.invalid/not-contacted")),
            (original, replace(self.domain, permit_schema="s14_other")),
            (seal_intent(kind="terminal", origin={**self.origin, "domain_id": "wrong-domain"}, payload={"status": "success"}), self.domain),
            (seal_intent(kind="terminal", origin={**self.origin, "operation_schema": "s14_other"}, payload={"status": "success"}), self.domain),
        )
        for intent, domain in cases:
            with self.subTest(domain=domain.domain_id, origin_schema=intent.origin["operation_schema"]):
                with self.assertRaises(OperationSettlementFenced):
                    settlements.submit_intent(intent, domain=domain)
        self.assertEqual([], self.checkouts)
        self.assertIsNone(common.current_settlement_domain())

    def test_wrong_original_ticket_is_fenced_before_any_business_write(self):
        queries = []
        permit = {"permit_id": self.origin["permit_id"], "execution_id": self.origin["execution_id"],
                  "run_id": self.origin["run_id"], "released_at": None,
                  "metadata": {"settlement_ticket": {**self.origin, "ticket_id": "different-original-ticket"}}}
        class Connection:
            @property
            def connection(self):
                return self
            def __enter__(self):
                return self
            def __exit__(self, *_):
                return False
            def cursor(self, **kwargs):
                return self
            def execute(self, query, params=None):
                queries.append((str(query), params))
                if not str(query).lstrip().startswith("SELECT"):
                    raise AssertionError("identity mismatch reached a mutation")
            def fetchall(self):
                return []
            def fetchone(self):
                return permit
        intent = seal_intent(kind="terminal", origin=self.origin, payload={"status": "success"})
        with offline_orm.compiled_boundary(), patch.object(common, "_connect", return_value=Connection()):
            with self.assertRaisesRegex(OperationSettlementFenced, "original settlement ticket mismatch"):
                settlements.submit_intent(intent, domain=self.domain)
        self.assertEqual(2, len(queries))
        self.assertIn("operation_settlement_receipts", queries[0][0])
        self.assertIn("operation_execution_permits", queries[1][0])
        self.assertEqual([], self.checkouts)
