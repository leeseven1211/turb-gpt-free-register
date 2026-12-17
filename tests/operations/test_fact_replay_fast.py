"""事实重放按同批同代的已对齐来源分流，差异与更正继续完整同步。"""
from unittest.mock import patch

from core.storage.operations import projection
from tests.storage_support import fact_replay_fast as facts, operations_projection_records as records
from tests.storage_support import projection_replay_fencing, registration_live_projection as live
from tests.storage_support import registration_source_fence as fence
from tests.storage_support.account_statement_capture import observe_statements
from tests.support_pg import PostgresTestCase


class FactReplayFastTests(PostgresTestCase):
    def setUp(self):
        projection_replay_fencing.initialize()

    def test_same_batch_settled_and_running_replay_has_constant_statement_count(self):
        targets = facts.prepare('success', 'partial_success', 'failed', 'running')
        with patch.object(projection, 'sync_registration_job', wraps=projection.sync_registration_job) as sync:
            facts.enqueue(*targets)
            self.assertEqual(len(targets), live.replay_once())
            self.assertEqual({target.run for target in targets}, {row['run_id'] for row in records.projected_events()})
            baseline = facts.versions()
            facts.enqueue(targets[0])
            with observe_statements() as single:
                self.assertEqual(1, live.replay_once())
            facts.enqueue(*targets)
            with observe_statements() as several:
                self.assertEqual(len(targets), live.replay_once())
            self.assertEqual(single.call_count, several.call_count)
            self.assertEqual(baseline, facts.versions())
            sync.assert_not_called()

    def test_mixed_replay_only_falls_back_on_changed_or_unconfirmed_targets(self):
        stable, identity, action, pending, state, reason = facts.prepare(
            'success', 'success', 'success', 'failed', 'running', 'failed',
        )
        facts.alter_sources(identity=identity, action=action, pending=pending, state=state)
        fence.change_source_reason(reason.source_run)
        facts.enqueue(stable, identity, action, pending, state, reason)
        with patch.object(projection, 'sync_registration_job', wraps=projection.sync_registration_job) as sync:
            self.assertEqual(6, live.replay_once())
        self.assertCountEqual([identity.job, action.job, pending.job, state.job, reason.job],
                              [call.args[0] for call in sync.call_args_list])
        self.assertEqual('twofa_retry', records.projection_task(action.task)['next_actions'][0]['action'])
        self.assertEqual('request_unknown', records.projection_task(state.task)['target_status'])
        self.assertEqual('request_unknown', records.projection_run(reason.run)['result_summary']['outcome'])
        self.assertEqual([], live.pending_rows())

    def test_missing_and_corrected_progress_are_fenced_by_claim_generation(self):
        missing, wrong = facts.prepare('success', 'running')
        expected = facts.progress_messages()
        self.assertEqual(2, len(expected))
        facts.break_events(missing, wrong)
        broken = facts.progress_messages()
        self.assertNotEqual(expected, broken)
        facts.enqueue(missing, wrong)
        old = facts.claim()
        live.expire_pending_leases()
        current = facts.claim()
        with patch.object(projection, 'sync_registration_job', wraps=projection.sync_registration_job) as sync:
            self.assertEqual(set(), facts.replay_claim(old))
            self.assertEqual(broken, facts.progress_messages())
            self.assertEqual({row['id'] for row in current}, facts.replay_claim(current))
            self.assertEqual(expected, facts.progress_messages())
            sync.assert_not_called()

    def test_busy_source_leaves_bulk_read_before_individual_sync(self):
        stable, busy = facts.prepare('success', 'running')
        facts.enqueue(stable, busy)
        with facts.block_source(busy), patch.object(projection, 'sync_registration_job') as sync:
            self.assertEqual(2, live.replay_once())
            sync.assert_called_once_with(busy.job)

    def test_legacy_json_and_blank_dates_do_not_block_other_facts(self):
        stable, blank, account, cause, flag, old_steps = facts.prepare(
            'success', 'failed', 'success', 'failed', 'success', 'running',
        )
        facts.set_legacy_fields(blank_time=blank, encoded_account=account, encoded_cause=cause,
                                derived_flag=flag, old_steps=old_steps)
        facts.enqueue(stable, blank, account, cause, flag, old_steps)
        with patch.object(projection, 'sync_registration_job', wraps=projection.sync_registration_job) as sync:
            self.assertEqual(6, live.replay_once())
        self.assertCountEqual([blank.job, account.job, cause.job, flag.job],
                              [call.args[0] for call in sync.call_args_list])
        self.assertEqual('request_unknown', records.projection_run(cause.run)['result_summary']['outcome'])

    def test_new_email_match_after_bulk_read_rolls_back_and_rechecks(self):
        target, = facts.prepare('failed')
        facts.enqueue(target)
        with facts.insert_account_before_commit(target), patch.object(
            projection, 'sync_registration_job', wraps=projection.sync_registration_job,
        ) as sync:
            self.assertEqual(1, live.replay_once())
            sync.assert_called_once_with(target.job)
        self.assertIsNotNone(records.projection_task(target.task)['account_id'])
        self.assertEqual('account_available', records.projection_task(target.task)['target_status'])
        self.assertEqual([], live.pending_rows())
