"""受限能力离开原事务后不能重新借用连接或保存回执。"""
from unittest.mock import MagicMock

import pytest

from core.storage.operations.admission_work import _callback
from core.storage.operations.bulk_work import BulkChunk, _connection
from core.storage.operations.submission import SubmissionWork
from core.storage.operations.retry_work import RetryWork
from core.storage.operations.diagnostic_work import DiagnosticWork


def test_callback_capability_expires_before_connection_can_be_reused():
    captured = []
    _callback(lambda work: captured.append(work), MagicMock())
    with pytest.raises(RuntimeError, match='已退出'):
        captured[0].policy_snapshot(())


@pytest.mark.parametrize('work,invoke', [
    (SubmissionWork(MagicMock()), lambda work: work.create_runtime_task(repository=MagicMock())),
    (RetryWork(MagicMock()), lambda work: work.read_accounts([])),
    (DiagnosticWork(MagicMock()), lambda work: work.read_run(1)),
])
def test_expired_work_does_not_fall_back_to_a_new_connection(work, invoke):
    work._invalidate()
    with pytest.raises(RuntimeError, match='已退出'):
        invoke(work)


def test_bulk_chunk_never_exposes_cursor_and_invalidates_nested_diagnostics():
    work = BulkChunk(MagicMock())
    diagnostic = work.diagnostics
    assert not hasattr(work, 'cursor')
    assert not hasattr(work, 'connection')
    work._invalidate()
    with pytest.raises(RuntimeError, match='已退出'):
        _connection(work)
    with pytest.raises(RuntimeError, match='已退出'):
        diagnostic.read_run(1)


def test_readonly_preflight_cannot_use_submission_commands():
    from core.storage.operations.bulk_execution_work import BulkExecutionWork
    work = BulkExecutionWork(MagicMock(), read_only=True)
    with pytest.raises(RuntimeError, match='只读'):
        work.create_runtime_tasks([])
