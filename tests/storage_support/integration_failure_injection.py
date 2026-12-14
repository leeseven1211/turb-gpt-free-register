"""固定记录写入失败替身，仅用于隔离回归。"""

from contextlib import contextmanager
from unittest.mock import patch
from core.storage import records
from tests.storage_support.isolation import require_isolated


@contextmanager
def fail_metadata_write():
    require_isolated()
    with patch.object(records, "patch_row", side_effect=RuntimeError("模拟元数据写入失败")):
        yield


@contextmanager
def fail_upload_counter_write():
    require_isolated()
    original_patch = records.patch_row

    def broken_patch(table, row_id, changes, **kwargs):
        applied = original_patch(table, row_id, changes, **kwargs)
        if table is records.CODEX_CREDENTIALS and "sub2_uploaded_count" in changes:
            raise RuntimeError("测试原子写回失败")
        return applied

    with patch.object(records, "patch_row", side_effect=broken_patch):
        yield


@contextmanager
def fail_codex_projection():
    require_isolated()
    with patch(
        "core.storage.codex.bulk_submission.project_cancel_requested",
        side_effect=RuntimeError("projection failed"),
    ):
        yield


@contextmanager
def fail_codex_task_creation():
    require_isolated()
    with patch(
        "core.storage.codex.bulk_submission.create_tasks",
        side_effect=RuntimeError("database failure"),
    ):
        yield


@contextmanager
def fail_monitor_task_creation():
    require_isolated()
    with patch(
        "core.storage.operations.bulk_submission.create_specs",
        side_effect=RuntimeError("synthetic storage failure"),
    ):
        yield


@contextmanager
def association_probe():
    with patch("core.storage.sub2api.list_association_targets") as observer:
        yield observer
