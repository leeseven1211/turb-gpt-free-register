"""公开查询范围复用既有上下文，嵌套退出及异常恢复保持不变。"""
import importlib
import unittest

from tests.storage_support.task_query_contract import assert_same_query_contract, raise_missing_schema


class TaskQueryPublicTests(unittest.TestCase):
    def test_context_and_error_are_the_same_compatibility_objects(self):
        public = importlib.import_module("core.storage.task_queries")
        assert_same_query_contract(self, public)
        self.assertFalse(public.readonly_task_query())
        with public.task_query():
            self.assertTrue(public.readonly_task_query())
            with public.task_query():
                self.assertTrue(public.readonly_task_query())
            self.assertTrue(public.readonly_task_query())
        self.assertFalse(public.readonly_task_query())
        with self.assertRaisesRegex(RuntimeError, "fixture"):
            with public.task_query():
                raise RuntimeError("fixture")
        self.assertFalse(public.readonly_task_query())

    def test_missing_schema_uses_the_existing_error_and_restores_context(self):
        public = importlib.import_module("core.storage.task_queries")
        with self.assertRaises(public.TaskSchemaUnavailable):
            with public.task_query():
                raise_missing_schema()
        self.assertFalse(public.readonly_task_query())
