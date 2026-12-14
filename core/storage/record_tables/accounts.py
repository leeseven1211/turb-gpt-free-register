"""注册账号的字段、生成列和索引定义。"""

from __future__ import annotations

from core.storage.account_filter_projections import password_change_expression
from core.storage.record_tables.spec import TableSpec
from core.storage.credential_fields import LIFECYCLE_COLUMNS


def _is_deactivated(payload: dict) -> bool:
    return any(
        str(payload.get(key) or "").strip().lower() == "deactivated"
        for key in ("account_status", "codex_status", "codex_credential_state")
    )


_ACCOUNT_PROMOTION_KIND_SQL = """CASE
    WHEN LOWER(COALESCE(plus_promo_kind, '')) IN
         ('free_trial', 'discount', 'other_promo', 'none', 'unknown')
      THEN LOWER(plus_promo_kind)
    WHEN plus_discount_eligible IS TRUE THEN 'discount'
    WHEN plus_promo_eligible IS TRUE OR plus_trial_eligible IS TRUE THEN 'unknown'
    ELSE 'none'
END"""

_ACCOUNT_PROMOTION_FILTER_SQL = f"""CASE
    WHEN COALESCE(current_plan_type, plan_type, '') <> ''
         AND LOWER(COALESCE(current_plan_type, plan_type, '')) <> 'free'
      THEN 'not_applicable'
    WHEN COALESCE(current_plan_type, plan_type, '') = ''
         OR COALESCE(plan_check_status, '') IN ('queued', 'running')
      THEN 'pending'
    WHEN COALESCE(plan_check_status, '') = 'failed'
      THEN CASE
        WHEN NULLIF(plan_last_success_at, '') IS NULL THEN 'failed'
        WHEN ({_ACCOUNT_PROMOTION_KIND_SQL}) = 'discount'
             AND plus_promo_discount_percentage = 50 THEN 'half_price'
        WHEN ({_ACCOUNT_PROMOTION_KIND_SQL}) = 'discount' THEN 'other_discount'
        ELSE ({_ACCOUNT_PROMOTION_KIND_SQL})
      END
    WHEN COALESCE(plan_check_status, '') <> 'success'
         AND plan_check_ok IS NOT TRUE
      THEN 'pending'
    WHEN ({_ACCOUNT_PROMOTION_KIND_SQL}) = 'discount'
         AND plus_promo_discount_percentage = 50 THEN 'half_price'
    WHEN ({_ACCOUNT_PROMOTION_KIND_SQL}) = 'discount' THEN 'other_discount'
    ELSE ({_ACCOUNT_PROMOTION_KIND_SQL})
END"""


