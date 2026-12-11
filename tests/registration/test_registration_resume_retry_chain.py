"""继续注册子任务的身份校验、批量投影及任务中心入口回归。"""
import copy
import logging
import unittest
from unittest.mock import Mock, patch

from flask import Flask

from core.registration import retry_projection, retry_reads
from core.registration import service as svc
from core.storage import registration as store
from webui import runtime
from webui.routes import operations


def facts():
    root = {'id': 21, 'attempt_id': 70, 'account_id': 44, 'status': 'partial_success',
            'email': 'pending@example.test', 'email_source': 'icloud_hide'}
    child = dict(root, id=22, root_job_id=21, parent_job_id=21, job_type='registration_resume')
    account = {'id': 44, 'email': root['email'], 'access_token': '', 'extra_json': {
        'registration_checkpoint': 'email_verification_pending', 'account_password': 'test-password'}}
    attempt = {'id': 70, 'source_root_job_id': 21, 'account_id': 44, 'email_snapshot': root['email'],
               'checkpoint': 'postprocessing', 'target_status': 'email_verification_pending', 'remote_identity_state': 'confirmed'}
    return root, child, account, attempt


class ResumeRetryChainTests(unittest.TestCase):
    @staticmethod
    def _client():
        app = Flask('resume-retry-route')
        app.register_blueprint(operations.create_operations_blueprint(
            runtime.WebUIContext(app, logging.getLogger('tests.test_registration_resume_retry_chain'))
        ))
        return app.test_client()

    @staticmethod
    def _task():
        return {'id': 9, 'task_type': 'registration_resume', 'source_system': 'registration_chains',
                'source_id': '21:registration_resume', 'status': 'partial_success',
                'target_status': 'email_verification_pending',
                'next_actions': [{'action': 'registration_resume', 'source_job_id': 22}]}

    def test_list_and_detail_expose_actual_service_retry_decision(self):
        client = self._client()
        for allowed in (True, False):
            root, child, account, attempt = facts()
            if not allowed:
                account['extra_json']['account_password'] = ''
            with self.subTest(allowed=allowed), \
                 patch.object(operations.operation_task_store, 'list_tasks', side_effect=lambda **kw: {'items': [self._task()]}), \
                 patch.object(operations.operation_task_store, 'list_batches', return_value=[]), \
                 patch.object(operations.operation_task_store, 'get_task', side_effect=lambda *a, **kw: self._task()), \
                 patch.object(retry_projection, '_retry_jobs_by_ids', side_effect=lambda ids: {i: {21: root, 22: child}[i] for i in ids}), \
                 patch.object(retry_reads, '_retry_jobs_by_ids', return_value={21: root}), \
                 patch.object(svc.db, 'get_successful_retries_for_jobs', return_value={}), \
                 patch.object(svc.db, 'get_accounts_for_jobs', return_value={22: account}), \
                 patch.object(store, 'get_attempts_for_root_jobs', return_value={21: attempt}):
                listing = client.get('/api/operations')
                detail = client.get('/api/operations/9')
            self.assertEqual(listing.status_code, 200)
            self.assertEqual(detail.status_code, 200)
            for task in (listing.get_json()['items'][0], detail.get_json()['task']):
                self.assertEqual(task['retryable'], allowed)
                self.assertEqual(bool(task['next_actions']), allowed)
                if allowed:
                    self.assertEqual(task['next_actions'][0]['source_job_id'], 22)
                else:
                    self.assertIn('密码', task['retry_reason'])

    def test_single_and_bulk_routes_resume_child_with_original_identity(self):
        client = self._client()
        root, child, account, attempt = facts()
        executor = Mock()
        with patch.object(operations.operation_task_store, 'get_task', side_effect=lambda *a, **kw: self._task()), \
             patch.object(operations.operation_task_store, 'get_action_tasks_many', return_value={9: self._task()}), \
             patch('core.bulk_operations.service.retry_managed_task', return_value=None), \
             patch.object(svc.db, 'get_job', side_effect=lambda ident: {21: root, 22: child}.get(ident)), \
             patch.object(svc.db, 'get_successful_retry_for_job', return_value=None), \
             patch.object(svc, '_account_for_job', return_value=account), \
             patch.object(svc, '_enrich_account_registration_state', side_effect=lambda x: x), \
             patch.object(svc, '_read_linked_attempt_for_job', return_value=(attempt, False)), \
             patch.object(retry_reads, '_retry_jobs_by_ids', return_value={21: root}), \
             patch.object(svc, '_prefetch_retry_facts', return_value={
                 22: svc._RetryFacts(source=child, root=root, source_attempt=attempt,
                                     root_attempt=attempt, account=account),
             }), \
             patch('core.storage.registration.bulk_retry.admit', return_value={
                 22: ({'id': 23, 'log_file': '/tmp/resume-test.log'}, True),
             }) as admit, \
             patch.object(svc.db, 'create_retry_job', return_value=({'id': 23, 'log_file': '/tmp/resume-test.log'}, True)) as create, \
             patch.object(svc, '_enqueue_job', new=executor), \
             patch.object(svc, 'configure_submission_workers'), \
             patch.object(svc, 'start_dispatcher'), \
             patch.object(svc, 'notify_dispatch'):
            single = client.post('/api/operations/9/retry')
            bulk = client.post('/api/operations/bulk', json={'action': 'retry', 'task_ids': [9]})
        self.assertEqual(single.status_code, 200)
        self.assertTrue(single.get_json()['ok'])
        self.assertEqual(bulk.status_code, 200)
        self.assertEqual(bulk.get_json()['accepted_count'], 1)
        create.assert_called_once()
        self.assertEqual(create.call_args.args, (22,))
        self.assertEqual(create.call_args.kwargs['account_id'], 44)
        self.assertEqual(create.call_args.kwargs['email'], root['email'])
        [plan] = admit.call_args.args[0]
        self.assertEqual(plan.source_id, 22)
        self.assertEqual(plan.account_id, 44)
        self.assertEqual(plan.email, root['email'])

    def test_child_partial_and_unknown_can_resume_with_matching_root(self):
        root, child, account, attempt = facts()
        for status in ('failed', 'partial_success', 'request_unknown', 'manual_reconcile', 'interrupted'):
            with self.subTest(status=status):
                info = svc._build_retry_info(dict(child, status=status), account=account,
                    successful_retry=None, attempt=attempt, root_job=root)
                self.assertTrue(info['retryable'])
                self.assertEqual(info['retry_action'], 'registration_resume')

    def test_identity_and_terminal_fences_are_preserved(self):
        for mutation in ('missing_root', 'root_id', 'root_email', 'root_attempt', 'child_email',
                         'child_attempt', 'password', 'account_id', 'deactivated', 'active'):
            with self.subTest(mutation=mutation):
                root, child, account, attempt = facts()
                if mutation == 'missing_root': root = None
                if mutation == 'root_id': root['id'] = 999
                if mutation == 'root_email': root['email'] = 'other@example.test'
                if mutation == 'root_attempt': root['attempt_id'] = 999
                if mutation == 'child_email': child['email'] = 'other@example.test'
                if mutation == 'child_attempt': child['attempt_id'] = 999
                if mutation == 'password': account['extra_json']['account_password'] = ''
                if mutation == 'account_id': account['id'] = 999
                if mutation == 'deactivated': attempt['target_status'] = 'deactivated'
                if mutation == 'active': child['status'] = 'running'
                info = svc._build_retry_info(child, account=account, successful_retry=None, attempt=attempt, root_job=root)
                self.assertFalse(info['retryable'])

    def test_missing_or_unreadable_root_fails_closed(self):
        _, child, account, attempt = facts()
        for failure in (False, True):
            with self.subTest(failure=failure), \
                 patch.object(svc.db, 'get_successful_retry_for_job', return_value=None), \
                 patch.object(svc, '_account_for_job', return_value=account), \
                 patch.object(svc, '_read_linked_attempt_for_job', return_value=(attempt, False)), \
                 patch.object(retry_reads, '_retry_jobs_by_ids', return_value={}, side_effect=OSError('测试读取失败') if failure else None):
                self.assertFalse(svc.get_retry_info(child)['retryable'])

    def test_successful_descendant_prevents_redundant_resume(self):
        root, child, account, attempt = facts()
        info = svc._build_retry_info(child, account=account, successful_retry={'id': 23}, attempt=attempt, root_job=root)
        self.assertFalse(info['retryable'])
        self.assertIn('#23', info['retry_reason'])

    def test_single_and_bulk_use_same_real_root(self):
        root, child, account, attempt = facts()
        with patch.object(svc.db, 'get_successful_retry_for_job', return_value=None), \
             patch.object(svc, '_account_for_job', return_value=account), \
             patch.object(svc, '_read_linked_attempt_for_job', return_value=(attempt, False)), \
             patch.object(retry_reads, '_retry_jobs_by_ids', return_value={21: root}) as roots:
            single = svc.get_retry_info(child)
            roots.assert_called_once_with([21])
        with patch.object(svc.db, 'get_successful_retries_for_jobs', return_value={}), \
             patch.object(svc.db, 'get_accounts_for_jobs', return_value={22: account, 23: account}), \
             patch.object(store, 'get_attempts_for_root_jobs', return_value={21: attempt}), \
             patch.object(retry_reads, '_retry_jobs_by_ids', return_value={21: root}) as roots:
            bulk = svc.get_retry_info_bulk([child, dict(child, id=23)])
            roots.assert_called_once_with([21])
        self.assertEqual(single, bulk[22])
        self.assertTrue(bulk[23]['retryable'])

    def test_child_retry_reaches_executor_without_new_identity(self):
        root, child, account, attempt = facts()
        executor = Mock()
        with patch.object(svc.db, 'get_job', side_effect=lambda ident: {21: root, 22: child}.get(ident)), \
             patch.object(svc.db, 'get_successful_retry_for_job', return_value=None), \
             patch.object(svc, '_account_for_job', return_value=account), \
             patch.object(svc, '_enrich_account_registration_state', side_effect=lambda x: x), \
             patch.object(svc, '_read_linked_attempt_for_job', return_value=(attempt, False)), \
             patch.object(retry_reads, '_retry_jobs_by_ids', return_value={21: root}), \
             patch.object(svc.db, 'create_retry_job', return_value=({'id': 23, 'log_file': '/tmp/resume-test.log'}, True)) as create, \
             patch.object(svc, '_enqueue_job', new=executor):
            result = svc.retry_job(22, registration_driver='roxy')
        self.assertTrue(result['ok'])
        self.assertEqual(result['retry_action'], 'registration_resume')
        self.assertEqual(create.call_args.args, (22,))
        self.assertEqual(create.call_args.kwargs['email'], root['email'])
        self.assertEqual(create.call_args.kwargs['account_id'], 44)
        executor.assert_called_once()

    def test_terminal_job_with_active_worker_cannot_create_or_enqueue_retry(self):
        root, child, account, attempt = facts()
        child['status'] = 'failed'
        executor = Mock()
        with patch.object(svc, '_ACTIVE_JOBS', {22}), \
             patch.object(svc.db, 'get_job', side_effect=lambda ident: {21: root, 22: child}.get(ident)), \
             patch.object(svc.db, 'get_successful_retry_for_job', return_value=None), \
             patch.object(svc, '_account_for_job', return_value=account), \
             patch.object(svc, '_enrich_account_registration_state', side_effect=lambda x: x), \
             patch.object(svc, '_read_linked_attempt_for_job', return_value=(attempt, False)), \
             patch.object(retry_reads, '_retry_jobs_by_ids', return_value={21: root}), \
             patch.object(svc.db, 'create_retry_job', return_value=({'id': 23, 'log_file': '/tmp/resume-test.log'}, True)) as create, \
             patch.object(svc, '_enqueue_job', new=executor):
            result = svc.retry_job(22, registration_driver='roxy')
        self.assertFalse(result['ok'])
        self.assertEqual(result['status'], 409)
        self.assertIn('原任务仍在收口', result['error'])
        create.assert_not_called()
        executor.assert_not_called()

    def test_deactivated_terminal_worker_allows_existing_identity_retry(self):
        from core.registration import debug as registration_debug

        root, child, account, attempt = facts()
        child['status'] = 'failed'
        executor = Mock()
        with patch.object(svc, '_ACTIVE_JOBS', {22}), \
             patch.object(svc, '_STOP_EVENTS', {}), \
             patch.object(registration_debug, 'deactivate_for_job'), \
             patch.object(svc.db, 'get_job', side_effect=lambda ident: {21: root, 22: child}.get(ident)), \
             patch.object(svc.db, 'get_successful_retry_for_job', return_value=None), \
             patch.object(svc, '_account_for_job', return_value=account), \
             patch.object(svc, '_enrich_account_registration_state', side_effect=lambda x: x), \
             patch.object(svc, '_read_linked_attempt_for_job', return_value=(attempt, False)), \
             patch.object(retry_reads, '_retry_jobs_by_ids', return_value={21: root}), \
             patch.object(svc.db, 'create_retry_job', return_value=({'id': 23, 'log_file': '/tmp/resume-test.log'}, True)) as create, \
             patch.object(svc, '_enqueue_job', new=executor):
            svc._deactivate_job(22)
            result = svc.retry_job(22, registration_driver='roxy')
        self.assertTrue(result['ok'])
        self.assertEqual(result['retry_action'], 'registration_resume')
        self.assertEqual(create.call_args.args, (22,))
        self.assertEqual(create.call_args.kwargs['email'], root['email'])
        self.assertEqual(create.call_args.kwargs['account_id'], 44)
        executor.assert_called_once_with(23, account_task_id=None)

    def test_running_job_without_local_worker_still_cannot_retry(self):
        _, child, account, _ = facts()
        child['status'] = 'running'
        executor = Mock()
        with patch.object(svc, '_ACTIVE_JOBS', set()), \
             patch.object(svc.db, 'get_job', return_value=child), \
             patch.object(svc, '_account_for_job', return_value=account), \
             patch.object(svc, '_enrich_account_registration_state', side_effect=lambda x: x), \
             patch.object(svc.db, 'create_retry_job') as create, \
             patch.object(svc, '_enqueue_job', new=executor):
            result = svc.retry_job(22)
        self.assertFalse(result['ok'])
        self.assertEqual(result['status'], 409)
        create.assert_not_called()
        executor.assert_not_called()

    def test_task_center_hides_rejected_actions_and_preserves_unrelated_tasks(self):
        task = {'id': 9, 'task_type': 'registration_resume', 'source_system': 'registration_chains',
                'source_id': '21:registration_resume', 'status': 'partial_success', 'target_status': 'email_verification_pending',
                'next_actions': [{'action': 'registration_resume', 'source_job_id': 22}]}
        root, child, _, _ = facts()
        for allowed in (False, True):
            item = copy.deepcopy(task)
            with patch.object(retry_projection, '_retry_jobs_by_ids', return_value={22: child}), \
                 patch.object(retry_projection, 'get_retry_info_bulk', return_value={22: {'retryable': allowed, 'retry_action': 'registration_resume', 'retry_reason': '校验结果'}}):
                svc.attach_registration_resume_retry_info([item])
            self.assertEqual(bool(item['next_actions']), allowed)
            self.assertEqual(item['retryable'], allowed)
        completed = dict(task, target_status='completed', next_actions=[{'action': 'codex_retry'}])
        before = copy.deepcopy(completed)
        svc.attach_registration_resume_retry_info([completed])
        self.assertEqual(completed, before)

    def test_account_available_task_refreshes_stale_followup_actions(self):
        task = dict(self._task(), target_status='account_available',
                    next_actions=[{'action': 'twofa_retry', 'source_job_id': 22}])
        _, child, _, _ = facts()
        with patch.object(retry_projection, '_retry_jobs_by_ids', return_value={22: child}), \
             patch.object(retry_projection, 'get_retry_info_bulk', return_value={22: {
                 'retryable': False,
                 'retry_reason': '账号配置已齐，无需补跑',
                 'display_status': 'success',
             }}) as retry_info:
            svc.attach_registration_resume_retry_info([task])
        retry_info.assert_called_once()
        self.assertEqual([], task['next_actions'])
        self.assertFalse(task['retryable'])
        self.assertEqual('账号配置已齐，无需补跑', task['retry_reason'])
