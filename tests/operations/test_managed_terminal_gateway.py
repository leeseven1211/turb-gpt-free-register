"""真实批次、网关和原生集合终态闭环；栅栏仅用于有限语义验收。"""
import json
import os
from threading import Barrier, Event, Lock
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.accounts.operation_routes import own_account_route
from core.bulk_operations import service
from core.operations import permit_handoff_batch, task_gateway
from core.operations.native_terminal_submit import NativeTerminalSubmit
from core.storage.operations import permits, settlements
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import bulk_lifecycle_facts
from tests.storage_support.settlement_saturation import prepare_batch, read_batch_facts


class _SyntheticRoute:
    provider = 'synthetic'
    lease = None

    def release(self, **_kwargs):
        return True


class ManagedTerminalGatewayTests(SettlementClaimReadinessCase):
    def test_eight_real_handlers_batch_terminal_ack_and_return_every_permit(self):
        total = 8
        self.enterContext(patch.dict(os.environ, {'TURB_CONFIG_ENCRYPTION_KEY': Fernet.generate_key().decode()}))
        self.fixture.timeout = 60
        bulk_lifecycle_facts.reset_bulk_readiness()
        bulk_lifecycle_facts.initialize_bulk_store()
        batch_id, _accounts = prepare_batch(total)
        ready, releasing, completed, lock = Barrier(total), Barrier(total), Event(), Lock()
        errors, groups, scalar_submits, release_groups, releases = [], [], [], [], []
        arrived, finished = set(), set()
        original_batch, original_release = settlements.submit_managed_terminals, permits.release
        original_release_many, original_queue = permits.release_handoffs, permit_handoff_batch._submit

        def submit(intents, **kwargs):
            results = original_batch(intents, **kwargs)
            with lock:
                groups.append({'size': len(intents),
                    'receipts': sum(isinstance(row, dict) and 'receipt' in row for row in results),
                    'fallbacks': sum(isinstance(row, dict) and row.get('fallback') is True for row in results)})
            return results

        original_scalar = NativeTerminalSubmit.__call__

        def scalar_submit(submitter, intent, deadline):
            result = original_scalar(submitter, intent, deadline)
            with lock:
                scalar_submits.append({
                    'transition_id': intent.transition_id,
                    'request_digest': intent.request_digest,
                })
            return result

        def release(*args, **kwargs):
            released = original_release(*args, **kwargs)
            if released:
                with lock:
                    releases.append(kwargs.get('handoff_ticket') is not None)
            return released

        def release_many(requests, **kwargs):
            results = original_release_many(requests, **kwargs)
            with lock:
                release_groups.append(len(requests))
                releases.extend(row['state'] == 'released' for row in results)
            return results

        def queued_release(request):
            # 仅有限语义样板：真实 lease/renewal/actor 退出后同时到达，不作为吞吐证据。
            releasing.wait(30)
            return original_queue(request)

        def handler(context):
            try:
                context.acquire_lease(scope_kind='final')
                route = own_account_route(context, _SyntheticRoute(), purpose='test', actor_scope='owner_process')
                context.report(stage='plan_check', state='success', message='隔离样板已确认套餐查询结果',
                               detail={'evidence': 'explicit'})
                route.release()
                with lock:
                    arrived.add(context.account_id)
                # 此栅栏只证明多个真实账号同时结算，不能用作持续并发性能证据。
                ready.wait(30)
                result = context.finish(status='success', message='隔离网关终态样板完成',
                                        result_summary={'sample': 'managed_terminal_gateway'})
                if result.get('status') != 'success':
                    raise AssertionError('网关没有返回原成功回执')
                return result
            except BaseException as error:
                with lock:
                    errors.append(type(error).__name__)
                raise
            finally:
                with lock:
                    finished.add(context.account_id)
                    if len(finished) == total:
                        completed.set()

        for name in ('_OPERATION_HANDLERS', '_OPERATION_HANDLER_ALLOWLISTS', '_DISPATCH_HANDLERS',
                     '_DISPATCH_CAPACITY_HANDLERS', '_OPERATION_ACTIONS', '_OPERATION_ACTION_SOURCES'):
            self.enterContext(patch.dict(getattr(task_gateway, name), {}))
        self.enterContext(patch.object(settlements, 'submit_managed_terminals', submit))
        self.enterContext(patch.object(NativeTerminalSubmit, '__call__', scalar_submit))
        self.enterContext(patch.object(permits, 'release', release))
        self.enterContext(patch.object(permits, 'release_handoffs', release_many))
        self.enterContext(patch.object(permit_handoff_batch, '_submit', queued_release))
        task_gateway.register_operation_handler('plan_check', handler, source_systems=None)
        all_completed = False
        try:
            self.assertTrue(service.start_workers())
            self.assertTrue(task_gateway.start_dispatcher())
            all_completed = completed.wait(45)
        finally:
            if not all_completed:
                ready.abort()
                releasing.abort()
            if not service.stop_workers(timeout=20):
                errors.append('批次协调器未退出')
            if not task_gateway.stop_dispatcher(timeout=20):
                errors.append('持久派发线程未退出')
            try:
                for future in tuple(self.fixture.futures):
                    future.result(timeout=45)
            finally:
                task_gateway.unregister_operation_handler('plan_check')
        self.fixture.close()
        facts = read_batch_facts(batch_id)
        print('原生终态真实网关样板 ' + json.dumps(
            {'groups': groups, 'release_groups': release_groups,
             'scalar_submits': len(scalar_submits), 'handoff_releases': sum(releases),
             'facts': facts}, ensure_ascii=False), flush=True)
        self.assertTrue(all_completed, '八个真实处理器没有全部完成')
        self.assertFalse(errors)
        self.assertEqual((total, total), (len(arrived), len(finished)))
        self.assertTrue(any(group['size'] >= 2 and group['receipts'] >= 2 for group in groups), groups)
        # 允许队列在收集窗口内只拿到一个 caller；这类请求走原生 scalar
        # 提交，但仍必须返回同一份持久成功回执。
        self.assertEqual(total, sum(group['receipts'] for group in groups) + len(scalar_submits))
        self.assertEqual(0, sum(group['fallbacks'] for group in groups))
        self.assertEqual([True] * total, releases)
        self.assertTrue(any(size >= 2 for size in release_groups), release_groups)
        self.assertEqual({'success': total}, facts['run_states'])
        self.assertEqual((total, total, total), (facts['runs'], facts['permits'], facts['receipts']))
        for field in ('active_permits', 'active_leases', 'unreleased_resources', 'requeues', 'cleanup_retries'):
            self.assertEqual(0, facts[field], field)
        self.assertEqual({'done'}, set(facts['cleanup_states']))
        self.assertEqual(total, facts['resources'])
        self.assertEqual(total, facts['terminal_to_release_seconds']['n'])
