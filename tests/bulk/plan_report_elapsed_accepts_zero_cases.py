"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from datetime import datetime, timezone
from core.storage.operations.bulk_report import _duration


def test_elapsed_accepts_zero_and_rejects_naive_or_unfinished_intervals():
    stamp = datetime(2026, 11, 1, tzinfo=timezone.utc)
    assert _duration([{"status": "success", "started_at": stamp, "completed_at": stamp}], "success", has_execution=True) == (0.0, False)
    assert _duration([{"status": "success", "started_at": stamp.replace(tzinfo=None), "completed_at": stamp}], "success", has_execution=True) == (None, True)
    assert _duration([{"status": "running", "started_at": stamp, "completed_at": stamp}], "success", has_execution=True) == (None, True)
