"""隔离测试只在目标检查通过后加载数据库支持层。"""
import builtins

import pytest

from tools import test_isolated


@pytest.mark.parametrize("database,schema", [
    ("postgresql://test@127.0.0.1/turb_console", "test_probe"),
    ("postgresql://test@192.0.2.1/turb_test", "test_probe"),
    ("postgresql://test@127.0.0.1/turb_test", "public"),
])
def test_rejected_target_never_imports_database_support(monkeypatch, database, schema):
    original = builtins.__import__
    imported = []
    def observe(name, *args, **kwargs):
        if name.startswith("tests.storage_support"):
            imported.append(name)
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", observe)
    with pytest.raises(test_isolated.TestEnvironmentError):
        test_isolated._probe_database({"DATABASE_URL": database, "TURB_DB_SCHEMA": schema})
    assert imported == []


def test_support_rechecks_target_before_connecting(monkeypatch):
    import psycopg
    from tests.storage_support.isolated_probe import probe_database
    monkeypatch.setattr(psycopg, "connect", lambda *a, **kw: pytest.fail("禁止连接未校验的目标"))
    with pytest.raises(test_isolated.TestEnvironmentError):
        probe_database({"DATABASE_URL": "postgresql://test@127.0.0.1/turb_console", "TURB_DB_SCHEMA": "test_probe"},
                       error_type=test_isolated.TestEnvironmentError)
