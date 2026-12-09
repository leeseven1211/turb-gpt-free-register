"""账号筛选事实的写时投影，热查询只读取生成列。"""
from core.accounts.password_status import PASSWORD_CHANGE_CODES, PASSWORD_CHANGE_MESSAGE
from core.storage import postgres


def password_change_expression(payload: str = "data") -> str:
    """保留历史错误推断和明确清除规则；表达式只用于生成列。"""
    status = f"{payload}->>'last_password_auth_status'"
    error = f"{payload}->>'last_auth_error_code'"
    live_error = f"{payload}->>'live_check_error'"
    codes = ", ".join("'" + code.replace("'", "''") + "'" for code in PASSWORD_CHANGE_CODES)
    message = PASSWORD_CHANGE_MESSAGE.replace("'", "''")

    def required(value: str) -> str:
        text = f"COALESCE({value}, '')"
        return f"(LOWER(BTRIM({text})) IN ({codes}) OR strpos({text}, '{message}') > 0)"

    return f"""(COALESCE({status}, '') = 'change_required'
        OR (NOT (COALESCE({status}, '') IN ('verified', 'accepted')
                     AND {error} IS NOT NULL AND {error} = '')
            AND ({required(error)} OR {required(live_error)})))"""


def ensure_functions(cur) -> None:
    """额度数组在写入时规范化，保留窗口优先于查询结果的展示语义。"""
    function = postgres.qualified("project_account_quota_value")
    cur.execute(f"""CREATE OR REPLACE FUNCTION {function}(
        windows jsonb, quota_status text, plan_status text)
        RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $projection$
        SELECT COALESCE((
            SELECT string_agg(q.kind, '+' ORDER BY CASE q.kind
                WHEN 'five_hour' THEN 0 WHEN 'daily' THEN 1 WHEN 'weekly' THEN 2
                WHEN 'monthly' THEN 3 WHEN 'custom' THEN 4 ELSE 5 END)
            FROM (
                SELECT DISTINCT CASE LOWER(w.value->>'kind')
                    WHEN 'five_hour' THEN 'five_hour' WHEN 'daily' THEN 'daily'
                    WHEN 'weekly' THEN 'weekly' WHEN 'monthly' THEN 'monthly'
                    WHEN 'custom' THEN 'custom' ELSE 'other' END AS kind
                FROM jsonb_array_elements(CASE WHEN jsonb_typeof(windows) = 'array'
                    THEN windows ELSE '[]'::jsonb END) AS w(value)
                WHERE w.value NOT IN ('null'::jsonb, 'false'::jsonb, '0'::jsonb, '\"\"'::jsonb)
            ) q
        ), CASE
            WHEN LOWER(COALESCE(quota_status, '')) IN ('queued', 'running')
              OR LOWER(COALESCE(plan_status, '')) IN ('queued', 'running') THEN 'pending'
            WHEN LOWER(COALESCE(quota_status, '')) = 'failed' THEN 'failed'
            WHEN LOWER(COALESCE(quota_status, '')) = 'success' THEN 'empty'
            ELSE 'unqueried' END)
        $projection$""")


def ensure_columns(cur, spec) -> None:
    """老表一次补齐两列，已有业务 payload 与时间戳保持原值。"""
    ensure_functions(cur)
    columns = ("account_password_change_required", "account_quota_value")
    additions = ", ".join(
        f"ADD COLUMN IF NOT EXISTS {postgres.quote_identifier(name)} "
        + spec.generated[name].replace("{schema}", postgres.quote_identifier(postgres.schema_name()))
        for name in columns
    )
    table = postgres.qualified(spec.name)
    cur.execute(f"ALTER TABLE {table} {additions}")
    for column in columns:
        index = postgres.quote_identifier(f"idx_{spec.name}_archived_{column}_id")
        cur.execute(f"CREATE INDEX IF NOT EXISTS {index} ON {table} (archived, {column}, id)")
