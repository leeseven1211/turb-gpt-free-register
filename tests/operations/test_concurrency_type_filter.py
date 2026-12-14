"""并发类型定位仅合并真实 task_type，不拼接 SQL。"""
from tests.storage_support import internal_diagnostic_probes as probes
import unittest

from core.storage.operations.store import _operation_task_where


class ConcurrencyTypeFilterTests(unittest.TestCase):
    def test_single_type_is_backward_compatible(self):
        where, params = probes.operation_filter_observation(task_type="plan_check")
        self.assertIn("t.task_type = ANY(%s)", where)
        self.assertEqual([["plan_check"]], params)

    def test_alias_list_is_trimmed_deduplicated_and_parameterized(self):
        where, params = probes.operation_filter_observation(task_type=" sub2api_sync,sub2api_manual_upload,sub2api_sync ")
        self.assertEqual([["sub2api_sync", "sub2api_manual_upload"]], params)
        self.assertFalse(any("sub2api_manual_upload" in item for item in where))

    def test_empty_unknown_and_long_lists_keep_the_selected_types(self):
        self.assertEqual([], probes.operation_filter_observation(task_type=" , , ")[1])
        self.assertEqual([["future_type"]], probes.operation_filter_observation(task_type="future_type")[1])
        values = [f"type_{i}" for i in range(30)]
        self.assertEqual([values], probes.operation_filter_observation(task_type=",".join(values))[1])
        self.assertEqual([], probes.operation_filter_observation(task_type="plan_check,live_check", exclude="task_type")[1])
