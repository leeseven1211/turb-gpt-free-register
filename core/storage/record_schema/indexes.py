"""行表增量的筛选生成列、索引和快照回填。"""

from __future__ import annotations

from core.storage import postgres as postgres_store
from core.storage import records
from core.storage.record_tables import ACCOUNTS, JOBS


def _ensure_account_normalized_email_index(cur) -> None:
    """补齐 Codex 账号关联的表达式索引，不覆盖同名但不兼容的已有对象。"""
    name = "idx_registered_accounts_normalized_email"
    cur.execute(
        "SELECT c.relkind, am.amname, i.indisunique, i.indisexclusion, "
        "i.indisvalid, i.indisready, i.indislive, i.indnkeyatts, i.indnatts, "
        "i.indkey::text, i.indoption::text, i.indpred IS NULL AS unfiltered, "
        "i.indrelid = to_regclass(%s) AS correct_table, "
        "i.indclass[0] = (SELECT op.oid FROM pg_opclass op "
        "WHERE op.opcmethod = am.oid AND op.opcnamespace = 'pg_catalog'::regnamespace "
        "AND op.opcname = 'text_ops' AND op.opcintype = 'text'::regtype "
        "AND op.opcdefault) AS default_text_ops, "
        "i.indcollation[0] = (SELECT a.attcollation FROM pg_attribute a "
        "WHERE a.attrelid = i.indrelid AND a.attname = 'email' "
        "AND a.attnum > 0 AND NOT a.attisdropped) AS email_collation, "
        "CASE WHEN i.indexrelid IS NOT NULL "
        "THEN pg_get_indexdef(c.oid, 1, false) END AS expression "
        "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "LEFT JOIN pg_index i ON i.indexrelid = c.oid "
        "LEFT JOIN pg_am am ON am.oid = c.relam "
        "WHERE n.nspname = %s AND c.relname = %s",
        (records._qualified(ACCOUNTS), postgres_store.schema_name(), name),
    )
    existing = cur.fetchone()
    if existing:
        # 单列反编译只给表达式；collation/opclass 必须核对各自目录 OID。
        expected = {
            "relkind": "i", "amname": "btree", "indisunique": False,
            "indisexclusion": False, "indisvalid": True, "indisready": True,
            "indislive": True, "indnkeyatts": 1, "indnatts": 1,
            "indkey": "0", "indoption": "0", "unfiltered": True,
            "correct_table": True, "default_text_ops": True, "email_collation": True,
            "expression": "lower(btrim(COALESCE(email, ''::text)))",
        }
        if any(existing[key] != value for key, value in expected.items()):
            raise RuntimeError(
                f"索引 {postgres_store.qualified(name)} 的定义或状态不符合预期；"
                "需要有效的非唯一账号规范邮箱 Btree 索引，初始化不会删除或重建已有对象"
            )
        return
    # 已在 init 的事务级 advisory lock 内。在线大表应先在事务外 CONCURRENTLY
    # 预建并 ANALYZE；这里为新库/旧库补建，不能在事务内使用 CONCURRENTLY。
    cur.execute(
        f"CREATE INDEX {postgres_store.quote_identifier(name)} "
        f"ON {records._qualified(ACCOUNTS)} (LOWER(BTRIM(COALESCE(email, ''))))"
    )
    # 表达式统计属于索引，只有新建时收集一次；正常重启不重复全表 ANALYZE。
    cur.execute(f"ANALYZE {records._qualified(ACCOUNTS)}")

_UI_QUERY_ACCOUNT_COLUMNS = (
    "account_totp_setup_pending",
    "account_registration_region",
    "account_user_name",
    "account_note",
    "account_has_plan_snapshot",
)

_UI_QUERY_JOB_COLUMNS = (
    "job_requested_status",
    "job_registration_driver",
)

def _ensure_ui_query_columns(cur) -> None:
    """为老库幂等补齐列表、分面与总览所需的窄生成列和复合索引。"""
    for spec, columns in (
        (ACCOUNTS, _UI_QUERY_ACCOUNT_COLUMNS),
        (JOBS, _UI_QUERY_JOB_COLUMNS),
    ):
        table = records._qualified(spec)
        additions = ", ".join(
            f"ADD COLUMN IF NOT EXISTS {postgres_store.quote_identifier(col)} {spec.generated[col]}"
            for col in columns
        )
        cur.execute(f"ALTER TABLE {table} {additions}")
    idx_cols = ("archived", "account_registration_region", "id")
    idx = postgres_store.quote_identifier(f"idx_{ACCOUNTS.name}_{'_'.join(idx_cols)}")
    rendered = ", ".join(postgres_store.quote_identifier(c) for c in idx_cols)
    cur.execute(f"CREATE INDEX IF NOT EXISTS {idx} ON {records._qualified(ACCOUNTS)} ({rendered})")

_UI_QUERY_R3_ACCOUNT_COLUMNS = (
    "account_created_date",
    "account_snapshot_presence",
)

