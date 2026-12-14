from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.accounts.plans import service as plan_check_service
from core.storage import accounts as db
from tests.support_account_route_fixture import account_route_resources
from tests.support_settlement import install_native_settlement_fixture
from tests.accounts.test_plan_country_check import offer_result

"""验证查套餐主动预检、优惠成功保留和逐国支付结果隔离。"""

def checkout_answer(country='JP', status='success', amount=0):
    return {'checkout_status': status, 'checkout_checked_at': '2026-10-16T14:00:00',
            'checkout_country': country, 'session_type': 'oaics',
            'checkout_currency': 'JPY', 'checkout_currency_exponent': 0,
            'checkout_amount_due_minor': amount, 'checkout_amount_source': 'total.total',
            'payment_method_types': ['card', 'link'] if status == 'success' else [],
            'checkout_error': None if status == 'success' else '创建结账会话失败'}



class PlanCheckoutCountryIntegrationTestsCases1:
    def test_default_disabled_single_and_multi_country_queries_never_probe_payment(self):
        for countries in (None, ['JP', 'VN']):
            with self.subTest(countries=countries):
                self._execute_with_real_plan_query(countries=countries, snapshot={}, enabled=False)

    def test_frozen_payment_choice_controls_single_and_multi_country_queries(self):
        for enabled in (False, True):
            for countries in (None, ['JP', 'VN']):
                with self.subTest(enabled=enabled, countries=countries):
                    self._execute_with_real_plan_query(
                        countries=countries, snapshot={'payment_methods_enabled': enabled},
                        enabled=enabled, current_enabled=not enabled,
                    )

    def test_queued_payment_choice_and_manual_retry_keep_original_snapshot(self):
        from config.schema import ConfigSnapshot
        from core.operations import task_gateway
        from core.storage.operations import store as operation
        task_gateway.init()
        operation.reset_ready()
        operation.init()
        fixture = install_native_settlement_fixture(self)
        plan_check_service.register_operation_handlers()
        submit = task_gateway.submit_durable_operation
        def submit_without_dispatch(**kwargs):
            kwargs['dispatch'] = False
            return submit(**kwargs)
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                snapshot = ConfigSnapshot({
                    'PLAN_CHECK_COUNTRIES': ['JP'],
                    'ACCOUNT_PLAN_CHECK_PROXY_MODE': 'provider:1024proxy',
                    'PLAN_CHECK_PAYMENT_METHODS_ENABLED': enabled,
                    'PLAN_CHECK_COUNTRY_WAIT_TIMEOUT': 5,
                }, {'ACCOUNT_PLAN_CHECK_PROXY_MODE': 'env'}, revision=23)
                with patch.object(plan_check_service, 'get_config_snapshot', return_value=snapshot), \
                     patch.object(task_gateway, 'submit_durable_operation', side_effect=submit_without_dispatch):
                    submitted = plan_check_service.enqueue_account_plan_check(account_id=self.account_id,
                        email='checkout-integration@example.test', trigger='manual',
                        access_token='synthetic-token',
                        timezone_offset_min='-', batch_id=None, idempotency_key=None)
                task_id, run_id = submitted['task_id'], submitted['run_id']
                self.assertIs(enabled, operation.get_run(run_id)['data']['config_snapshot']['payment_methods_enabled'])
                route = SimpleNamespace(proxy_url='JP', region='JP', release=Mock(),
                    public_dict=lambda: {'proxy_region': 'JP', 'proxy_provider': '1024proxy'})
                with patch.object(plan_check_service.proxy_cfg, 'PLAN_CHECK_PAYMENT_METHODS_ENABLED', not enabled, create=True), \
                     patch('core.proxy.account_routes.acquire_account_proxy', return_value=route), \
                     patch.object(plan_check_service, '_wait_for_rate_slot'), \
                     patch.object(plan_check_service, 'check_account_plan', return_value=offer_result('JP', 100)) as query:
                    first = task_gateway._execute_operation_handler('plan_check', run_id)
                    fixture.wait_for_run_released(run_id)
                    retry = operation.retry_runtime_task(task_id)
                    self.assertIs(enabled, retry['data']['config_snapshot']['payment_methods_enabled'])
                    second = task_gateway._execute_operation_handler('plan_check', int(retry['id']))
                    fixture.wait_for_run_released(int(retry['id']))
                self.assertEqual('success', first['status'])
                self.assertEqual('success', second['status'])
                self.assertEqual([enabled, enabled], [call.kwargs['include_checkout'] for call in query.call_args_list])

    def test_payment_failure_is_partial_task_but_three_successful_plan_countries(self):
        routes = []
        def acquire(**kwargs):
            country = kwargs['region']
            route = SimpleNamespace(proxy_url=country, region=country, release=Mock(),
                public_dict=lambda: {'proxy_region': country, 'proxy_provider': '1024proxy'})
            routes.append(route)
            return route
        def query(token, **kwargs):
            country = kwargs['checkout_country']
            self.assertTrue(kwargs['include_checkout'])
            self.assertEqual(country, kwargs['proxy'])
            kwargs['checkout_checkpoint']('测试支付检查点')
            result = offer_result(country, 100 if country != 'IN' else 0)
            if country != 'IN':
                result['account_promotions'][1].update(checkout_answer(country, 'success' if country == 'JP' else 'failed'))
            if country == 'VN':
                result['proxy_transport_failure'] = True
            return result
        with patch('core.proxy.account_routes.acquire_account_proxy', side_effect=acquire), \
             patch.object(plan_check_service, 'check_account_plan', side_effect=query), \
             patch.object(plan_check_service, '_wait_for_rate_slot'), \
             account_route_resources(self, self.context, routes=routes):
            result = plan_check_service._run_plan_check(account_id=self.account_id,
                email='checkout-integration@example.test', access_token='synthetic-token', trigger='manual_bulk',
                proxy=None, timezone_offset_min='-', countries=['JP', 'VN', 'IN'], operation_context=self.context,
                config_snapshot={'country_wait_timeout': 5, 'payment_methods_enabled': True})
        account = db.get_account(self.account_id)
        self.assertTrue(result['ok'])
        self.assertEqual(['success'] * 3, [r['status'] for r in account['plan_check_country_results']])
        self.assertEqual(['success', 'failed'], [r['result']['account_promotions'][1]['checkout_status']
                                              for r in account['plan_check_country_results'][:2]])
        self.assertEqual('free_trial', account['plus_promo_kind'])
        self.assertEqual('success', account['plan_check_status'])
        self.assertEqual('partial_success', self.context.finish.call_args.kwargs['status'])
        summary = self.context.finish.call_args.kwargs['result_summary']
        self.assertEqual(1, summary['checkout_failed_count'])
        self.assertEqual(1, summary['checkout_success_count'])
        self.assertIn('支付预检 1/2 成功', self.context.finish.call_args.kwargs['message'])
        self.assertTrue(all(route.release.call_count == 1 for route in routes))
        routes[0].release.assert_called_once_with(reason=f'plan-check-{self.account_id}-JP', fault=False)
        routes[1].release.assert_called_once_with(reason=f'plan-check-{self.account_id}-VN', fault=True)
        routes[2].release.assert_called_once_with(reason=f'plan-check-{self.account_id}-IN', fault=False)
        self.assertNotIn('proxy_transport_failure', str(account['plan_check_country_results']))

    def test_single_country_checkout_transport_failure_faults_route_and_keeps_offer(self):
        answer = offer_result('JP', 100)
        answer['account_promotions'][1].update(checkout_answer(status='failed'))
        answer['proxy_transport_failure'] = True
        route = SimpleNamespace(proxy_url='JP', region='JP', release=Mock(),
            public_dict=lambda: {'proxy_region': 'JP', 'proxy_provider': '1024proxy'})
        with patch('core.proxy.account_routes.acquire_account_proxy', return_value=route), \
             patch.object(plan_check_service, '_query_account_plan', return_value=answer), \
             account_route_resources(self, self.context, routes=[route]):
            result = plan_check_service._run_plan_check(account_id=self.account_id,
                email='checkout-integration@example.test', access_token='synthetic-token', trigger='manual',
                proxy=None, timezone_offset_min='-', operation_context=self.context)
        account = db.get_account(self.account_id)
        self.assertTrue(result['ok'])
        self.assertEqual('free_trial', account['plus_promo_kind'])
        self.assertEqual('success', account['plan_check_status'])
        self.assertEqual('partial_success', self.context.finish.call_args.kwargs['status'])
        route.release.assert_called_once_with(reason=f'plan-check-{self.account_id}', fault=True)
        self.assertNotIn('proxy_transport_failure', str(account['account_promotions']))
