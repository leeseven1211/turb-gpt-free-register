"""基础行表事务、数据库锁与身份序列修复。"""

from __future__ import annotations

from core.storage import postgres as postgres_store
from core.storage import records
from core.storage.record_tables.spec import TableSpec


def transaction():
    """跨表事务。

    insert_account 之类的操作要同时改账号和邮箱池，必须在一个事务里提交，
    否则会出现"账号建好了但邮箱没标记 used"。用法：

        with record_store.transaction() as conn:
            record_store.patch_row(ACCOUNTS, acc_id, {...}, conn=conn)
            record_store.patch_row(OUTLOOK_POOL, pool_id, {...}, conn=conn)
    """
    records.init()
    return records._connect()

def advisory_xact_lock(conn, key: str) -> None:
    """在当前数据库事务内锁定一个稳定业务键。

    PostgreSQL 的事务级 advisory lock 会在提交/回滚时自动释放，跨进程有效，适合
    没有自然唯一约束但必须串行判定与创建的业务（例如同一注册任务链的 retry）。
    """
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (str(key),))

def lock_task_schema(conn, schema: str) -> None:
    """注册事实和统一任务迁移都创建 registration_attempts，沿用已部署的锁名。"""
    records.advisory_xact_lock(conn, f"operation-schema:{schema}")

def try_advisory_xact_lock(conn, key: str) -> bool:
    """只用于可跳过的重复工作；容量预留等权威写入仍使用阻塞事务锁。"""
    with conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s, 0)) AS acquired", (str(key),))
        row = cur.fetchone()
        return bool(row["acquired"] if isinstance(row, dict) else row[0])

def try_advisory_xact_lock_shared(conn, key: str) -> bool:
    """尝试取得共享迁移 gate，失败时不等待也不保留锁等待快照。"""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT pg_try_advisory_xact_lock_shared(hashtextextended(%s, 0)) AS acquired",
            (str(key),),
        )
        row = cur.fetchone()
        return bool(row["acquired"] if isinstance(row, dict) else row[0])

def _sync_identity_cursor(cur, spec: TableSpec) -> int:
    """Repair one identity sequence without consuming an unnecessary value."""
    cur.execute(f"LOCK TABLE {records._qualified(spec)} IN SHARE ROW EXCLUSIVE MODE")
    cur.execute(f"SELECT COALESCE(max(id), 0) AS m FROM {records._qualified(spec)}")
    current = int(cur.fetchone()["m"])
    if current == 0:
        return current

    # A few historical tables may have an id primary key without an owned
    # identity/serial sequence. They remain usable for explicit-id imports;
    # startup must not fail merely because there is no sequence to repair.
    cur.execute(
        "SELECT pg_get_serial_sequence(%s, 'id') AS sequence_name",
        (records._qualified(spec),),
    )
    sequence_name = cur.fetchone()["sequence_name"]
    if not sequence_name:
        return current

    # Resolve the sequence through PostgreSQL's catalogs, then quote the
    # catalog-provided identifiers before reading its state. The table lock
    # serializes this check with normal INSERTs, so a writer cannot move the
    # sequence between max(id) and setval().
    cur.execute(
        """
        SELECT namespace.nspname AS sequence_schema, sequence.relname AS sequence_name
        FROM pg_class AS sequence
        JOIN pg_namespace AS namespace ON namespace.oid = sequence.relnamespace
        WHERE sequence.oid = %s::regclass
        """,
        (sequence_name,),
    )
    sequence = cur.fetchone()
    if not sequence:
        return current
    qualified_sequence = (
        f"{postgres_store.quote_identifier(sequence['sequence_schema'])}."
        f"{postgres_store.quote_identifier(sequence['sequence_name'])}"
    )
    cur.execute(f"SELECT last_value, is_called FROM {qualified_sequence}")
    sequence_state = cur.fetchone()
    last_value = sequence_state["last_value"]
    if sequence_state["is_called"] and last_value is not None and int(last_value) >= current:
        return current

    cur.execute(
        "SELECT setval(%s::regclass, %s, true) AS v",
        (sequence_name, max(current, int(last_value or 0), 1)),
    )
    return current

def sync_identity(table: str | TableSpec) -> int:
    """把 id 序列推到当前 max(id) 之后。

    迁移时保留了原有 id（被 codex_accounts 文件名和 account_action_tasks.account_id
    引用，不能重排），所以导入完必须复位序列，否则下一次插入会撞主键。
    """
    spec = records._resolve(table)
    records.init()
    with records._connect() as conn, conn.cursor() as cur:
        # Serialize with writers so an INSERT cannot allocate a new id between
        # max() and setval(), and never move the sequence behind used values.
        return records._sync_identity_cursor(cur, spec)
