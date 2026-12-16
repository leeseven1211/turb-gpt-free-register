"""共享协议步骤离线测试的有限数据库阻断支撑。"""
from contextlib import contextmanager
from unittest.mock import patch


@contextmanager
def assert_no_database_io():
    """阻止测试内创建数据库连接，并独立断言未尝试访问数据库。"""
    import psycopg
    from core.storage import postgres

    attempts = []

    def forbidden(*_args, **_kwargs):
        attempts.append(True)
        raise AssertionError("共享步骤测试禁止数据库 I/O")

    with (
        patch.object(psycopg, "connect", forbidden),
        patch.object(postgres, "connect", forbidden),
        patch.object(postgres, "connect_dedicated", forbidden),
    ):
        yield
    assert attempts == [], "共享步骤测试尝试了数据库 I/O"
