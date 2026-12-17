"""隔离库中重建许可表，验证统一显式 reset 使同名域缓存失效。"""
from core.storage.operations import permits, schema
from tests.storage_support.isolation import require_isolated


def rebuild_same_domain():
    require_isolated()
    permits.ensure_tables()
    # 模拟受控同名重建：先停任务的测试夹具无任何业务执行。
    with permits.postgres.connect() as conn:
        for name in ("operation_execution_permit_scopes", "operation_execution_requests",
                     "operation_execution_dispatch_cursor", "operation_execution_permits"):
            conn.execute(f"DROP TABLE {permits.postgres.qualified(name)}")
    schema.reset_operation_ready()
    permits.ensure_tables()
    with permits.postgres.connect() as conn:
        present = []
        for name in ("operation_execution_permit_scopes", "operation_execution_requests",
                     "operation_execution_dispatch_cursor", "operation_execution_permits"):
            row = conn.execute("SELECT to_regclass(%s) IS NOT NULL AS present",
                               (permits.postgres.qualified(name),)).fetchone()
            present.append(bool(row[0]))
        cursor = conn.execute(f"SELECT count(*) FROM {permits.postgres.qualified('operation_execution_dispatch_cursor')} "
                              "WHERE id=1").fetchone()[0]
    return present, cursor
