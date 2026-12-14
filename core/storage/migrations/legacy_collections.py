"""旧 JSON 集合迁移的只读读取、行写入与独立字段对账。"""
from psycopg.rows import dict_row

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.records import CODEX_CREDENTIALS, JOBS

DROP_FIELDS = {"copy_line"}
# Codex 迁移投影每次读取都会重新计算这两个运行时字段：updated_at 是本次投影时间，
# oauth_seconds_left 会随时钟递减。它们不是旧集合里的源字段，不能参与逐字段对账。
CODEX_VOLATILE_FIELDS = {"updated_at", "oauth_seconds_left"}


def load_collection_readonly(name: str) -> tuple[bool, object]:
    """读取旧集合但不触发 ``ensure_schema``，保证 dry-run 不执行 DDL。"""
    table = postgres_store.qualified("app_collections")
    relation = f"{postgres_store.schema_name()}.app_collections"
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS relation", (relation,))
        if cur.fetchone()["relation"] is None:
            return False, None
        cur.execute(f"SELECT payload FROM {table} WHERE name = %s", (name,))
        row = cur.fetchone()
    return (False, None) if row is None else (True, row["payload"])

def normalise(record: dict, spec) -> dict:
    spec = _target_spec(spec)
    out = {k: v for k, v in record.items() if k not in DROP_FIELDS}
    # created_at / updated_at 在表里是 NOT NULL，历史记录偶有缺失
    stamp = out.get("created_at") or out.get("updated_at") or "1970-01-01T00:00:00"
    out["created_at"] = out.get("created_at") or stamp
    out["updated_at"] = out.get("updated_at") or stamp
    if spec is not JOBS and not str(out.get("email") or "").strip():
        out["email"] = ""
    return out

def do_apply(collection: str, spec, rows: list[dict], origin: str) -> tuple[int, list[str]]:
    spec = _target_spec(spec)
    inserted, errors = 0, []
    existing_rows = record_store.list_rows(spec, order_by="id")
    existing_ids = {r["id"] for r in existing_rows}
    unique_col = spec.unique[0] if spec.unique else None
    existing_unique = {r.get(unique_col) for r in existing_rows} if unique_col else set()
    with record_store.transaction() as conn:
        for record in rows:
            payload = normalise(record, spec)
            rid = payload.get("id")
            if rid is not None and int(rid) in existing_ids:
                continue   # 幂等：重复执行不会翻倍
            if unique_col and payload.get(unique_col) in existing_unique:
                continue
            try:
                record_store.insert_row(spec, payload, conn=conn)
                inserted += 1
            except Exception as exc:
                errors.append(f"{spec.name} id={rid}: {type(exc).__name__}: {exc}")
    record_store.sync_identity(spec)
    return inserted, errors

def do_verify(collection: str, spec, rows: list[dict], origin: str) -> list[str]:
    """逐条比对：表里的记录必须能完整还原出源 blob 的每个字段。"""
    spec = _target_spec(spec)
    problems = []
    ignored_fields = DROP_FIELDS | (CODEX_VOLATILE_FIELDS if spec is CODEX_CREDENTIALS else set())
    stored = record_store.list_rows(spec, order_by="id")
    unique_col = spec.unique[0] if spec.unique else None
    use_unique = bool(unique_col and rows and all(row.get("id") is None for row in rows))
    table_rows = {
        (row.get(unique_col) if use_unique else row["id"]): row
        for row in stored
    }
    if len(table_rows) != len(rows):
        problems.append(f"{spec.name}: 条数不一致，源 {len(rows)} vs 表 {len(table_rows)}")

    for record in rows:
        rid = record.get(unique_col) if use_unique else record.get("id")
        got = table_rows.get(rid)
        if got is None:
            problems.append(f"{spec.name} id={rid}: 表里缺失")
            continue
        for key, want in record.items():
            if key in ignored_fields:
                continue
            have = got.get(key)
            if have != want:
                problems.append(
                    f"{spec.name} id={rid} 字段 {key}: 源={want!r:.60} 表={have!r:.60}")
    return problems


def existing_count(table_name):
    relation = f"{postgres_store.schema_name()}.{table_name}"
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS relation", (relation,))
        if cur.fetchone()["relation"] is None:
            existing = 0
        else:
            cur.execute(f"SELECT COUNT(*) AS total FROM {postgres_store.qualified(table_name)}")
            existing = int(cur.fetchone()["total"] or 0)
    return existing


def check_connection():
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")


def _target_spec(value):
    if not isinstance(value, str):
        return value
    targets = {spec.name: spec for spec in (
        record_store.ACCOUNTS, record_store.JOBS, record_store.OUTLOOK_POOL,
        record_store.GENERIC_API_POOL, record_store.DOMAIN_POOL,
        record_store.ICLOUD_HIDE_POOL, record_store.CODEX_CREDENTIALS,
    )}
    return targets[value]


def migration_count(target):
    if not isinstance(target, str):
        raise ValueError("legacy_collection_target_invalid")
    return existing_count(_target_spec(target).name)


def prepare_rows():
    postgres_store.require_ready()
    record_store.init()


def migration_schema():
    return postgres_store.schema_name()


def codex_payload(filename, content):
    from core.storage.codex.credential_writes import _codex_payload
    return _codex_payload(filename, content)


def apply_collection(target, rows, origin):
    """公开迁移只接受固定关系标签，不接受调用方构造的表定义。"""
    if not isinstance(target, str):
        raise ValueError("legacy_collection_target_invalid")
    return do_apply(target, _target_spec(target), rows, origin)


def verify_collection(target, rows, origin):
    if not isinstance(target, str):
        raise ValueError("legacy_collection_target_invalid")
    return do_verify(target, _target_spec(target), rows, origin)
