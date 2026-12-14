"""合成事务验证有限回调的实际类型，不建立数据库连接。"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.storage.operations.admission_work import _callback, AdmissionWork
from core.storage.operations.bulk_execution_work import execution_scope, BulkExecutionWork
from core.storage.teams.work_unit import _scope, TeamReadUnit


def settlement_claim_probe():
    from core.operations import settlement, settlement_admission
    observed = []
    original = settlement_admission.claim_allowed
    owner = SimpleNamespace(_LOCK=MagicMock(), _claim_healthy=lambda: True,
        _pending_tails=lambda: [], _candidate_fits=lambda *args: True)

    def verify(actual_owner, execution_key, scopes, *, conn, claimed=None):
        observed.append(isinstance(conn, AdmissionWork))
        assert not hasattr(conn, 'cursor') and not hasattr(conn, 'execute')
        return original(actual_owner, execution_key, scopes, conn=conn, claimed=claimed)

    with patch.object(settlement, '_OWNER', owner), patch.object(settlement_admission, 'claim_allowed', verify):
        result = _callback(lambda work: settlement.claim_allowed('test', [], conn=work), MagicMock())
    return result, observed


def preflight_probe(*, team=False):
    from core.bulk_operations import submission, adapters
    from core.teams import selection
    observed = []

    def freeze(_selection_id, **kwargs):
        if team:
            with _scope(MagicMock(), read_only=True) as work:
                observed.append(isinstance(work, TeamReadUnit))
                return kwargs['preflight']([{'id': 1, 'target_id': 7}], work)
        with execution_scope(MagicMock(), read_only=True) as work:
            observed.append(isinstance(work, BulkExecutionWork))
            return kwargs['preflight']([{'id': 1, 'target_id': 7}], work)

    def preflight(targets, **kwargs):
        assert isinstance(kwargs['conn'], BulkExecutionWork)
        assert not hasattr(kwargs['conn'], 'cursor')
        return [{'target_id': targets[0]['id'], 'status': 'ready'}]

    def accounts(self, ids):
        assert isinstance(self, TeamReadUnit) and ids == [7]
        assert not hasattr(self, 'cursor')
        return {7: {'id': 7, 'deactivated': False, 'email': 'fixture@example.test'}}

    repository = SimpleNamespace(freeze_selection=freeze)
    with patch.object(adapters, 'preflight_many', preflight), \
            patch.object(TeamReadUnit, 'preflight_accounts', accounts):
        result = submission.prepare_selection({'id': 1, 'action_key': 'team_join' if team else 'token_refresh'},
            get_store=lambda: repository)
    return result, observed
