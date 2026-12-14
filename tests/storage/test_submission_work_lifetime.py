"""临时受理能力随调用失效，借入工作单元仍由外层拥有者管理。"""
from unittest.mock import Mock, patch, sentinel

import pytest

from core.operations import task_gateway
from core.storage.operations import bulk_work, store, submission


@pytest.mark.parametrize('failed', [False, True])
@pytest.mark.parametrize('entry', ['direct', 'bulk'])
def test_temporary_submission_expires_after_success_or_failure(entry, failed):
    connection = Mock()
    observed = []

    def gateway(**kwargs):
        work = kwargs['conn']
        assert isinstance(work, submission.SubmissionWork)
        observed.append(work)
        assert work.active_run_for_account(1, 'synthetic') is sentinel.active
        if failed:
            raise LookupError('合成受理失败')
        return sentinel.receipt

    def invoke():
        if entry == 'bulk':
            return bulk_work.MutationSubmission(connection).submit_operation(task_type='synthetic')
        return submission.submit_operation(conn=connection, task_type='synthetic')

    with patch.object(task_gateway, 'submit_durable_operation', side_effect=gateway), \
            patch.object(store, 'active_run_for_account', return_value=sentinel.active) as active:
        if failed:
            with pytest.raises(LookupError, match='合成受理失败'):
                invoke()
        else:
            assert invoke() is sentinel.receipt
        active.assert_called_once_with(1, 'synthetic', conn=connection)
        with pytest.raises(RuntimeError, match='已退出'):
            observed[0].active_run_for_account(1, 'synthetic')
        assert active.call_count == 1


@pytest.mark.parametrize('failed', [False, True])
def test_existing_submission_work_is_not_invalidated_by_nested_call(failed):
    connection = Mock()
    work = submission.SubmissionWork(connection)

    def gateway(**kwargs):
        assert kwargs['conn'] is work
        if failed:
            raise LookupError('合成受理失败')
        return sentinel.receipt

    with patch.object(task_gateway, 'submit_durable_operation', side_effect=gateway), \
            patch.object(store, 'active_run_for_account', return_value=sentinel.active) as active:
        if failed:
            with pytest.raises(LookupError, match='合成受理失败'):
                submission.submit_operation(conn=work, task_type='synthetic')
        else:
            assert submission.submit_operation(conn=work, task_type='synthetic') is sentinel.receipt
        assert work.active_run_for_account(1, 'synthetic') is sentinel.active
        active.assert_called_once_with(1, 'synthetic', conn=connection)
        work._invalidate()
        with pytest.raises(RuntimeError, match='已退出'):
            work.active_run_for_account(1, 'synthetic')
