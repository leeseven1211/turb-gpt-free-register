"""Codex 历史凭据补缺的身份读取与锁内写入。"""
from core.storage import db_legacy as db
from core.storage import postgres as postgres_store
from core.storage import records as record_store


def _existing_metadata(table: str, columns: tuple[str, ...] = ("filename",)) -> list[dict]:
    """不调用 init，保证 dry-run 不执行建表或其他迁移。"""
    qualified = postgres_store.qualified(table)
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (qualified,))
        if cur.fetchone()[0] is None:
            return []
        selected = ", ".join(postgres_store.quote_identifier(column) for column in columns)
        cur.execute(f"SELECT {selected} FROM {qualified}")
        return [dict(zip(columns, row)) for row in cur.fetchall()]

def _identity(filename: str, content: dict) -> tuple[str, tuple[str, ...]]:
    """沿用运行时锁和查询身份；邮箱及套餐比较不区分大小写。"""
    lock_key, identity = db._codex_identity_lock_key(filename, content)
    if identity[0] == "email_plan":
        identity = (identity[0], str(identity[1]).lower(), str(identity[2]).lower())
    return lock_key, identity

def _identity_exists(identity: tuple[str, ...], rows: list[dict]) -> bool:
    if identity[0] == "account_id":
        return any(str(row.get("account_id") or "") == identity[1] for row in rows)
    if identity[0] == "account_email":
        return any(
            str(row.get("account_id") or "") == identity[1]
            and str(row.get("email") or "").strip().lower() == identity[2]
            for row in rows
        )
    return any(
        str(row.get("email") or "").lower() == identity[1]
        and str(row.get("plan") or "").lower() == identity[2]
        for row in rows
    )

def _current_credential_match(conn, filename: str, identity: tuple[str, ...]) -> str | None:
    """在运行时身份锁内重查，防止 dry-run 之后并发授权或更名造成重复。"""
    table = postgres_store.qualified("codex_credentials")
    with conn.cursor() as cur:
        cur.execute(f"SELECT 1 FROM {table} WHERE filename = %s LIMIT 1", (filename,))
        if cur.fetchone() is not None:
            return "filename"
        if identity[0] == "account_id":
            cur.execute(f"SELECT 1 FROM {table} WHERE account_id = %s LIMIT 1", (identity[1],))
        elif identity[0] == "account_email":
            cur.execute(
                f"SELECT 1 FROM {table} WHERE account_id = %s "
                "AND lower(btrim(COALESCE(email, ''))) = %s LIMIT 1",
                identity[1:],
            )
        else:
            cur.execute(
                f"SELECT 1 FROM {table} WHERE lower(COALESCE(email, '')) = %s "
                "AND lower(COALESCE(plan, '')) = %s LIMIT 1",
                identity[1:],
            )
        return "identity" if cur.fetchone() is not None else None


def apply_pending(pending, report):
    record_store.init()
    # 先完成所有解析和校验，再在同一事务补缺；并发新增由唯一索引兜底。
    with record_store.transaction() as conn:
        # 全部锁按稳定顺序获取，两个迁移进程扫描目录顺序不同时也不会互相死锁。
        lock_keys = sorted({
            _identity(payload["filename"], payload["content"])[0]
            for kind, payload in pending if kind == "credentials"
        })
        for lock_key in lock_keys:
            record_store.advisory_xact_lock(conn, lock_key)
        for kind, payload in pending:
            spec = record_store.CODEX_CREDENTIALS if kind == "credentials" else record_store.CODEX_CALLBACK_RECEIPTS
            if kind == "credentials":
                identity = _identity(payload["filename"], payload["content"])[1]
                current_match = _current_credential_match(conn, payload["filename"], identity)
                if current_match:
                    report["missing_credentials"] -= 1
                    report["existing_credentials" if current_match == "filename" else "existing_identity_credentials"] += 1
                    continue
            if record_store.insert_row_if_absent(spec, "filename", payload, conn=conn) is not None:
                report[f"inserted_{kind}"] += 1


def existing_snapshot():
    """历史补缺只允许读取既定凭据身份与回执文件名。"""
    return (_existing_metadata("codex_credentials", ("filename", "email", "plan", "account_id")),
            _existing_metadata("codex_callback_receipts"))


def credential_identity(filename, content):
    return _identity(filename, content)


def identity_present(identity, rows):
    return _identity_exists(identity, rows)


def credential_payload(filename, content):
    return db._codex_payload(filename, content)


def database_error_category(error):
    """数据库异常只对外提供分类，不泄露连接或原始异常文本。"""
    import psycopg
    from psycopg_pool import PoolTimeout
    if isinstance(error, (psycopg.Error, PoolTimeout)):
        return f"database_{getattr(error, 'sqlstate', None) or type(error).__name__}"
    return None
