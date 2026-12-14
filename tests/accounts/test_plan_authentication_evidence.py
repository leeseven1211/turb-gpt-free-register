"""套餐辅助步骤失败不能抹掉同次 accounts/check 已核实的认证证据。"""
import json
from unittest.mock import Mock, patch

import pytest

from core.accounts.plans import client
from tests.storage_support import record_fixtures
from tests.support_pg import PostgresTestCase


def query(*, quota_error=None, body=None, later_response=None):
    response = Mock(status_code=200, text='{}')
    response.json.return_value = body if body is not None else {
        'accounts': {'fixture-account': {'account': {'account_id': 'fixture-account', 'plan_type': 'free'}}},
    }
    session = Mock(proxy='fixture-proxy')
    session.get.return_value = response
    if later_response is not None:
        session.get.side_effect = [response, later_response]
    with patch.object(client, '_query_account_quota', side_effect=quota_error, return_value={}):
        return client.check_account_plan('fixture-token', session=session,
            max_attempts=2 if later_response is not None else 1, timeout=15, retry_delay=0)


def test_later_quota_exception_keeps_authentication_evidence_private():
    result = query(quota_error=TimeoutError('fixture-quota-timeout'))
    assert result['ok'] is False
    assert result.credential_auth_evidence == {'ok': True, 'http_status': 200}
    assert 'credential_auth_evidence' not in json.dumps(result)


def test_invalid_accounts_body_does_not_create_authenticated_evidence():
    result = query(body={})
    assert result['ok'] is False
    assert not getattr(result, 'credential_auth_evidence', None)


def test_later_attempt_network_failure_keeps_prior_confirmed_authentication():
    from core.storage.accounts.credential_results import outcome_for_result
    result = query(quota_error=TimeoutError('fixture-quota'), later_response=TimeoutError('fixture-network'))
    assert result['ok'] is False
    assert result['attempt_count'] == 2
    assert outcome_for_result(result) == 'verified'


def test_later_attempt_401_supersedes_prior_authenticated_evidence():
    from core.storage.accounts.credential_results import outcome_for_result
    result = query(quota_error=TimeoutError('fixture-quota'), later_response=Mock(status_code=401, text='{}'))
    assert result['ok'] is False
    assert outcome_for_result(result) == 'rejected'


@pytest.mark.parametrize('status', [503, 429, 403, 200])
def test_later_inconclusive_http_response_keeps_prior_authentication(status):
    from core.storage.accounts.credential_results import outcome_for_result
    response = Mock(status_code=status, text='[]')
    response.json.return_value = []
    result = query(quota_error=TimeoutError('fixture-quota'), later_response=response)
    assert result['ok'] is False
    assert outcome_for_result(result) == 'verified'


def test_default_account_without_identity_does_not_upgrade_later_failure():
    result = query(quota_error=TimeoutError('fixture-quota-timeout'), body={
        'accounts': {'default': {'account': {'plan_type': 'free'}}},
    })
    assert result['ok'] is False
    assert not getattr(result, 'credential_auth_evidence', None)


def test_definite_authentication_evidence_preserves_existing_credential_contract():
    from core.storage.accounts.credential_results import outcome_for_result
    result = query(quota_error=TimeoutError('fixture-quota-timeout'))
    assert outcome_for_result(result) == 'verified'


@pytest.mark.parametrize('error', [TimeoutError('fixture'), RuntimeError('fixture')])
def test_auxiliary_failure_keeps_original_error_category(error):
    result = query(quota_error=error)
    assert result['ok'] is False
    assert type(error).__name__ in result['error']
    assert result['attempt_count'] == 1


class PlanAuthenticationWritebackTests(PostgresTestCase):
    def test_authenticated_token_stays_verified_when_quota_step_fails(self):
        from core.storage import accounts
        from core.storage.accounts import credentials
        from core.storage.accounts.credential_results import bind_result
        from core.storage.accounts.credential_state import token_state

        account_id = record_fixtures.create_account({'email': 'plan-evidence@example.test'})
        credentials.save_session(account_id, 'fixture-token')
        reference = credentials.current_reference(account_id)
        result = query(quota_error=TimeoutError('fixture-quota-timeout'))
        self.assertTrue(accounts.update_account_plan_check(acc_id=account_id, result=bind_result(result, reference)))
        account = record_fixtures.snapshot_account(account_id)
        self.assertEqual('failed', account['plan_check_status'])
        self.assertEqual('has', token_state(account))
        self.assertNotIn('fixture-token', account['plan_check_result_json'])
