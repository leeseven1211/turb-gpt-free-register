"""用结算存储替身验证检查点只随内置 Team 维护日志持久化。"""
from __future__ import annotations
from tests.storage_support import settlement_orm_boundary as offline_orm

from contextlib import ExitStack
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
import uuid

from core.operations import run_log
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import common, runtime
from core.storage.operations import settlement_cleanup_queue as queue
from core.storage.operations import settlement_receipts as receipts
from core.storage.operations import settlement_resource_cleanup as cleanup
from core.storage.operations import settlement_run_log as logs


class TeamLogSettlementTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(offline_orm.compiled_boundary())
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, '_LOG_ROOT', root))
        self.path = root / 'run.jsonl'
        self.path.write_bytes(b'{"message":"history"}\n')
        self.domain = SimpleNamespace(domain_id='local', operation_schema='test_local', permit_schema='test_local')
        self.origin = {
            'domain_id': 'local', 'run_id': 3, 'run_uuid': 'run', 'task_id': 2,
            'execution_id': 'execution', 'permit_id': 'permit', 'ticket_id': 'ticket',
            'lease_requirement': 'accountless',
        }
        self.event = uuid.uuid4().hex
        self.receipt = {
            **self.origin, 'id': 10, 'transition_kind': 'defer', 'transition_event_uuid': self.event,
        }
        connection = MagicMock()
        self.cur = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
        offline_orm.bind_cursor(self.cur)
        self.enterContext(patch.object(common, '_connect', return_value=connection))
        self.enterContext(patch.object(receipts, '_identity', return_value=self.origin))
        self.enterContext(patch.object(receipts, '_verify_domain_cur'))
        self.enterContext(patch.object(receipts, '_lock_original_managed_target', return_value=None))
        self.enterContext(patch.object(receipts, '_lock_origin'))
        permit = {'metadata': {'settlement_ticket': {'owner': {}}}}
        self.enterContext(patch.object(receipts, '_permit_fence', return_value=permit))

    def submit(self, task_type, *, kind='defer'):
        self.cur.reset_mock()
        run = {
            'id': 3, 'run_uuid': 'run', 'execution_id': 'execution', 'status': 'running',
            'task_id': 2, 'last_run_id': 3, 'task_type': task_type,
        }
        self.cur.fetchone.side_effect = [run, None, {**self.receipt, 'transition_kind': kind}]
        self.cur.fetchall.return_value = []
        custom = {
            'action_kind': 'run_log', 'resource_identity': self.event, 'blocks_permit': False,
            'payload': {'event_uuid': self.event, 'log_file': str(self.path), 'event_type': 'run.requeued'},
        }
        request = seal_intent(
            kind=kind, origin=self.origin, obligations=(custom,),
            payload={'status': 'success', 'task_type': 'team_outbox_drain', 'reason': 'waiting_remote'},
        )
        result = {
            'id': 3, 'task_id': 2, 'task_type': 'team_outbox_drain', 'log_file': str(self.path),
            'status': 'queued' if kind == 'defer' else 'success',
            'transition_event_uuid': self.event, 'transition_event_id': 6,
        }
        with ExitStack() as stack:
            stack.enter_context(patch.object(runtime, 'requeue_claimed_run', return_value=result))
            stack.enter_context(patch.object(runtime, 'finish_run', return_value=result))
            stack.enter_context(patch.object(receipts, '_read_cur', side_effect=[None, None, self.receipt]))
            receipts.submit_intent(request, domain=self.domain)
        statements = [call.args for call in self.cur.execute.call_args_list]
        self.assertTrue(offline_orm.queries_lock_original_run(statements))
        return offline_orm.cleanup_insert_observations(statements)

    def test_only_builtin_defer_receives_a_cursor_even_with_matching_custom_identity(self):
        custom, builtin = self.submit('team_outbox_drain')
        self.assertEqual({}, json.loads(custom[10]))
        self.assertNotIn(logs.TEAM_LOG_CURSOR, json.loads(builtin[8]))
        cursor = json.loads(builtin[10])[logs.TEAM_LOG_CURSOR]
        self.assertEqual(self.event, cursor['event_uuid'])
        self.assertEqual(self.receipt['id'], cursor['receipt_id'])
        self.assertEqual(self.path.stat().st_size, cursor['offset'])

    def test_terminal_without_fresh_uuid_and_other_tasks_do_not_skip_old_records(self):
        self.path.write_text(json.dumps({'event_uuid': self.event}) + '\n')
        for task_type, kind in (('team_join', 'defer'), ('team_outbox_drain', 'terminal')):
            with self.subTest(task_type=task_type, kind=kind), \
                    patch.object(receipts, 'capture_team_log', side_effect=AssertionError), \
                    patch.object(run_log, 'append') as append:
                _, builtin = self.submit(task_type, kind=kind)
                self.assertEqual({}, json.loads(builtin[10]))
                offline_orm.execute_log_cleanup({
                    'action_kind': 'run_log', 'payload': builtin[8], 'disposition': builtin[10],
                    'resource_identity': self.event, 'blocks_permit': False, 'receipt_id': 10,
                }, domain=self.domain)
                append.assert_not_called()

    def test_retry_and_manual_rearm_keep_original_position_and_drop_old_retry_flags(self):
        detail = logs.capture_team_log(self.receipt, self.path)
        job = {
            **self.origin, 'id': 12, 'receipt_id': 10, 'action_kind': 'run_log',
            'resource_identity': self.event, 'claim_token': 'claim', 'disposition': detail,
            'origin': self.origin, 'handoff_receipt_id': 10,
        }
        self.cur.fetchone.return_value = {'id': 12}
        for blocked in (False, True):
            state = 'reconciliation_required' if blocked else 'pending'
            offline_orm.complete_log_cleanup(job, domain=self.domain, disposition=state, error_code='failure',
                                    detail={'retry_blocked': blocked})
            saved = offline_orm.saved_cleanup_detail(self.cur.execute.call_args.args[1])
            self.assertEqual({**detail, 'retry_blocked': blocked}, saved)
            job.update(disposition=saved, state=state, claim_token=None, last_error_code='failure')
        self.cur.fetchone.side_effect = [job, {'id': 12}]
        with patch.object(queue, '_verify_domain_identity'):
            queue.retry_cleanup(domain=self.domain, identity=queue._cleanup_identity(job))
        rearmed = offline_orm.saved_cleanup_detail(self.cur.execute.call_args.args[1])
        self.assertEqual({**detail, 'retry_blocked': False, 'explicit_retry': True,
                          'previous_error_code': 'failure'}, rearmed)
