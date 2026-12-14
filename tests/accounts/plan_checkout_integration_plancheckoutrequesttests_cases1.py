from unittest.mock import patch
from core.accounts.plans import service as plan_check_service
from core.operations.runtime import OperationCancelled

"""验证查套餐主动预检、优惠成功保留和逐国支付结果隔离。"""

def checkout_answer(country='JP', status='success', amount=0):
    return {'checkout_status': status, 'checkout_checked_at': '2026-10-16T14:00:00',
            'checkout_country': country, 'session_type': 'oaics',
            'checkout_currency': 'JPY', 'checkout_currency_exponent': 0,
            'checkout_amount_due_minor': amount, 'checkout_amount_source': 'total.total',
            'payment_method_types': ['card', 'link'] if status == 'success' else [],
            'checkout_error': None if status == 'success' else '创建结账会话失败'}



class PlanCheckoutRequestTestsCases1:
    def test_default_shared_query_never_creates_checkout(self):
        with patch('core.accounts.plans.checkout_probe.query_checkout_details') as probe:
            result = self.query(self.env())
        self.assertTrue(result['ok'])
        probe.assert_not_called()

    def test_manual_query_binds_actual_campaign_country_and_same_session(self):
        env = self.env()
        with patch('core.accounts.plans.checkout_probe.query_checkout_details', return_value=checkout_answer()) as probe:
            result = self.query(env, include_checkout=True, checkout_country='JP')
        self.assertTrue(result['ok'])
        self.assertEqual('success', result['account_promotions'][1]['checkout_status'])
        self.assertEqual('actual-plus-trial', probe.call_args.kwargs['campaign_id'])
        self.assertIs(env, probe.call_args.kwargs['session'])
        self.assertEqual('JP', probe.call_args.kwargs['country'])
        env.session.close.assert_not_called()

    def test_probe_failure_does_not_retry_checkout_or_clear_known_offer(self):
        with patch('core.accounts.plans.checkout_probe.query_checkout_details', side_effect=RuntimeError('Bearer hidden-secret')) as probe:
            result = self.query(self.env(), include_checkout=True, checkout_country='JP')
        self.assertTrue(result['ok'])
        self.assertEqual('free_trial', result['plus_promo_kind'])
        self.assertEqual('failed', result['account_promotions'][1]['checkout_status'])
        self.assertNotIn('hidden-secret', str(result))
        self.assertEqual(1, probe.call_count)

    def test_checkout_transport_failure_is_internal_and_keeps_successful_offer(self):
        answer = {**checkout_answer(status='failed'), 'proxy_transport_failure': True}
        with patch('core.accounts.plans.checkout_probe.query_checkout_details', return_value=answer) as probe:
            result = self.query(self.env(), include_checkout=True, checkout_country='JP')
        self.assertTrue(result['ok'])
        self.assertTrue(result['proxy_transport_failure'])
        self.assertEqual('free_trial', result['plus_promo_kind'])
        self.assertEqual('failed', result['account_promotions'][1]['checkout_status'])
        self.assertNotIn('proxy_transport_failure', result['account_promotions'][1])
        self.assertEqual(1, probe.call_count)

    def test_cancellation_before_checkout_is_not_converted_to_plan_failure(self):
        with patch('core.accounts.plans.checkout_probe.query_checkout_details', side_effect=OperationCancelled('测试取消')):
            with self.assertRaises(OperationCancelled):
                self.query(self.env(), include_checkout=True, checkout_country='JP')

    def test_go_only_offer_does_not_start_plus_checkout(self):
        with patch('core.accounts.plans.checkout_probe.query_checkout_details') as probe:
            self.query(self.env({'go': {'id': 'go-trial', 'metadata': {'discount': {'percentage': 100}}}}),
                       include_checkout=True, checkout_country='JP')
        probe.assert_not_called()

    def test_only_highest_plus_discount_is_probed(self):
        campaigns = {'plus': [
            {'id': 'half-one-month', 'metadata': {'discount': {'percentage': 50}, 'duration': {'num_periods': 1, 'period': 'month'}}},
            {'id': 'half-three-months', 'metadata': {'discount': {'percentage': 50}, 'duration': {'num_periods': 3, 'period': 'month'}}},
        ]}
        with patch('core.accounts.plans.checkout_probe.query_checkout_details', return_value=checkout_answer(amount=1500)) as probe:
            result = self.query(self.env(campaigns), include_checkout=True, checkout_country='JP')
        self.assertEqual(1, probe.call_count)
        self.assertEqual('half-three-months', probe.call_args.kwargs['campaign_id'])
        self.assertNotIn('checkout_status', result['account_promotions'][1])
        self.assertEqual(1500, result['account_promotions'][2]['checkout_amount_due_minor'])

    def test_registration_auto_keeps_original_read_only_query(self):
        with patch.object(plan_check_service, 'check_account_plan', return_value={'ok': True, 'plus_promo_eligible': True}) as query, \
             patch.object(plan_check_service, '_wait_for_rate_slot'):
            plan_check_service._query_account_plan(email='synthetic@example.test', access_token='synthetic-token',
                trigger='registration_auto', proxy='JP', timezone_offset_min='-', checkout_country='JP',
                include_checkout=True, config_snapshot={'payment_methods_enabled': True})
        self.assertNotIn('include_checkout', query.call_args.kwargs)
        self.assertNotIn('checkout_country', query.call_args.kwargs)

    def test_oauth_followup_manual_trigger_does_not_opt_in_to_checkout(self):
        with patch.object(plan_check_service, 'check_account_plan', return_value={'ok': True}) as query, \
             patch.object(plan_check_service, '_wait_for_rate_slot'):
            plan_check_service._query_account_plan(email='synthetic@example.test', access_token='synthetic-token',
                trigger='manual_plan_check', proxy='JP', timezone_offset_min='-')
        self.assertNotIn('include_checkout', query.call_args.kwargs)
        self.assertNotIn('checkout_country', query.call_args.kwargs)

    def test_standalone_query_explicitly_opts_in_to_checkout(self):
        with patch.object(plan_check_service, 'check_account_plan', return_value={'ok': True}) as query, \
             patch.object(plan_check_service, '_wait_for_rate_slot'):
            plan_check_service._query_account_plan(email='synthetic@example.test', access_token='synthetic-token',
                trigger='manual_plan_check', proxy='JP', timezone_offset_min='-',
                include_checkout=True, checkout_country='JP')
        self.assertTrue(query.call_args.kwargs['include_checkout'])
        self.assertEqual('JP', query.call_args.kwargs['checkout_country'])

    def test_legacy_snapshot_without_payment_choice_uses_current_config(self):
        for enabled in (False, True):
            with self.subTest(enabled=enabled), \
                 patch.object(plan_check_service.proxy_cfg, 'PLAN_CHECK_PAYMENT_METHODS_ENABLED', enabled, create=True):
                self.assertIs(enabled, plan_check_service._payment_methods_enabled({}))
                self.assertIs(enabled, plan_check_service._payment_methods_enabled(None))
