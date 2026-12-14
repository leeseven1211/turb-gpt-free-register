"""任务只读查询范围的兼容对象断言。"""
from core.storage import task_query_context as internal


def assert_same_query_contract(test, public):
    test.assertIs(internal.task_query, public.task_query)
    test.assertIs(internal.readonly_task_query, public.readonly_task_query)
    test.assertIs(internal.TaskSchemaUnavailable, public.TaskSchemaUnavailable)


def raise_missing_schema():
    raise internal.MISSING_SCHEMA_ERRORS[0]("fixture missing table")
