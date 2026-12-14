"""受限提交单元保留保存点和动态仓储替换。"""
from unittest.mock import MagicMock, patch

from core.storage.operations.submission import SubmissionWork
from core.storage.operations import store


def test_submission_uses_original_transaction_and_returns_repository_value():
    connection = MagicMock()
    work = SubmissionWork(connection)
    with patch.object(store, 'create_runtime_task') as create:
        created = work.create_runtime_task(task_type='test')
        assert created is create.return_value
        create.assert_called_once_with(task_type='test', conn=connection)
    connection.transaction.return_value.__enter__.assert_called_once()
    connection.transaction.return_value.__exit__.assert_called_once()
    assert not hasattr(work, 'cursor')
    assert not hasattr(work, 'connection')


def test_submission_without_borrowed_connection_does_not_add_savepoint():
    with patch.object(store, 'create_runtime_task') as create:
        SubmissionWork().create_runtime_task(task_type='test')
        create.assert_called_once_with(task_type='test')
