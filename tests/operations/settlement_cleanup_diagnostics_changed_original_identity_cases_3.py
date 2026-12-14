"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.operations.settlement_contracts import OperationSettlementFenced
from core.storage import postgres
from core.storage.operations import settlements
from tests.operations.settlement_cleanup_diagnostics_support import (
    domain_for,
    job_for,
)
from tests.storage_support import settlement_orm_boundary as offline_orm


class CleanupRetryRepositoryTestsPart1:
    def test_changed_original_identity_never_rearms_a_job(self):
        domain = domain_for()
        row = job_for(domain)
        row.update(state="reconciliation_required", claim_token=None,
                   disposition={"retry_blocked": True}, last_error_code="settlement_storage_permission_denied",
                   origin={"domain_id": domain.domain_id, "run_uuid": row["run_uuid"],
                           "execution_id": row["execution_id"], "permit_id": row["permit_id"]},
                   handoff_receipt_id=row["receipt_id"])
        identity = {"cleanup_id": row["id"], **{key: row[key] for key in (
            "receipt_id", "run_uuid", "execution_id", "permit_id", "action_kind", "resource_identity")}}
        writes = []
        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def execute(self, query, parameters):
                if query.lstrip().startswith("UPDATE"):
                    writes.append(parameters)
            def fetchone(self): return dict(row)
        class Connection:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def cursor(self):
                cur = Cursor()
                cur.connection = self
                cur.rowcount = 0
                return cur
        with offline_orm.compiled_boundary(), patch.object(postgres, "connect", side_effect=AssertionError("DB forbidden")), \
                patch.object(postgres, "database_url", side_effect=AssertionError("config forbidden")), \
                patch.object(settlements._common, "_connect", return_value=Connection()):
            for field in ("receipt_id", "run_uuid", "execution_id", "permit_id", "action_kind", "resource_identity"):
                changed = {**identity, field: "foreign"}
                with self.subTest(field=field), self.assertRaises(OperationSettlementFenced):
                    settlements.retry_cleanup(domain=domain, identity=changed)
        self.assertEqual([], writes)
