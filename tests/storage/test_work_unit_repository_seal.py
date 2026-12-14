"""有限工作单元固定仓储，调用方不能借仓储替身取得原事务。"""
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

import pytest

from core.storage import db_legacy, records, runtime_config
from core.storage.operations import admission_work, store, submission
from tests.storage_support.work_unit_repository_probes import synthetic_stage_scope


@pytest.mark.parametrize('invoke', [
    lambda work, repository: work.claim_operation(7, execution_id='owner', worker_pid=1, repository=repository),
    lambda work, repository: work.claim_dependency(7, repository=repository),
    lambda work, repository: work.claim_registration(7, execution_id='owner', repository=repository),
])
def test_admission_scope_rejects_repository_injection(invoke):
    connection, repository = MagicMock(), Mock()

    @contextmanager
    def transaction():
        yield connection

    with patch.object(admission_work.permits, 'admission_transaction', transaction):
        with admission_work.admission_scope() as work:
            with pytest.raises(TypeError, match='repository'):
                invoke(work, repository)
    assert repository.mock_calls == []
    assert connection.mock_calls == []


@pytest.mark.parametrize('invoke', [
    lambda work, repository: work.claim_live_check(acc_id=7, repository=repository),
    lambda work, repository: work.claim_plan_check(acc_id=7, repository=repository),
])
def test_account_stage_rejects_repository_injection(invoke):
    connection, repository = MagicMock(), Mock()
    with synthetic_stage_scope(connection) as work:
        with pytest.raises(TypeError, match='repository'):
            invoke(work, repository)
    assert repository.mock_calls == []
    assert connection.mock_calls == []


def test_submission_cannot_route_original_connection_to_arbitrary_repository():
    connection, repository = MagicMock(), Mock()
    work = submission.SubmissionWork(connection)
    with pytest.raises(TypeError, match='repository'):
        work.create_runtime_task(repository=repository, task_type='test', account_id=None, email='')
    with pytest.raises(TypeError, match='repository'):
        work.active_run_for_account(7, 'test', repository=repository)
    assert repository.mock_calls == []


def test_admission_fixed_repositories_preserve_connection_and_registration_order():
    connection = MagicMock()
    work = admission_work.AdmissionWork(connection)
    events = Mock()
    with patch.object(store, 'claim_run', events.operation), \
            patch.object(store, 'claim_task_dependency', events.dependency), \
            patch.object(db_legacy, 'claim_job_for_execution', events.registration), \
            patch.object(records, 'patch_row', events.project), \
            patch.object(records, 'get_row', events.read):
        assert work.claim_operation(7, execution_id='owner', worker_pid=1) is events.operation.return_value
        events.operation.assert_called_once_with(7, execution_id='owner', worker_pid=1, conn=connection)
        assert work.claim_dependency(8) is events.dependency.return_value
        events.dependency.assert_called_once_with(8, initialize=False, conn=connection)
        assert work.claim_registration(9, execution_id='owner') is events.read.return_value
    assert [call[0] for call in events.mock_calls] == [
        'operation', 'dependency', 'registration', 'project', 'read',
    ]
    events.registration.assert_called_once_with(9, execution_id='owner', conn=connection)
    events.project.assert_called_once_with(records.JOBS, 9, {'concurrency_blocked_by': []}, conn=connection)
    events.read.assert_called_once_with(records.JOBS, 9, conn=connection)


def test_failed_registration_claim_never_projects_or_reads():
    work = admission_work.AdmissionWork(MagicMock())
    with patch.object(db_legacy, 'claim_job_for_execution', return_value=False), \
            patch.object(records, 'patch_row') as project, patch.object(records, 'get_row') as read:
        assert work.claim_registration(7, execution_id='owner') is None
    project.assert_not_called()
    read.assert_not_called()


@pytest.mark.parametrize('invoke,entry', [
    (lambda work: work.claim_live_check(acc_id=7, trigger='request'), 'claim_account_live_check'),
    (lambda work: work.claim_plan_check(acc_id=7, trigger='request'), 'claim_account_plan_check'),
])
def test_account_stage_resolves_fixed_legacy_replacement_and_expires(invoke, entry):
    connection = MagicMock()
    with patch.object(db_legacy, entry, return_value=True) as claim:
        with synthetic_stage_scope(connection) as work:
            assert invoke(work) is True
        claim.assert_called_once_with(acc_id=7, trigger='request', conn=connection)
        with pytest.raises(RuntimeError, match='已退出'):
            invoke(work)
    claim.assert_called_once()


