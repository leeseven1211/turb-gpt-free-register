"""事务故障与原函数观察接缝；原始调用能力仅在支持层闭包内保留。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage import records
from core.storage.operations import bulk_mutations, history, settlements
from tests.storage_support.isolation import require_isolated


@contextmanager
def observe_account_owner_reads():
    require_isolated()
    with patch.object(records, "get_row", wraps=records.get_row) as observation:
        yield observation


@contextmanager
def abort_after_command_attach():
    require_isolated()
    original = bulk_mutations.attach_task

    def reject(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("abort queue transaction")

    with patch.object(bulk_mutations, "attach_task", reject):
        yield


@contextmanager
def abort_after_codex_projection():
    require_isolated()
    from core.storage.codex import bulk_submission
    original = bulk_submission.project_queued

    def reject(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("fixture-after-projection")

    with patch.object(bulk_submission, "project_queued", side_effect=reject):
        yield


@contextmanager
def observe_event_piece(*, before=None, after=None):
    require_isolated()
    original = history._event_piece

    def observed(task_ids):
        if before is not None:
            before(task_ids)
        versions, partial = original(task_ids)
        if after is not None:
            after(versions, partial)
        return versions, partial

    with patch.object(history, "_event_piece", side_effect=observed):
        yield


@contextmanager
def observe_cleanup_execution(before):
    require_isolated()
    original = settlements._execute_cleanup

    def execute(job, **kwargs):
        before(job)
        return original(job, **kwargs)

    with patch("core.storage.operations.settlement_cleanup_worker._execute_cleanup", side_effect=execute):
        yield


@contextmanager
def signal_before_original_lock(event):
    require_isolated()
    original = settlements._lock_origin

    def lock(*args, **kwargs):
        event.set()
        return original(*args, **kwargs)

    with patch.object(settlements, "_lock_origin", side_effect=lock):
        yield
