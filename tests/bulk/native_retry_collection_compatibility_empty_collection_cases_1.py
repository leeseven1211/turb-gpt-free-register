"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from core.storage.operations import bulk_retry_native


class NativeRetryCompatibilityTestsPart1:
    def test_compatibility_empty_collection_without_claim_callback(self):
        for operation_key in ("plan_check", "token_refresh", "codex_retry"):
            with self.subTest(operation=operation_key):
                self.assertEqual({}, bulk_retry_native.retry_native_many(None, [], operation_key=operation_key))