def _ensure_ui_query_indexes_r2(cur) -> None:
    """为老库幂等补齐账号重跑投影所需的轻量索引，不触发整表重写。"""
    idx = postgres_store.quote_identifier(f"idx_{JOBS.name}_attempt_id")
    cur.execute(f"CREATE INDEX IF NOT EXISTS {idx} ON {records._qualified(JOBS)} (attempt_id)")

def _ensure_ui_query_r3(cur) -> None:
    """为老库幂等补齐账号入库日、快照优惠存在性生成列及覆盖索引。"""
    records._ensure_account_helper_functions(cur)
    additions = ", ".join(
        f"ADD COLUMN IF NOT EXISTS {postgres_store.quote_identifier(col)} {records._render_generated_sql(ACCOUNTS.generated[col])}"
        for col in _UI_QUERY_R3_ACCOUNT_COLUMNS
    )
    cur.execute(f"ALTER TABLE {records._qualified(ACCOUNTS)} {additions}")
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS "
        f"{postgres_store.quote_identifier('idx_registered_accounts_created_date_cover')} "
        f"ON {records._qualified(ACCOUNTS)} (account_created_date, id) "
        "INCLUDE (archived, current_plan_type, plan_type, account_promotion_value, account_snapshot_presence)"
    )
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS "
        f"{postgres_store.quote_identifier('idx_registration_jobs_id_status_created')} "
        f"ON {records._qualified(JOBS)} (id) INCLUDE (status, created_at)"
    )
    cur.execute(f"ANALYZE {records._qualified(ACCOUNTS)}")
    cur.execute(f"ANALYZE {records._qualified(JOBS)}")

def _ensure_account_original_email_index(cur) -> None:
    """为换绑前的原邮箱表达式补齐部分索引，避免全表扫描解压 TOAST data。"""
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS "
        f"{postgres_store.quote_identifier('idx_registered_accounts_original_email')} "
        f"ON {records._qualified(ACCOUNTS)} "
        "(LOWER(BTRIM(SPLIT_PART(SPLIT_PART(COALESCE(data->>'original_email_line',''),'----',1),'====',1)))) "
        "WHERE COALESCE(data->>'original_email_line', '') <> ''"
    )

def _ensure_perf_indexes(cur) -> None:
    """补齐邮箱归属与列表查询的轻量部分索引。"""
    records._ensure_account_original_email_index(cur)

def _ensure_snapshot_presence_null_safety(cur) -> None:
    """更新快照分类函数，只重算旧版误判为无优惠的生成列，保留业务字段。"""
    records._ensure_account_helper_functions(cur)
    presence_fn = postgres_store.qualified("project_account_snapshot_presence")
    # 只更新生成列，避免 UPDATE OF data 触发器改写兼容优惠字段。
    cur.execute(
        f"UPDATE {records._qualified(ACCOUNTS)} SET account_snapshot_presence = DEFAULT "
        "WHERE account_snapshot_presence = 'none' "
        f"AND {presence_fn}(data->'plan_last_success_result_json') "
        "IS DISTINCT FROM account_snapshot_presence"
    )


def ensure_batch_email_indexes(cur):
    """v13 沿用历史匹配所用的 lower(email)，不改变 claim_key 的唯一性。"""
    for spec in (records.REGISTRATION_BATCH_EMAIL_CLAIMS, JOBS):
        name = f"idx_{spec.name}_batch_email_lower"
        table = records._qualified(spec)
        cur.execute(f"CREATE INDEX IF NOT EXISTS {postgres_store.quote_identifier(name)} "
                    f"ON {table} (batch_id, lower(email))")
        # 已在线预建的同名对象也要核验，尤其不能跳过中断构建遗留的无效索引。
        cur.execute("""
            SELECT 1 FROM pg_index i
            JOIN pg_class c ON c.oid=i.indexrelid
            JOIN pg_am am ON am.oid=c.relam
            JOIN pg_attribute b ON b.attrelid=i.indrelid AND b.attnum=i.indkey[0]
            JOIN pg_attribute e ON e.attrelid=i.indrelid AND e.attname='email'
            JOIN pg_opclass op ON op.oid=i.indclass[0]
            WHERE i.indexrelid=to_regclass(%s) AND i.indrelid=to_regclass(%s)
              AND am.amname='btree' AND NOT i.indisunique AND NOT i.indisexclusion
              AND i.indisvalid AND i.indisready AND i.indislive AND i.indpred IS NULL
              AND i.indnatts=2 AND i.indnkeyatts=2 AND i.indoption::text='0 0'
              AND b.attname='batch_id' AND NOT b.attisdropped AND NOT e.attisdropped
              AND i.indkey[1]=0 AND pg_get_indexdef(i.indexrelid,2,false)='lower(email)'
              AND i.indcollation[0]=b.attcollation AND i.indcollation[1]=e.attcollation
              AND op.opcnamespace='pg_catalog'::regnamespace AND op.opcname='text_ops'
              AND i.indclass[1]=op.oid
        """, (postgres_store.qualified(name), table))
        if not cur.fetchone():
            raise RuntimeError(f"批内邮箱索引 {name} 的定义或状态不符合预期")
