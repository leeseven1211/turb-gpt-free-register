"""历史数据库集合清理例外必须保持精确边界。"""

from pathlib import Path

import pytest

from tests.tools.release_source_guard import _retired_source_references


ROOT = Path("/fixture")
SOURCE = ROOT / "core/storage/retired_features.py"
FILENAME = "注册成功的邮箱.json"
SQL = '''f"UPDATE {self.table('app_collections', self.record_schema)} "
            "SET payload='[]'::jsonb WHERE name='注册成功的邮箱.json'"'''


def _cleanup_source(expression: str, *, extra: str = "") -> str:
    return (
        "class _Cleanup:\n"
        "    def final(self):\n"
        f"        self.run({expression})\n"
        f"{extra}"
    )


@pytest.mark.parametrize("sql", [
    SQL,
    '"UPDATE app_collections SET payload=\'[]\' WHERE name=\'注册成功的邮箱.json\'"',
])
def test_cleanup_allows_only_database_collection_update(sql):
    assert _retired_source_references(SOURCE, _cleanup_source(sql), ROOT) == []


@pytest.mark.parametrize("source", [
    _cleanup_source(SQL, extra='        open("注册成功的邮箱.json")\n'),
    _cleanup_source(SQL, extra='        runtime_path = "注册成功的邮箱.json"\n'),
    _cleanup_source('open("注册成功的邮箱.json")'),
    _cleanup_source('"注册成功的邮箱.json"'),
    _cleanup_source(SQL.replace("UPDATE ", "SELECT * FROM ")),
    _cleanup_source(SQL.replace("app_collections", "registered_accounts")),
    _cleanup_source(SQL.replace("self.record_schema", 'open("注册成功的邮箱.json")')),
    _cleanup_source(SQL.replace("self.record_schema)}", "self.record_schema)!r}")),
    _cleanup_source(SQL.replace("self.record_schema)}", "self.record_schema):>20}")),
    _cleanup_source('f"UPDATE {self.table(\'app_collections\', self.record_schema)} '
                    'SET payload={open(\'hidden\')} WHERE name=\'注册成功的邮箱.json\'"'),
    _cleanup_source(SQL.replace("self.table(", "other.table(")),
    _cleanup_source(SQL).replace("def final(", "def normal_runtime("),
    _cleanup_source(SQL).replace("class _Cleanup:", "class OtherCleanup:"),
    _cleanup_source('"UPDATE app_collections SET payload=\'[]\' '
                    '/* WHERE name=\'注册成功的邮箱.json\' */"'),
    _cleanup_source('"UPDATE app_collections SET payload=$$WHERE name=\'注册成功的邮箱.json\'$$"'),
    _cleanup_source('"UPDATE app_collections SET payload=(SELECT payload FROM old_collections '
                    'WHERE name=\'注册成功的邮箱.json\')"'),
    _cleanup_source('"UPDATE app_collections SET payload=\'[]\' '
                    'WHERE name=\'注册成功的邮箱.json\' OR TRUE"'),
    _cleanup_source('"UPDATE __historical_app_collections__ SET payload=\'[]\' '
                    'WHERE name=\'注册成功的邮箱.json\'"'),
])
def test_cleanup_exception_does_not_hide_runtime_references(source):
    assert _retired_source_references(SOURCE, source, ROOT) == [f"{SOURCE}:{FILENAME}"]


def test_cleanup_exception_requires_the_exact_source_path():
    path = ROOT / "core/storage/other_cleanup.py"
    assert _retired_source_references(path, _cleanup_source(SQL), ROOT) == [f"{path}:{FILENAME}"]


@pytest.mark.parametrize("sql", [SQL, '"UPDATE app_collections SET payload=\'[]\' WHERE name=\'注册成功的邮箱.json\'"'])
def test_split_cleanup_retains_the_exact_collection_update_exception(sql):
    path = ROOT / "core/storage/retired_relations.py"
    source = _cleanup_source(sql).replace("class _Cleanup:", "class _CleanupRelations:")
    assert _retired_source_references(path, source, ROOT) == []


@pytest.mark.parametrize("extra", [
    '        open("注册成功的邮箱.json")\n',
    '        path = "注册成功的邮箱.json"\n',
])
def test_split_cleanup_does_not_allow_runtime_files_or_another_cleanup_class(extra):
    path = ROOT / "core/storage/retired_relations.py"
    source = _cleanup_source(SQL, extra=extra).replace("class _Cleanup:", "class _CleanupRelations:")
    assert _retired_source_references(path, source, ROOT) == [f"{path}:{FILENAME}"]
    source = _cleanup_source(SQL)
    assert _retired_source_references(path, source, ROOT) == [f"{path}:{FILENAME}"]
