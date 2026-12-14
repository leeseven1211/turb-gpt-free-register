"""有限回调类型声明与实际传入保持一致。"""
from tests.storage_support import callback_work_types as probes


def test_settlement_claim_receives_expiring_admission_work():
    result, observations = probes.settlement_claim_probe()
    assert result is True
    assert observations == [True]


def test_general_bulk_preflight_receives_bulk_execution_work():
    result, observations = probes.preflight_probe()
    assert result == [{'target_id': 1, 'status': 'ready'}]
    assert observations == [True]


def test_team_bulk_preflight_receives_team_read_unit():
    result, observations = probes.preflight_probe(team=True)
    assert result[0]['target_id'] == 1 and result[0]['status'] == 'ready'
    assert observations == [True]
