"""受限提交单元保留保存点和动态仓储替换。"""
from unittest.mock import MagicMock

from core.storage.operations.submission import SubmissionWork


def test_submission_uses_original_transaction_and_returns_repository_value():
    connection, repository = MagicMock(), MagicMock()
    work = SubmissionWork(connection)
    created = work.create_runtime_task(repository=repository, task_type='test')
    assert created is repository.create_runtime_task.return_value
    repository.create_runtime_task.assert_called_once_with(task_type='test', conn=connection)
    connection.transaction.return_value.__enter__.assert_called_once()
    connection.transaction.return_value.__exit__.assert_called_once()
    assert not hasattr(work, 'cursor')
    assert not hasattr(work, 'connection')


def test_submission_without_borrowed_connection_does_not_add_savepoint():
    repository = MagicMock()
    SubmissionWork().create_runtime_task(repository=repository, task_type='test')
    repository.create_runtime_task.assert_called_once_with(task_type='test')
