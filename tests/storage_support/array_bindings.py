"""批量仓储的离线 SQL 编译观测，不连接 PostgreSQL、不生成数据库行。"""
from contextlib import ExitStack, contextmanager
from unittest.mock import patch

from sqlalchemy import Text, cast, func, select, union_all
from sqlalchemy.dialects.postgresql import ARRAY, psycopg

from core.storage.accounts import bulk_submission as accounts
from core.storage.codex import bulk_submission as codex
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_bulk_models import OperationSelectionTarget as Member
from core.storage.orm.operation_entities import OperationTask as Task
from core.storage.orm.record_entities import AccountIdentity as Account


class _EmptyResult:
    def mappings(self):
        return []


def submission_bindings(size):
    """在真实查询构造入口捕获编译产物，覆盖账号/Codex全部目标集合读取。"""
    ids = list(range(1, size + 1))
    texts = [f'item-{value}@example.test' for value in ids]
    observed = []

    class Session:
        def execute(self, statement):
            compiled = statement.compile(dialect=psycopg.dialect(), compile_kwargs={'render_postcompile': True})
            arrays = [compiled.params[name] for name, binding in compiled.binds.items()
                      if name in compiled.params and isinstance(binding.type, ARRAY)]
            observed.append((str(compiled), len(compiled.params), [len(value) for value in arrays]))
            return _EmptyResult()

        def scalars(self, statement):
            self.execute(statement)
            return []

    @contextmanager
    def session(_):
        yield Session()

    with ExitStack() as stack:
        stack.enter_context(patch('psycopg.connect', side_effect=AssertionError('离线编译禁止连接数据库')))
        for module in (accounts, codex):
            stack.enter_context(patch.object(module, 'orm_session', session))
        calls = (
            ('account_locks', lambda: accounts._lock_accounts(None, ids), 1),
            ('first_runs', lambda: accounts._first_runs_for_sources(None, 'native_operations', texts), 1),
            ('active_runs', lambda: accounts._active_runs_for_accounts(None, ids, 'openai_interactive'), 1),
            ('registration_conflicts', lambda: accounts._registration_conflicts(None, ids, texts), 2),
            ('credentials', lambda: codex.credentials(None, filenames=texts, emails=texts), 2),
            ('codex_accounts', lambda: codex.accounts(None, account_ids=ids, emails=texts), 2),
            ('codex_active', lambda: codex.active_runs(None, ids), 1),
            ('reauthorization', lambda: codex.reauthorization_runs(None, ids), 1),
            ('refresh_fences', lambda: codex.refresh_fences(None, ids), 1),
            ('refresh_tasks', lambda: codex.existing_refresh_tasks(None, texts), 1),
        )
        result = {}
        for name, call, expected_arrays in calls:
            before = len(observed)
            call()
            assert len(observed) == before + 1, name
            sql, count, lengths = observed[-1]
            result[name] = {'bindings': count, 'array_lengths': lengths,
                            'expected_arrays': expected_arrays, 'any_count': sql.count('ANY (')}
        return result


def expression_bindings(size):
    """覆盖其它领域使用的映射列、函数、UNION派生列及排除集合。"""
    ids = list(range(1, size + 1))
    texts = [str(value) for value in ids]
    history = union_all(select(func.lower(Account.email).label('address')),
                        select(func.lower(Task.email_snapshot).label('address'))).subquery()
    expressions = (
        array_member(Account.id, ids),
        array_member(Task.source_id, texts),
        array_member(func.coalesce(Member.canonical_target_id, Member.id), ids),
        array_member(cast(Account.id, Text), texts),
        array_member(Task.data['cache_key'].astext, texts),
        array_member(history.c.address, texts, Text()),
        array_member(func.lower(Account.email), texts, Text()),
        ~array_member(Account.id, ids),
    )
    results = []
    for expression in expressions:
        compiled = select(expression).compile(dialect=psycopg.dialect(), compile_kwargs={'render_postcompile': True})
        arrays = [binding for name, binding in compiled.binds.items()
                  if name in compiled.params and isinstance(binding.type, ARRAY)]
        assert len(arrays) == 1
        results.append((len(compiled.params), len(arrays[0].value), str(arrays[0].type.item_type)))
    return results