def test_configuration_scope_and_reader_reject_repository_injection():
    repository = Mock()
    with pytest.raises(TypeError, match='repository'):
        with runtime_config.submission_scope(repository=repository):
            pass
    with pytest.raises(TypeError, match='repository'):
        runtime_config.revision_receipt(Mock(), repository=repository)
    assert repository.mock_calls == []


def test_configuration_fixed_reader_uses_original_transaction_and_expires():
    connection = MagicMock()

    @contextmanager
    def transaction():
        yield connection

    with patch.object(runtime_config, 'transaction', transaction), \
            patch.object(runtime_config, 'current_revision', return_value=19) as read:
        with runtime_config.submission_scope() as batch:
            assert runtime_config.revision_receipt(batch) == 19
        read.assert_called_once_with(conn=connection)
        with pytest.raises(runtime_config.RuntimeConfigStoreError, match='transaction_closed'):
            runtime_config.revision_receipt(batch)
        read.assert_called_once()


def test_operation_business_admission_uses_only_named_claim_parameters():
    from core.operations import concurrency, operation_run_admission

    work = SimpleNamespace(claim_operation=lambda run_id, *, execution_id, worker_pid: {
        'id': run_id, 'execution_id': execution_id, 'worker_pid': worker_pid,
    })

    def admit(**kwargs):
        return kwargs['claim'](work, 'business-owner')

    with patch.object(operation_run_admission, '_operation_admission_arguments', return_value={}), \
            patch.object(concurrency, 'try_admit_and_claim', side_effect=admit):
        result = operation_run_admission.admit_operation_run({'id': 7})
    assert result['id'] == 7 and result['execution_id'] == 'business-owner'


def test_registration_business_admission_uses_only_named_claim_parameters():
    from core.registration import admission

    work = SimpleNamespace(claim_registration=lambda job_id, *, execution_id: {'id': job_id})
    expected = SimpleNamespace(context=object(), blocked_by=())

    def admit(**kwargs):
        assert kwargs['claim'](work, 'owner') == {'id': 7}
        return expected

    with patch.object(admission.admission_store, 'initialize'), \
            patch.object(admission, 'registration_admission_class', return_value='test'), \
            patch.object(admission.concurrency, 'try_admit_and_claim', side_effect=admit):
        assert admission.try_admit_job({'id': 7}) is expected


def test_dependency_business_admission_uses_only_named_claim_parameters():
    from core.operations import concurrency, operation_dependency_dispatcher as dispatcher, task_gateway

    operation, handler = Mock(), Mock()
    operation.list_ready_task_dependencies.return_value = [{'id': 7}]
    work = SimpleNamespace(claim_dependency=lambda dependency_id, *, initialize: {'id': dependency_id})

    def admit(**kwargs):
        claimed = kwargs['claim'](work, 'owner')
        return SimpleNamespace(admitted=True, context=SimpleNamespace(claimed_run=claimed))

    with patch.object(dispatcher, '_dependency_handler', return_value=handler), \
            patch('core.runtime.execution_access.execution_allowed', return_value=True), \
            patch.object(task_gateway, '_executor', return_value=SimpleNamespace(available_slots=lambda: 1)), \
            patch.object(task_gateway, '_operation', return_value=operation), \
            patch.object(concurrency, 'try_admit_and_claim', side_effect=admit):
        assert dispatcher._dependency_tick() == 1
    assert handler.call_args.args[0]['id'] == 7


def test_plan_business_claim_callback_uses_only_named_stage_parameters():
    from core.accounts.plans import submission as plan

    owner = Mock()
    owner.uuid.uuid4.return_value.hex = 'synthetic'
    owner._numeric_batch_id.return_value = None
    work = SimpleNamespace(claim_plan_check=lambda *, acc_id, trigger: (acc_id, trigger))

    def submit(**kwargs):
        assert kwargs['claim_before_create'](work) == (7, 'manual')
        return {'accepted': True}

    owner.account_task_store.submit_durable_operation.side_effect = submit
    with patch.object(plan.settings, 'submission_snapshot', return_value=(False, 'pool', ['US'], {})), \
            patch.object(plan, 'account_stage_work', side_effect=lambda value: value):
        assert plan._submit_native_plan(owner, account_id=7, email='fixture@example.test',
            trigger='manual', timezone_offset_min='0', batch_id=None, idempotency_key=None,
            account_request_key='request') == {'accepted': True}


def test_config_business_transaction_uses_fixed_store_scope_and_receipt():
    from config import runtime

    work = SimpleNamespace(current_revision=lambda: 19)

    @contextmanager
    def scope():
        yield work

    with patch.object(runtime, 'database_enabled', return_value=True), \
            patch.object(runtime_config, 'submission_scope', scope):
        with runtime.persistence_transaction() as batch:
            assert batch is work
            assert runtime.persistence_revision(batch) == 19
