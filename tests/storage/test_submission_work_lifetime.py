"""临时受理能力随调用失效，借入工作单元仍由外层拥有者管理。"""
from unittest.mock import patch, sentinel

import pytest

from core.operations import task_gateway
from core.storage.operations import store, submission
from tests.storage_support.final_storage_probes import SubmissionProbe


@pytest.mark.parametrize('failed', [False, True])
@pytest.mark.parametrize('entry', ['direct', 'bulk'])
def test_temporary_submission_expires_after_success_or_failure(entry, failed):
    probe = SubmissionProbe()
    observed = []

    def gateway(**kwargs):
        work = kwargs['conn']
        assert isinstance(work, submission.SubmissionWork)
        observed.append(work)
        assert work.active_run_for_account(1, 'synthetic') is sentinel.active
        if failed:
            raise LookupError('合成受理失败')
        return sentinel.receipt

    with patch.object(task_gateway, 'submit_durable_operation', side_effect=gateway), \
            patch.object(store, 'active_run_for_account', return_value=sentinel.active) as active:
        if failed:
            with pytest.raises(LookupError, match='合成受理失败'):
                probe.submit(entry)
        else:
            assert probe.submit(entry) is sentinel.receipt
        assert active.call_count == 1 and probe.active_read_used_original_connection(active)
        with pytest.raises(RuntimeError, match='已退出'):
            observed[0].active_run_for_account(1, 'synthetic')
        assert active.call_count == 1


@pytest.mark.parametrize('failed', [False, True])
def test_existing_submission_work_is_not_invalidated_by_nested_call(failed):
    probe = SubmissionProbe()
    work = probe.existing_work

    def gateway(**kwargs):
        assert kwargs['conn'] is work
        if failed:
            raise LookupError('合成受理失败')
        return sentinel.receipt

    with patch.object(task_gateway, 'submit_durable_operation', side_effect=gateway), \
            patch.object(store, 'active_run_for_account', return_value=sentinel.active) as active:
        if failed:
            with pytest.raises(LookupError, match='合成受理失败'):
                probe.submit('existing')
        else:
            assert probe.submit('existing') is sentinel.receipt
        assert work.active_run_for_account(1, 'synthetic') is sentinel.active
        assert active.call_count == 1 and probe.active_read_used_original_connection(active)
        probe.invalidate_existing()
        with pytest.raises(RuntimeError, match='已退出'):
            work.active_run_for_account(1, 'synthetic')
