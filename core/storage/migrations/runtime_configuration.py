"""运行配置迁移的原子激活与写后校验。"""
from core.storage import runtime_config as store


def persist(runtime, *, migration_error):
    with store.transaction() as conn:
        store.ensure_tables(conn)
        store.write_values({}, conn=conn, activate=True, source="migration")
        existing = store.read_values(conn=conn) or {}
        conflicts = [key for key, value in runtime.items() if key in existing and existing[key] != value]
        if conflicts:
            raise migration_error("database_conflict", keys=conflicts)
        changed = store.write_values(runtime, conn=conn, activate=True, source="migration")
        persisted = store.read_values(conn=conn)
        mismatches = [key for key, value in runtime.items() if (persisted or {}).get(key) != value]
        if mismatches:
            raise migration_error("database_verification_failed", keys=mismatches)
    return changed