ACCOUNTS = TableSpec(
    name="registered_accounts",
    promoted={
        "email": "TEXT NOT NULL",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
        "archived": "BOOLEAN NOT NULL DEFAULT FALSE",
        "email_source": "TEXT",
        # 邮箱收件能力与 OpenAI/Codex 账号状态相互独立。
        "email_invalid": "BOOLEAN NOT NULL DEFAULT FALSE",
        "plan_type": "TEXT",
        "current_plan_type": "TEXT",
        "plus_trial_eligible": "BOOLEAN",
        # Plus 优惠参与列表筛选和总览聚合，不能继续在热查询里逐行解析 JSONB。
        "plus_promo_eligible": "BOOLEAN",
        "plus_promo_kind": "TEXT",
        "plus_discount_eligible": "BOOLEAN",
        "plus_promo_campaign_id": "TEXT",
        "plus_promo_title": "TEXT",
        "plus_promo_summary": "TEXT",
        "plus_promo_discount_percentage": "DOUBLE PRECISION",
        "plus_promo_duration_num_periods": "INTEGER",
        "plus_promo_duration_period": "TEXT",
        "plus_promo_promotion_type": "TEXT",
        "plus_promo_promotion_type_label": "TEXT",
        "codex_status": "TEXT",
        # Codex 凭证资产、当前执行和最近结果是三条正交状态；codex_status 仅保留为兼容投影。
        "codex_credential_state": "TEXT",
        "codex_execution_status": "TEXT",
        "codex_last_run_status": "TEXT",
        "codex_active_run_id": "BIGINT",
        "plan_check_status": "TEXT",
        "plan_check_ok": "BOOLEAN",
        "plan_last_success_at": "TEXT",
        "live_check_status": "TEXT",
        "deactivation_mail_scan_status": "TEXT",
        "token_expires_at": "TEXT",
        **LIFECYCLE_COLUMNS,
        # /api/auth/session 的完整响应。与 access_token 分列，便于后续恢复
        # 浏览器登录态；普通账号列表和兼容导出不会返回该敏感字段。
        "chatgpt_session": "JSONB",
        # 抢占条件要用，但 payload 里叫 account_status，故为派生列
        "deactivated": "BOOLEAN NOT NULL DEFAULT FALSE",
    },
    generated={
        "account_password_change_required": f"""BOOLEAN GENERATED ALWAYS AS (
            {password_change_expression()}
        ) STORED""",
        "account_quota_value": """TEXT GENERATED ALWAYS AS (
            {schema}.project_account_quota_value(data->'quota_windows', data->>'quota_status', plan_check_status)
        ) STORED""",
        # 列表筛选/聚合不能每次解压并扫描账号的大 JSONB。由 PostgreSQL 随 data
        # 自动维护这些只读投影，业务写入仍只需要更新原字段。
        "account_has_access_token": """BOOLEAN GENERATED ALWAYS AS (
            NULLIF(BTRIM(COALESCE(data->>'access_token', '')), '') IS NOT NULL
        ) STORED""",
        "account_has_password": """BOOLEAN GENERATED ALWAYS AS (
            NULLIF(BTRIM(COALESCE(data->>'password', '')), '') IS NOT NULL
            OR NULLIF(BTRIM(COALESCE(data->>'login_password', '')), '') IS NOT NULL
            OR NULLIF(BTRIM(COALESCE(data->>'registration_password', '')), '') IS NOT NULL
            OR COALESCE(data->>'extra_json', '') ~
               '"(account_password|login_password|registration_password)"[[:space:]]*:[[:space:]]*"[^"[:space:]]+'
        ) STORED""",
        "account_totp_enabled": """BOOLEAN GENERATED ALWAYS AS (
            NULLIF(BTRIM(COALESCE(data->>'totp_secret', '')), '') IS NOT NULL
            OR LOWER(COALESCE(data->>'totp_enabled', 'false')) IN ('true', '1', 'yes')
        ) STORED""",
        "account_deactivation_detected": """BOOLEAN GENERATED ALWAYS AS (
            LOWER(COALESCE(data->>'deactivation_mail_detected', 'false')) IN ('true', '1', 'yes')
        ) STORED""",
        "account_promotion_value": f"""TEXT GENERATED ALWAYS AS (
            {_ACCOUNT_PROMOTION_FILTER_SQL}
        ) STORED""",
        # 管理列表的 facets 不能再逐行 detoast 大 JSONB；这些只读投影让聚合
        # 只扫窄列。字段语义必须与 admin_repository 原表达式保持完全一致。
        "account_status_text": """TEXT GENERATED ALWAYS AS (
            LOWER(COALESCE(NULLIF(BTRIM(data->>'account_status'), ''), 'active'))
        ) STORED""",
        "account_token_expired": """BOOLEAN GENERATED ALWAYS AS (
            LOWER(COALESCE(data->>'token_expired', 'false')) IN ('true', '1', 'yes')
        ) STORED""",
        "account_live_check_http_status": """TEXT GENERATED ALWAYS AS (
            BTRIM(COALESCE(data->>'live_check_http_status', ''))
        ) STORED""",
        "account_twofa_failed": """BOOLEAN GENERATED ALWAYS AS (
            COALESCE(data->>'extra_json', '') ~
            '"twofa"[[:space:]]*:[[:space:]]*\\{[^}]*"status"[[:space:]]*:[[:space:]]*"failed"'
        ) STORED""",
        # 注册驱动优先取账号自身元数据，缺失时才回退到最新注册任务。
        # 提升成生成列后，facets 不再为每个账号 detoast 7 KB 的 data。
        "account_registration_driver": """TEXT GENERATED ALWAYS AS (
            COALESCE(
                NULLIF(BTRIM(data->>'registration_driver'), ''),
                NULLIF(BTRIM(CASE
                    WHEN jsonb_typeof(data->'extra_json') = 'object'
                        THEN data #>> '{extra_json,registration_driver}'
                    WHEN jsonb_typeof(data->'extra_json') = 'string'
                         AND (data->>'extra_json') IS JSON OBJECT
                        THEN (data->>'extra_json')::jsonb->>'registration_driver'
                    ELSE NULL
                END), '')
            )
        ) STORED""",
        "account_totp_setup_pending": """BOOLEAN GENERATED ALWAYS AS (
            LOWER(COALESCE(
                CASE
                    WHEN jsonb_typeof(data->'extra_json') = 'object'
                        THEN data #>> '{extra_json,totp_setup_pending}'
                    WHEN jsonb_typeof(data->'extra_json') = 'string'
                         AND (data->>'extra_json') IS JSON OBJECT
                        THEN (data->>'extra_json')::jsonb->>'totp_setup_pending'
                    ELSE NULL
                END,
                'false'
            )) IN ('true', '1', 'yes')
        ) STORED""",
        "account_registration_region": """TEXT GENERATED ALWAYS AS (
            UPPER(BTRIM(COALESCE(data->>'registration_proxy_region', '')))
        ) STORED""",
        "account_user_name": """TEXT GENERATED ALWAYS AS (
            COALESCE(data->>'user_name', '')
        ) STORED""",
        "account_note": """TEXT GENERATED ALWAYS AS (
            COALESCE(data->>'note', '')
        ) STORED""",
        "account_has_plan_snapshot": """BOOLEAN GENERATED ALWAYS AS (
            jsonb_typeof(data->'plan_last_success_result_json') IN ('object', 'string')
        ) STORED""",
        "account_created_date": """DATE GENERATED ALWAYS AS (
            {schema}.parse_account_created_date(created_at)
        ) STORED""",
        "account_snapshot_presence": """TEXT GENERATED ALWAYS AS (
            {schema}.project_account_snapshot_presence(data->'plan_last_success_result_json')
        ) STORED""",
    },
    unique=("email",),
    indexes=(
        ("archived", "id"),
        ("plan_check_status",),
        ("codex_credential_state",),
        ("codex_execution_status",),
        ("live_check_status",),
        ("token_expires_at",),
        ("account_has_access_token",),
        ("account_has_password",),
        ("archived", "account_password_change_required", "id"),
        ("archived", "account_quota_value", "id"),
        ("account_totp_enabled",),
        ("account_deactivation_detected",),
        ("archived", "plus_promo_kind"),
        ("archived", "account_promotion_value", "id"),
        ("archived", "account_registration_region", "id"),
    ),
    derived={
        "deactivated": (
            ("account_status", "codex_status", "codex_credential_state"),
            _is_deactivated,
        ),
    },
)
