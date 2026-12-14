"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import records as rs
from core.storage.email import inventory_indexes
from tests.storage_support.isolation import require_isolated


def existing_v1_marker_is_upgraded_without_reapplying_v1_schema_database_6():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT 1 FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version = %s",
            (rs._EMAIL_INVENTORY_SCHEMA_VERSION,),
        )
        observed_1 = cur.fetchone()
    return observed_1


def maintenance_apply_uses_real_autocommit_online_path_database_7():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT 1 FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version = 2"
        )
        observed_1 = cur.fetchone()
    return observed_1


def online_gate_makes_startup_and_second_tool_fail_fast_database_5():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT 1 FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version = 2"
        )
        observed_1 = cur.fetchone()
    return observed_1


def existing_v1_marker_is_upgraded_without_reapplying_v1_schema_database_2():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version >= %s",
            (rs._EMAIL_INVENTORY_SCHEMA_VERSION,),
        )
        for spec in inventory_indexes.INDEX_SPECS:
            cur.execute(
                f"DROP INDEX {rs.postgres_store.qualified(spec.name)}"
            )


def maintenance_apply_uses_real_autocommit_online_path_database_2():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version >= %s",
            (rs._EMAIL_INVENTORY_SCHEMA_VERSION,),
        )
        for spec in inventory_indexes.INDEX_SPECS:
            cur.execute(f"DROP INDEX {rs.postgres_store.qualified(spec.name)}")


def assert_readonly_connection(values):
    """专属存储支持验证运维预览连接，不让命令入口暴露连接构造器。"""
    require_isolated(values.get("TURB_DB_SCHEMA"))
    from core.storage.maintenance.email_inventory_indexes import _connect
    with _connect(values, readonly=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT current_setting('transaction_read_only')")
        return cur.fetchone()[0]


def _hold_online_gate(values):
    """持有在线迁移锁，供竞争窗口测试使用；生命周期由调用方关闭。"""
    require_isolated(values.get("TURB_DB_SCHEMA"))
    from core.storage.maintenance.email_inventory_indexes import _connect, _try_online_gate
    conn = _connect(values)
    if not _try_online_gate(conn):
        conn.close()
        raise RuntimeError("无法取得在线迁移锁")
    return conn


def _release_online_gate(conn):
    require_isolated()
    from core.storage.maintenance.email_inventory_indexes import _unlock_online_gate
    try:
        _unlock_online_gate(conn)
    finally:
        conn.close()


def initialize(*, reset=False):
    require_isolated()
    if reset:
        rs.reset_ready()
    rs.init()


def database_url():
    require_isolated()
    return rs.postgres_store.database_url()


def inspect_indexes():
    require_isolated()
    with rs._connect() as conn:
        return inventory_indexes.inspect_indexes(conn)


def index_definitions():
    return [{key: getattr(spec, key) for key in ("name", "predicate", "expression")}
            for spec in inventory_indexes.INDEX_SPECS]


def replace_wrong_index():
    require_isolated()
    spec = inventory_indexes.INDEX_SPECS[0]
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP INDEX {rs.postgres_store.qualified(spec.name)}")
        cur.execute(f"CREATE INDEX {rs.postgres_store.quote_identifier(spec.name)} "
                    f"ON {rs.postgres_store.qualified(spec.table)} (LOWER(BTRIM(email)))")


def ensure_indexes():
    require_isolated()
    with rs._connect() as conn:
        inventory_indexes.ensure_indexes(conn, concurrent=False)


def clear_v2_marker():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)} WHERE version >= %s",
                    (rs._EMAIL_INVENTORY_SCHEMA_VERSION,))


def ensure_startup_schema():
    require_isolated()
    with rs._connect() as conn:
        rs.ensure_record_schema(conn)


from contextlib import contextmanager
from unittest.mock import patch


@contextmanager
def observe_schema_apply():
    require_isolated()
    with patch.object(rs, "_apply_record_schema", wraps=rs._apply_record_schema) as observed:
        yield observed


@contextmanager
def observe_index_creation():
    require_isolated()
    with patch.object(inventory_indexes, "_create_index", wraps=inventory_indexes._create_index) as observed:
        yield observed


def reset_ready():
    require_isolated()
    rs.reset_ready()


@contextmanager
def online_gate(values):
    """只暴露持锁生命周期；连接持有和释放始终留在支持层。"""
    connection = _hold_online_gate(values)
    try:
        yield
    finally:
        _release_online_gate(connection)
