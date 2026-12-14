"""生产兼容入口只借出有限能力，并保留原事务和动态替换点。"""
from contextlib import contextmanager
from unittest.mock import MagicMock, Mock, patch

import pytest

from core.storage.operations import admission_work, runtime, sentinel_checks, store, submission
from core.storage.teams import candidates, snapshots
from core.teams import queries


def test_sentinel_acceptance_callback_receives_limited_expiring_work():
    connection = Mock()
    seen = []

    @contextmanager
    def connect():
        yield connection

    def create(work):
        seen.append(work)
        for name in ("execute", "cursor", "transaction", "connection", "call"):
            assert not hasattr(work, name)
        return work.submit_operation(task_type="sentinel_maintenance_check")

    receipt = {"accepted": True, "task_id": 1, "run_id": 2}
    with patch.object(sentinel_checks.schema, "init_operation_schema"), \
            patch.object(sentinel_checks.common, "_connect", connect), \
            patch.object(sentinel_checks.records, "advisory_xact_lock") as lock, \
            patch.object(sentinel_checks, "active_check", return_value=None), \
            patch.object(submission.SubmissionWork, "submit_operation", return_value=receipt) as submit:
        assert sentinel_checks.request_check("a" * 64, create=create) == receipt
        lock.assert_called_once_with(connection, "sentinel-maintenance:" + "a" * 64)
        submit.assert_called_once_with(task_type="sentinel_maintenance_check")
    with pytest.raises(RuntimeError, match="已退出"):
        seen[0].active_run_for_account(1, "test")


def test_sentinel_failed_callback_rolls_back_and_invalidates_work():
    events, seen = [], []

    @contextmanager
    def connect():
        try:
            yield Mock()
        except Exception:
            events.append("rollback")
            raise
        else:
            events.append("commit")

    def create(work):
        seen.append(work)
        return {"accepted": False}

    with patch.object(sentinel_checks.schema, "init_operation_schema"), \
            patch.object(sentinel_checks.common, "_connect", connect), \
            patch.object(sentinel_checks.records, "advisory_xact_lock"), \
            patch.object(sentinel_checks, "active_check", return_value=None):
        with pytest.raises(RuntimeError, match="sentinel_request_not_accepted"):
            sentinel_checks.request_check("a" * 64, create=create)
    assert events == ["rollback"]
    with pytest.raises(RuntimeError, match="已退出"):
        seen[0].active_run_for_account(1, "test")


def test_retry_accepts_submission_work_without_opening_another_connection():
    connection = Mock()
    work = submission.SubmissionWork(connection)
    expected = {"id": 4}
    with patch.object(submission.SubmissionWork, "retry_runtime_task", return_value=expected) as retry:
        assert runtime.retry_runtime_task(7, trigger="manual_retry", data={"x": 1}, conn=work) == expected
        retry.assert_called_once_with(7, trigger="manual_retry", data={"x": 1}, expected_previous_run_id=None)


def test_team_account_refs_supports_read_scope_and_existing_unit():
    connection = Mock()
    expected = {7: {"id": "7", "email": "synthetic@example.invalid", "archived": False}}

    @contextmanager
    def connect(**kwargs):
        yield connection

    with patch.object(snapshots.postgres, "connect", connect), \
            patch.object(candidates, "all_rows") as read:
        # ORM 行保留整数主键，公开读模型仍沿用字符串 id。
        read.return_value = [{"id": 7, "email": expected[7]["email"], "archived": False}]
        assert queries.account_refs([7]) == expected
        assert read.call_args.args[0] is connection
        with snapshots.read_snapshot() as work:
            assert queries.account_refs([7], conn=work) == expected
            assert read.call_args.args[0] is connection


def test_public_lease_wrapper_resolves_historical_replacement_on_every_call():
    with patch.object(runtime, "_acquire_account_lease", return_value="first") as original:
        assert store.acquire_account_lease(account_id=1, run_id=2) == "first"
        original.assert_called_once_with(account_id=1, run_id=2, resource_family="openai_interactive", ttl_seconds=600)
    with patch.object(runtime, "_acquire_account_lease", return_value="second"):
        assert store.acquire_account_lease(account_id=1, run_id=2) == "second"


def test_admission_lock_accepts_finite_work_and_never_opens_connection():
    from core.operations import concurrency

    connection = Mock()
    work = admission_work.AdmissionWork(connection)
    with patch.object(admission_work.permits, "admission_lock") as lock:
        concurrency.admission_lock(work, schema="test_boundary")
        lock.assert_called_once_with(connection, schema="test_boundary")


def test_registration_projection_preserves_dynamic_legacy_replacement():
    from core.storage import db_legacy
    from core.storage.registration import admission

    for marker in ("first", "second"):
        with patch.object(db_legacy, "_sync_operation_job", return_value=marker) as sync:
            assert admission.sync_job_projection(17) == marker
            sync.assert_called_once_with(17)


def test_registration_completion_gateway_receives_limited_work_on_original_transaction():
    from core.operations import task_gateway
    from core.storage.operations import registration_completion as completion

    connection = MagicMock()
    connection.__enter__.return_value = connection
    original_gateway = task_gateway.submit_durable_operation
    source = {'id': 7, 'job_id': None, 'action_type': 'registration_resume', 'status': 'running', 'data': {}}
    account = {'id': 3, 'email': 'synthetic@example.invalid', 'access_token': 'synthetic'}
    observed = []

    def gateway(**kwargs):
        work = kwargs['conn']
        assert isinstance(work, submission.SubmissionWork)
        for name in ('execute', 'cursor', 'transaction', 'connection', 'call'):
            assert not hasattr(work, name)
        observed.append(work)
        return original_gateway(**kwargs)

    with patch.object(store, 'init'), patch.object(store, '_connect', return_value=connection), \
            patch.object(completion.orm_facts, 'first', return_value=source), \
            patch.object(completion.records, 'get_row', return_value=account), \
            patch.object(completion, 'password_is_confirmed', return_value=False), \
            patch.object(completion.orm, 'first', return_value=None), \
            patch.object(completion.orm, 'execute_rows', return_value=[]), \
            patch.object(completion.orm_facts, 'change'), \
            patch.object(store, 'create_runtime_task', return_value={'id': 11, 'run': {'id': 12}}) as create:
        for _ in range(2):
            with patch.object(task_gateway, 'submit_durable_operation', side_effect=gateway) as submit:
                result = completion.enqueue(registration_run_id=7, account=account, settings={}, remaining_error='')
                assert result['accepted'] and result['task_id'] == 11 and result['run_id'] == 12
                submit.assert_called_once()
                assert create.call_args.kwargs['conn'] is connection
    assert len(observed) == 2 and observed[0] is not observed[1]
    assert connection.transaction.call_count == 2
