"""Team 受理以真实隔离 PostgreSQL 核对 Task、outbox 和回执的原子边界。"""
from unittest.mock import patch

from core.storage import postgres, records
from core.storage.operations import store as operations
from core.storage.teams import repository
from core.teams import service
from tests.support_pg import PostgresTestCase


class TeamWorkUnitTransactionTests(PostgresTestCase):
    def setUp(self):
        operations.reset_ready()
        operations.init()
        repository.init()
        self.account = self.seed(records.ACCOUNTS, [{"email": "scope-manager@example.test"}])[0]
        self.payload = {"manager_account_id": str(self.account)}

    def counts(self):
        names = ('team_binding_probes', 'operation_tasks', 'operation_runs',
                 'team_outbox', 'team_request_receipts')
        with postgres.connect() as connection:
            return [connection.execute(f'SELECT count(*) FROM {postgres.qualified(name)}').fetchone()[0]
                    for name in names]

    def test_failed_request_receipt_rolls_back_probe_task_run_and_outbox(self):
        with patch.object(repository, 'save_request_receipt', side_effect=RuntimeError('合成回执失败')):
            with patch('core.operations.task_gateway.notify_dispatch') as dispatch:
                with self.assertRaisesRegex(RuntimeError, '合成回执失败'):
                    service.start_probe(self.payload, 'scope-rollback-request')
                dispatch.assert_not_called()
        self.assertEqual(self.counts(), [0, 0, 0, 0, 0])

    def test_repeated_request_reuses_all_rows_and_wakes_only_after_first_commit(self):
        with patch('core.operations.task_gateway.notify_dispatch') as dispatch:
            first = service.start_probe(self.payload, 'scope-repeated-request')
            self.assertEqual(service.start_probe(self.payload, 'scope-repeated-request'), first)
            dispatch.assert_called_once_with()
        self.assertEqual(self.counts(), [1, 1, 1, 1, 1])
