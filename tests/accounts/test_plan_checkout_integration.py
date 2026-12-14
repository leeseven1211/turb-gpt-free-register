"""验证查套餐主动预检、优惠成功保留和逐国支付结果隔离。"""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.accounts.plans import client as chatgpt_plan, service as plan_check_service
from core.storage import accounts as db
from tests.support_account_route_fixture import AccountRouteContext, account_route_resources
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.accounts.plan_checkout_integration_plancheckoutrequesttests_cases1 import PlanCheckoutRequestTestsCases1
from tests.accounts.plan_checkout_integration_plancheckoutcountryintegrationtests_cases1 import PlanCheckoutCountryIntegrationTestsCases1


def checkout_answer(country='JP', status='success', amount=0):
    return {'checkout_status': status, 'checkout_checked_at': '2026-10-16T14:00:00',
            'checkout_country': country, 'session_type': 'oaics',
            'checkout_currency': 'JPY', 'checkout_currency_exponent': 0,
            'checkout_amount_due_minor': amount, 'checkout_amount_source': 'total.total',
            'payment_method_types': ['card', 'link'] if status == 'success' else [],
            'checkout_error': None if status == 'success' else '创建结账会话失败'}


class PlanCheckoutRequestTests(PlanCheckoutRequestTestsCases1, unittest.TestCase):
    def env(self, campaigns=None):
        payload = {'accounts': {'default': {'account': {'plan_type': 'free'},
                   'eligible_promo_campaigns': campaigns if campaigns is not None else {
                       'plus': {'id': 'actual-plus-trial', 'metadata': {'discount': {'percentage': 100}}}}}}}
        response = Mock(status_code=200, text='{}')
        response.json.return_value = payload
        env = Mock()
        env.get.return_value = response
        return env

    def query(self, env, **kwargs):
        with patch.object(chatgpt_plan, '_query_account_quota', return_value={}):
            return chatgpt_plan.check_account_plan('synthetic-token', proxy='JP', session=env,
                timezone_offset_min='-', max_attempts=1, timeout=15, **kwargs)













class PlanCheckoutCountryIntegrationTests(PlanCheckoutCountryIntegrationTestsCases1, PostgresTestCase):
    def setUp(self):
        self.account_id = account_record_fixtures.create_account({
            'email': 'checkout-integration@example.test', 'access_token': 'synthetic-token',
            'plan_check_status': 'queued', 'current_plan_type': 'free'})
        self.context = AccountRouteContext(run_id=801, execution_id="fixture-checkout",
            checkpoint=Mock(), report=Mock(return_value={}), finish=Mock())




    def _execute_with_real_plan_query(self, *, countries, snapshot, enabled, current_enabled=False):
        mode = 'multi' if countries else 'single'
        account_id = account_record_fixtures.create_account({
            'email': f'payment-choice-{self.account_id}-{mode}-{enabled}@example.test',
            'access_token': 'synthetic-token', 'plan_check_status': 'queued',
        })
        request_tests = PlanCheckoutRequestTests()
        routes = []
        def acquire(**kwargs):
            country = kwargs.get('region') or 'JP'
            route = SimpleNamespace(proxy_url=country, region=country, release=Mock(),
                public_dict=lambda: {'proxy_region': country, 'proxy_provider': '1024proxy'})
            routes.append(route)
            return route
        def query(token, **kwargs):
            return chatgpt_plan.check_account_plan(token, session=request_tests.env(), **kwargs)
        with patch('core.proxy.account_routes.acquire_account_proxy', side_effect=acquire), \
             patch.object(plan_check_service.proxy_cfg, 'PLAN_CHECK_PAYMENT_METHODS_ENABLED', current_enabled, create=True), \
             patch.object(plan_check_service, 'check_account_plan', side_effect=query), \
             patch.object(plan_check_service, '_wait_for_rate_slot'), \
             patch.object(chatgpt_plan, '_query_account_quota', return_value={}), \
             patch('core.accounts.plans.checkout_probe.query_checkout_details', side_effect=lambda token, **kw: checkout_answer(kw['country'])) as probe, \
             account_route_resources(self, self.context, routes=routes):
            result = plan_check_service._run_plan_check(account_id=account_id,
                email='payment-choice@example.test', access_token='synthetic-token', trigger='manual',
                proxy=None, timezone_offset_min='-', countries=countries,
                operation_context=self.context, config_snapshot={'country_wait_timeout': 5, **snapshot})
        self.assertTrue(result['ok'])
        self.assertEqual((len(countries) if countries else 1) if enabled else 0, probe.call_count)
        account = db.get_account(account_id)
        self.assertEqual('free_trial', account['plus_promo_kind'])
        self.assertEqual('success', self.context.finish.call_args.kwargs['status'])
        if not enabled:
            self.assertNotIn('checkout_status', str(account['account_promotions']))
            self.assertEqual(0, self.context.finish.call_args.kwargs['result_summary']['checkout_check_count'])
