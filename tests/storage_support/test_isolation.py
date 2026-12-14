"""验证专用夹具先拒绝非隔离目标，且不阻断合法子 schema 清理。"""
from unittest.mock import MagicMock, patch

import pytest

from tests.storage_support import isolation
from tools.isolated_env_keys import TestEnvironmentError as FixtureEnvironmentError


@pytest.mark.parametrize("database_url,schema", [
    ("postgresql://127.0.0.1/turb_console", "test_fixture"),
    ("postgresql://remote.invalid/turb_test", "test_fixture"),
    ("postgresql://127.0.0.1/turb_test", "public"),
    ("postgresql://127.0.0.1/turb_test", "test_fixture;DROP SCHEMA public"),
])
def test_invalid_fixture_target_never_borrows_connection(database_url, schema):
    with patch.object(isolation.postgres, "database_url", return_value=database_url), \
            patch.object(isolation.postgres, "schema_name", return_value=schema), \
            patch.object(isolation.postgres, "connect") as connect:
        with pytest.raises(FixtureEnvironmentError):
            isolation.truncate_schema(schema)
        connect.assert_not_called()


def test_cleanup_accepts_separate_isolated_child_schema():
    cursor = MagicMock()
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value = cursor
    with patch.object(isolation.postgres, "database_url", return_value="postgresql://127.0.0.1/turb_test"), \
            patch.object(isolation.postgres, "schema_name", return_value="test_fixture"), \
            patch.object(isolation.postgres, "connect") as connect:
        connect.return_value.__enter__.return_value = connection
        isolation.drop_schema("test_fixture_operation")
        cursor.execute.assert_called_once_with('DROP SCHEMA IF EXISTS "test_fixture_operation" CASCADE')


def test_truncate_refuses_different_schema_before_borrowing():
    with patch.object(isolation.postgres, "database_url", return_value="postgresql://127.0.0.1/turb_test"), \
            patch.object(isolation.postgres, "schema_name", return_value="test_fixture"), \
            patch.object(isolation.postgres, "connect") as connect:
        with pytest.raises(ValueError, match="不一致"):
            isolation.truncate_schema("test_other")
        connect.assert_not_called()
