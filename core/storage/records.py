# -*- coding: utf-8 -*-
"""行级记录存储。

与 `core.storage.postgres` 的对照关系：
    postgres_store  —— 一个集合 = app_collections 里的一行 JSONB blob
    record_store    —— 一条业务记录 = 一行，可行级 UPDATE、可跨进程原子抢占

blob 方案的代价是改一个字段要读全量、写全量：并发下互相覆盖，`threading.RLock`
只保进程内，CLI 与 WebUI 是两个进程，抢占语义实际失效。本模块把四个核心集合
换成真正的表来解决这两件事。

字段策略是"提升列 + JSONB"混合：账号有 85 个字段且高度稀疏（live_check_* 只覆盖
11/233，codex_agent_* 只有 1 条），还在持续新增。全部拆成列会让"加个功能"变成
"写一次 migration"，所以只把进 WHERE / ORDER BY / 抢占条件的字段提升为真列，
其余留在 `data jsonb` 里。

schema 跟随 `postgres_store.schema_name()`（TURB_DB_SCHEMA，默认 public），
测试因此可以指向临时 schema。
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterable

from core.storage import postgres as postgres_store
from core.storage.task_query_context import readonly_task_query
from core.storage.account_filter_projections import password_change_expression

_LOCK = threading.RLock()
_READY_KEY = ""
_FORCE_SCHEMA_CHECK = False
# 修改记录表定义、索引或兼容回填时递增版本。每个 schema 独立记录迁移结果。
_BASE_SCHEMA_VERSION = 1
_EMAIL_INVENTORY_SCHEMA_VERSION = 2
_PROMOTION_OFFERS_SCHEMA_VERSION = 3
_UI_QUERY_COLUMNS_SCHEMA_VERSION = 4
_UI_QUERY_INDEXES_R2_SCHEMA_VERSION = 5
_UI_QUERY_R3_SCHEMA_VERSION = 6
_SNAPSHOT_PRESENCE_NULL_SAFETY_SCHEMA_VERSION = 7
_PERF_INDEXES_SCHEMA_VERSION = 8
_ACCOUNT_FILTER_PROJECTIONS_SCHEMA_VERSION = 9
_RETIRED_FEATURES_SCHEMA_VERSION = 10
_SCHEMA_VERSION = _RETIRED_FEATURES_SCHEMA_VERSION
_SCHEMA_MIGRATIONS = "record_store_schema_migrations"


def _record_schema_lock_key() -> str:
    return f"record-store-schema:{postgres_store.schema_name()}"


def _record_schema_online_gate_key() -> str:
    return f"record-store-schema-online-gate:{postgres_store.schema_name()}"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ============================================================
# 表定义
# ============================================================

@dataclass(frozen=True)
class TableSpec:
    """一张表的结构。

    promoted: 列名 -> SQL 类型。这些列同时也是 payload 里的同名字段，读出来时
              会合并回扁平 dict，调用方感知不到拆分。
    derived:  列名 -> (来源字段, 计算函数)。用于 payload 里没有同名字段、但需要
              索引的列（例如 deactivated 由 account_status 推导）。部分更新时，
              只有来源字段出现在本次改动里才重算，避免无关更新把它连带清零。
    """
    name: str
    promoted: dict[str, str]
    generated: dict[str, str] = field(default_factory=dict)
    unique: tuple[str, ...] = ()
    indexes: tuple[tuple[str, ...], ...] = ()
    partial_unique: tuple[tuple[tuple[str, ...], str], ...] = ()
    derived: dict[str, tuple[tuple[str, ...], Any]] = field(default_factory=dict)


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

JOBS = TableSpec(
    name="registration_jobs",
    promoted={
        "job_uuid": "TEXT",
        "email": "TEXT",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
        "status": "TEXT",
        "job_type": "TEXT",
        "batch_id": "TEXT",
        "account_id": "BIGINT",
        # RegistrationAttempt is the durable business intent.  Keep the legacy
        # registration_jobs row as an execution record, linked explicitly rather
        # than inferring the relationship from email/root_job_id.
        "attempt_id": "BIGINT",
        "execution_id": "TEXT",
        "action_type": "TEXT",
        "worker_pid": "INTEGER",
        "heartbeat_at": "TEXT",
        "interrupted_at": "TEXT",
        "root_job_id": "BIGINT",
        "parent_job_id": "BIGINT",
    },
    unique=("job_uuid",),
    indexes=(
        ("status", "id"), ("batch_id",), ("account_id",), ("root_job_id",),
        # 账号页原注册重跑投影按 attempt_id 关联任务链，避免全表扫描 registration_jobs。
        ("attempt_id",),
        # 账号 facets 的注册驱动回退会按 account_id 取最新任务；复合索引把
        # 排序也放进索引，避免每个账号再排一次。
        ("account_id", "id"),
        ("batch_id", "job_batch_index", "id"),
    ),
    generated={
        # 任务列表、dashboard 与 facets 都按这些配置判定展示状态。它们原本
        # 每次从 data 里取，单条任务 data 里的 progress_steps 可达 1 MB，
        # 8,000 条任务会产生大量 TOAST 解压。生成列把成本移到写入一次。
        "job_config_password_enabled": """BOOLEAN GENERATED ALWAYS AS (
            COALESCE((data #>> '{config_snapshot,password_enabled}')::boolean, TRUE)
        ) STORED""",
        "job_config_plan_check_enabled": """BOOLEAN GENERATED ALWAYS AS (
            COALESCE((data #>> '{config_snapshot,plan_check_enabled}')::boolean, TRUE)
        ) STORED""",
        "job_config_twofa_enabled": """BOOLEAN GENERATED ALWAYS AS (
            COALESCE((data #>> '{config_snapshot,twofa_enabled}')::boolean, TRUE)
        ) STORED""",
        "job_config_codex_enabled": """BOOLEAN GENERATED ALWAYS AS (
            COALESCE((data #>> '{config_snapshot,codex_enabled}')::boolean, TRUE)
        ) STORED""",
        "job_batch_index": """INTEGER GENERATED ALWAYS AS (
            CASE WHEN COALESCE(data->>'batch_index', '') ~ '^[0-9]+$'
                 THEN (data->>'batch_index')::INTEGER ELSE NULL END
        ) STORED""",
        "job_retry_attempt": """INTEGER GENERATED ALWAYS AS (
            CASE WHEN COALESCE(data->>'retry_attempt', '') ~ '^[0-9]+$'
                 THEN (data->>'retry_attempt')::INTEGER ELSE NULL END
        ) STORED""",
        "job_twofa_state": """TEXT GENERATED ALWAYS AS (
            COALESCE(data#>>'{progress_steps,twofa,state}', '')
        ) STORED""",
        "job_email_source": """TEXT GENERATED ALWAYS AS (
            COALESCE(data->>'email_source', '')
        ) STORED""",
        "job_requested_status": """TEXT GENERATED ALWAYS AS (
            LOWER(BTRIM(COALESCE(data->>'requested_status', '')))
        ) STORED""",
        "job_registration_driver": """TEXT GENERATED ALWAYS AS (
            LOWER(BTRIM(COALESCE(data #>> '{config_snapshot,registration_driver}', '')))
        ) STORED""",
    },
)

# 注册批次内的邮箱领取历史。邮箱池在注册未消费时会回收到 available；如果同一批次
# 还有排队任务，后续任务不能再次领取这个地址，否则一个远端账号可能被两个任务并行
# 操作。这个表只记录批次内的历史，不改变邮箱池跨批次复用的既有语义。
REGISTRATION_BATCH_EMAIL_CLAIMS = TableSpec(
    name="registration_batch_email_claims",
    promoted={
        "claim_key": "TEXT NOT NULL",
        "batch_id": "TEXT NOT NULL",
        "email": "TEXT NOT NULL",
        "job_id": "BIGINT",
        "email_source": "TEXT",
        "claimed_at": "TEXT NOT NULL",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
    },
    unique=("claim_key",),
    indexes=(("batch_id", "id"), ("email",)),
)

_POOL_PROMOTED = {
    "email": "TEXT NOT NULL",
    "created_at": "TEXT NOT NULL",
    "updated_at": "TEXT NOT NULL",
    "status": "TEXT",
    "used_at": "TEXT",
    "registered_account_id": "BIGINT",
}

OUTLOOK_POOL = TableSpec(
    name="email_pool_outlook",
    promoted=dict(_POOL_PROMOTED),
    unique=("email",),
    indexes=(("status", "id"),),
)

GENERIC_API_POOL = TableSpec(
    name="email_pool_generic_api",
    promoted=dict(_POOL_PROMOTED),
    unique=("email",),
    indexes=(("status", "id"),),
)

DOMAIN_POOL = TableSpec(
    name="email_pool_domain",
    promoted=dict(_POOL_PROMOTED),
    unique=("email",),
    indexes=(("status", "id"),),
)

ICLOUD_HIDE_POOL = TableSpec(
    name="email_pool_icloud_hide",
    promoted={
        **_POOL_PROMOTED,
        "account_id": "TEXT",
    },
    unique=("email",),
    indexes=(("status", "id"), ("account_id", "id")),
)

EMAIL_BUTLER_POOL = TableSpec(
    name="email_pool_butler",
    promoted=dict(_POOL_PROMOTED),
    unique=("email",),
    indexes=(("status", "id"),),
)

LOCAL_EMAIL_CLAIMS = TableSpec(
    name="local_email_claims",
    promoted={
        "acquisition_id": "TEXT NOT NULL", "owner_kind": "TEXT NOT NULL", "owner_id": "TEXT NOT NULL",
        "source": "TEXT NOT NULL", "pool_id": "BIGINT NOT NULL", "address_norm": "TEXT NOT NULL",
        "status": "TEXT NOT NULL", "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    unique=("acquisition_id", "address_norm"),
    indexes=(("source", "pool_id"), ("owner_kind", "owner_id")),
)

# 完整业务地址独立于母邮箱库存，派生配额按历史累计，不能因失败或换绑回收。
EMAIL_ADDRESS_ALLOCATIONS = TableSpec(
    name="email_address_allocations",
    promoted={
        "address": "TEXT NOT NULL", "address_norm": "TEXT NOT NULL",
        "source": "TEXT NOT NULL", "parent_kind": "TEXT NOT NULL", "parent_id": "BIGINT NOT NULL",
        "parent_address": "TEXT NOT NULL", "inbox_profile_id": "BIGINT NOT NULL",
        "strategy": "TEXT NOT NULL", "tag": "TEXT NOT NULL", "generation_key": "TEXT", "acquisition_id": "TEXT",
        "owner_kind": "TEXT", "owner_id": "TEXT", "state": "TEXT NOT NULL",
        "account_id": "BIGINT", "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    unique=("address_norm", "acquisition_id", "generation_key"),
    indexes=(("source", "parent_id"), ("owner_kind", "owner_id"), ("account_id",), ("state",), ("source", "state", "id")),
)

EMAIL_ADDRESS_GENERATION_REQUESTS = TableSpec(
    name="email_address_generation_requests",
    promoted={
        "request_id": "TEXT NOT NULL", "source": "TEXT NOT NULL", "requested": "INTEGER NOT NULL",
        "parent_id": "BIGINT", "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    unique=("request_id",),
)

EMAIL_BUTLER_CLAIM_INTENTS = TableSpec(
    name="email_butler_claim_intents",
    promoted={
        "acquisition_id": "TEXT NOT NULL", "owner_kind": "TEXT NOT NULL", "owner_id": "TEXT NOT NULL",
        "status": "TEXT NOT NULL", "address_norm": "TEXT", "api_base": "TEXT NOT NULL",
        "credential_ref": "TEXT NOT NULL", "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    unique=("acquisition_id",),
    indexes=(("address_norm",), ("owner_kind", "owner_id"), ("status",)),
)

EMAIL_BUTLER_IMPORT_PREVIEWS = TableSpec(
    name="email_butler_import_previews",
    promoted={"preview_token": "TEXT NOT NULL", "expires_at": "TIMESTAMPTZ NOT NULL",
              "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL"},
    unique=("preview_token",),
    indexes=(("expires_at",),),
)

EMAIL_BUTLER_IMPORT_BATCHES = TableSpec(
    name="email_butler_import_batches",
    promoted={"batch_id": "TEXT NOT NULL", "request_id": "TEXT NOT NULL",
              "preview_token": "TEXT NOT NULL", "status": "TEXT NOT NULL",
              "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL"},
    unique=("batch_id", "request_id"),
    indexes=(("status", "id"),),
)

EMAIL_BUTLER_IMPORT_ITEMS = TableSpec(
    name="email_butler_import_items",
    promoted={"batch_id": "TEXT NOT NULL", "position": "BIGINT NOT NULL",
              "address_norm": "TEXT NOT NULL", "acquisition_id": "TEXT NOT NULL",
              "status": "TEXT NOT NULL", "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL"},
    indexes=(("batch_id", "position"), ("address_norm", "status")),
    partial_unique=((("batch_id", "position"), "TRUE"),),
)

EMAIL_INBOX_PROFILES = TableSpec(
    name="email_inbox_profiles",
    promoted={
        "inbox_key": "TEXT NOT NULL", "revision": "BIGINT NOT NULL", "connector": "TEXT NOT NULL",
        "credential_ref": "TEXT NOT NULL", "state": "TEXT NOT NULL",
        "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    indexes=(("inbox_key", "revision"), ("state",)),
    partial_unique=((("inbox_key", "revision"), "TRUE"),),
)

EMAIL_BUTLER_LEASE_BINDINGS = TableSpec(
    name="email_butler_lease_bindings",
    promoted={
        "binding_key": "TEXT NOT NULL", "address_norm": "TEXT NOT NULL",
        "api_base": "TEXT NOT NULL", "client_id": "TEXT NOT NULL",
        "lease_id": "TEXT NOT NULL", "service": "TEXT NOT NULL", "status": "TEXT NOT NULL",
        "credential_ref": "TEXT", "acquisition_id": "TEXT", "expires_at": "TIMESTAMPTZ",
        "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    unique=("binding_key",),
    indexes=(("api_base", "address_norm", "service"), ("lease_id",), ("acquisition_id",)),
)

EMAIL_USAGE_REPORTS = TableSpec(
    name="email_usage_reports",
    promoted={
        "event_key": "TEXT NOT NULL", "operation_id": "TEXT NOT NULL",
        "address_norm": "TEXT NOT NULL", "source": "TEXT NOT NULL", "result": "TEXT NOT NULL",
        "state": "TEXT NOT NULL", "attempts": "INTEGER NOT NULL DEFAULT 0",
        "next_attempt_at": "TIMESTAMPTZ", "lease_owner": "TEXT", "lease_until": "TIMESTAMPTZ",
        "delivered_at": "TIMESTAMPTZ", "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    unique=("event_key",),
    indexes=(("state", "next_attempt_at"), ("address_norm", "result"), ("lease_until",)),
)

EMAIL_OTP_REQUESTS = TableSpec(
    name="email_otp_requests",
    promoted={
        "address_key": "TEXT NOT NULL", "address_binding_id": "BIGINT",
        "owner_kind": "TEXT NOT NULL", "owner_id": "TEXT NOT NULL", "attempt_id": "BIGINT",
        "challenge_id": "TEXT NOT NULL", "send_generation": "BIGINT NOT NULL",
        "requested_at": "TEXT NOT NULL", "send_state": "TEXT NOT NULL", "state": "TEXT NOT NULL",
        "candidate_message_key": "TEXT", "submission_state": "TEXT NOT NULL",
        "execution_token": "TEXT NOT NULL", "fence": "BIGINT NOT NULL", "lease_expires_at": "TEXT NOT NULL",
        "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    indexes=(("address_key", "id"), ("address_binding_id",), ("state", "lease_expires_at")),
    partial_unique=((("address_key",), "state = 'active'"),),
)

# 导入事实和退号意图与本地变更一起提交，远端回执不依赖进程内存。
EMAIL_SERVICE_SYNC = TableSpec(
    name="email_service_sync",
    promoted={
        "event_key": "TEXT NOT NULL", "kind": "TEXT NOT NULL", "address_norm": "TEXT NOT NULL",
        "source": "TEXT NOT NULL", "pool_id": "BIGINT", "state": "TEXT NOT NULL",
        "attempts": "INTEGER NOT NULL DEFAULT 0", "next_attempt_at": "TIMESTAMPTZ",
        "lease_owner": "TEXT", "lease_until": "TIMESTAMPTZ", "delivered_at": "TIMESTAMPTZ",
        "created_at": "TEXT NOT NULL", "updated_at": "TEXT NOT NULL",
    },
    unique=("event_key",),
    indexes=(("state", "next_attempt_at"), ("address_norm", "kind"), ("lease_until",)),
)

CODEX_CREDENTIALS = TableSpec(
    name="codex_credentials",
    promoted={
        "filename": "TEXT NOT NULL",
        "email": "TEXT",
        "plan": "TEXT",
        "account_id": "TEXT",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
        "mtime": "TEXT",
        "archived": "BOOLEAN NOT NULL DEFAULT FALSE",
        "exported_count": "BIGINT NOT NULL DEFAULT 0",
        "oauth_status": "TEXT",
        "oauth_expires_at": "TEXT",
        "oauth_account_status": "TEXT",
        "oauth_account_status_reason": "TEXT",
        "oauth_account_status_at": "TEXT",
        "oauth_reauth_required": "BOOLEAN NOT NULL DEFAULT FALSE",
    },
    unique=("filename",),
    indexes=(("archived", "id"), ("email",), ("account_id",), ("oauth_status",)),
)

CODEX_CALLBACK_RECEIPTS = TableSpec(
    name="codex_callback_receipts",
    promoted={
        "filename": "TEXT NOT NULL",
        "email": "TEXT",
        "source": "TEXT NOT NULL",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
    },
    unique=("filename",),
    indexes=(("email",), ("source",)),
)

PROXY_LEASES = TableSpec(
    name="proxy_leases",
    promoted={
        "lease_id": "TEXT NOT NULL",
        "provider": "TEXT NOT NULL",
        "endpoint": "TEXT NOT NULL",
        "endpoint_owner": "BOOLEAN NOT NULL DEFAULT TRUE",
        "proxy_url": "TEXT",
        "exit_ip": "TEXT",
        "region": "TEXT",
        "state": "TEXT NOT NULL",
        "acquired_at": "TEXT NOT NULL",
        "expires_at": "TEXT",
        "recent_until": "TEXT",
        "released_at": "TEXT",
        "batch_id": "TEXT",
        "job_id": "TEXT",
        # These links are intentionally nullable: a route can exist before an
        # account or durable operation row is created.  They are correlation
        # facts, not ownership foreign keys, so historical rows remain valid
        # during the operation/registration migration.
        "account_id": "BIGINT",
        "purpose": "TEXT",
        "operation_task_id": "BIGINT",
        "operation_run_id": "BIGINT",
        "registration_job_id": "BIGINT",
        "route_attempt_no": "INTEGER",
        "release_reason": "TEXT",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
    },
    unique=("lease_id",),
    indexes=(
        ("state", "recent_until"),
        ("batch_id",),
        ("job_id",),
        ("account_id", "created_at"),
        ("operation_task_id", "operation_run_id"),
        ("registration_job_id", "route_attempt_no"),
        ("purpose", "created_at"),
        ("exit_ip", "purpose", "expires_at"),
    ),
    partial_unique=(
        (("endpoint",), '"endpoint_owner" = TRUE AND "state" IN (\'pending\', \'leased\', \'recent\')'),
        (("exit_ip",), '"exit_ip" IS NOT NULL AND "state" IN (\'leased\', \'recent\')'),
    ),
)

PROXY_POOL_RESOURCES = TableSpec(
    name="proxy_pool_resources",
    promoted={
        "resource_id": "TEXT NOT NULL",
        "profile_key": "TEXT NOT NULL",
        "provider": "TEXT NOT NULL",
        "state": "TEXT NOT NULL",
        "anchor_lease_id": "TEXT",
        "owner_token": "TEXT",
        "checked_at": "TEXT",
        "expires_at": "TEXT NOT NULL",
        "last_used_at": "TEXT NOT NULL",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
    },
    unique=("resource_id",),
    indexes=(("profile_key", "state"), ("state", "expires_at"), ("anchor_lease_id",)),
)

BROWSER_TRAFFIC = TableSpec(
    name="browser_traffic_summaries",
    promoted={
        "summary_key": "TEXT NOT NULL",
        "source": "TEXT NOT NULL",
        "method": "TEXT NOT NULL",
        "availability": "TEXT NOT NULL DEFAULT 'available'",
        "unavailable_reason": "TEXT",
        "started_at": "TEXT",
        "ended_at": "TEXT",
        "upload_bytes": "BIGINT NOT NULL DEFAULT 0",
        "download_bytes": "BIGINT NOT NULL DEFAULT 0",
        "total_bytes": "BIGINT NOT NULL DEFAULT 0",
        "request_count": "BIGINT NOT NULL DEFAULT 0",
        "failed_count": "BIGINT NOT NULL DEFAULT 0",
        "unfinished_count": "BIGINT NOT NULL DEFAULT 0",
        "unknown_count": "BIGINT NOT NULL DEFAULT 0",
        "proxy_lease_id": "TEXT",
        "account_id": "BIGINT",
        "purpose": "TEXT",
        "operation_task_id": "BIGINT",
        "operation_run_id": "BIGINT",
        "registration_job_id": "BIGINT",
        "route_attempt_no": "INTEGER",
        "created_at": "TEXT NOT NULL",
        "updated_at": "TEXT NOT NULL",
    },
    unique=("summary_key",),
    indexes=(
        ("started_at",),
        ("proxy_lease_id",),
        ("account_id", "created_at"),
        ("operation_task_id", "operation_run_id"),
        ("registration_job_id", "route_attempt_no"),
        ("availability", "created_at"),
    ),
)

ALL_TABLES: tuple[TableSpec, ...] = (
    ACCOUNTS,
    JOBS,
    REGISTRATION_BATCH_EMAIL_CLAIMS,
    OUTLOOK_POOL,
    GENERIC_API_POOL,
    DOMAIN_POOL,
    ICLOUD_HIDE_POOL,
    EMAIL_BUTLER_POOL,
    LOCAL_EMAIL_CLAIMS,
    EMAIL_ADDRESS_ALLOCATIONS,
    EMAIL_ADDRESS_GENERATION_REQUESTS,
    EMAIL_BUTLER_CLAIM_INTENTS,
    EMAIL_BUTLER_IMPORT_PREVIEWS,
    EMAIL_BUTLER_IMPORT_BATCHES,
    EMAIL_BUTLER_IMPORT_ITEMS,
    EMAIL_INBOX_PROFILES,
    EMAIL_BUTLER_LEASE_BINDINGS,
    EMAIL_USAGE_REPORTS,
    EMAIL_SERVICE_SYNC,
    EMAIL_OTP_REQUESTS,
    CODEX_CREDENTIALS,
    CODEX_CALLBACK_RECEIPTS,
    PROXY_LEASES,
    PROXY_POOL_RESOURCES,
    BROWSER_TRAFFIC,
)
_BY_NAME = {spec.name: spec for spec in ALL_TABLES}


# ============================================================
# 连接与建表
# ============================================================

def _connect():
    from psycopg.rows import dict_row
    return postgres_store.connect(row_factory=dict_row)


def _qualified(spec: TableSpec) -> str:
    return postgres_store.qualified(spec.name)


def _backfill_account_promotion_columns(cur) -> int:
    """把历史套餐 JSONB 一次性归一化到可索引列；不会删除兼容字段。"""
    table = _qualified(ACCOUNTS)
    percentage = """COALESCE(
        a.data->>'plus_promo_discount_percentage',
        a.plus_promo_discount_percentage::TEXT,
        a.data->>'plus_trial_discount_percentage',
        ''
    )"""
    campaign_id = """COALESCE(
        a.data->>'plus_promo_campaign_id',
        a.plus_promo_campaign_id,
        a.data->>'plus_trial_campaign_id',
        ''
    )"""
    title = """COALESCE(
        a.data->>'plus_promo_title',
        a.plus_promo_title,
        a.data->>'plus_trial_title',
        ''
    )"""
    promotion_type = """COALESCE(
        a.data->>'plus_promo_promotion_type',
        a.plus_promo_promotion_type,
        ''
    )"""
    promotion_type_label = """COALESCE(
        a.data->>'plus_promo_promotion_type_label',
        a.plus_promo_promotion_type_label,
        a.data->>'plus_trial_promotion_type_label',
        ''
    )"""
    searchable = (
        "LOWER(CONCAT_WS(' ', "
        f"{campaign_id}, {title}, {promotion_type}, {promotion_type_label}))"
    )
    kind = f"""CASE
        WHEN LOWER(COALESCE(a.data->>'plus_promo_kind', '')) IN
             ('free_trial', 'discount', 'other_promo', 'none', 'unknown')
          THEN LOWER(a.data->>'plus_promo_kind')
        WHEN ({percentage}) ~ '^[0-9]+([.][0-9]+)?$'
             AND ({percentage})::NUMERIC = 100
          THEN 'free_trial'
        WHEN ({percentage}) ~ '^[0-9]+([.][0-9]+)?$'
             AND ({percentage})::NUMERIC > 0
             AND ({percentage})::NUMERIC < 100
          THEN 'discount'
        WHEN POSITION('pct-off' IN ({searchable})) > 0
             OR POSITION('discount' IN ({searchable})) > 0
             OR POSITION(' off' IN ({searchable})) > 0
          THEN 'discount'
        WHEN POSITION('free trial' IN ({searchable})) > 0
             OR POSITION('-free' IN LOWER({campaign_id})) > 0
             OR POSITION('plus-trial' IN LOWER({campaign_id})) > 0
          THEN 'free_trial'
        WHEN NULLIF(BTRIM({campaign_id}), '') IS NOT NULL
          THEN 'other_promo'
        WHEN a.plus_discount_eligible IS TRUE
             OR LOWER(COALESCE(a.data->>'plus_discount_eligible', 'false')) IN ('true', '1', 'yes')
          THEN 'discount'
        WHEN a.plus_promo_eligible IS TRUE
             OR LOWER(COALESCE(a.data->>'plus_promo_eligible', 'false')) IN ('true', '1', 'yes')
             OR a.plus_trial_eligible IS TRUE
          THEN 'unknown'
        ELSE 'none'
    END"""
    cur.execute(
        f"""
        WITH classified AS MATERIALIZED (
            SELECT
                a.id,
                ({kind}) AS promo_kind,
                CASE WHEN ({percentage}) ~ '^[0-9]+([.][0-9]+)?$'
                     THEN ({percentage})::DOUBLE PRECISION END AS discount_percentage,
                NULLIF(BTRIM({campaign_id}), '') AS campaign_id,
                NULLIF(BTRIM({title}), '') AS title,
                NULLIF(BTRIM(COALESCE(
                    a.data->>'plus_promo_summary',
                    a.plus_promo_summary,
                    a.data->>'plus_trial_summary',
                    ''
                )), '') AS summary,
                CASE WHEN COALESCE(
                    a.data->>'plus_promo_duration_num_periods',
                    a.plus_promo_duration_num_periods::TEXT,
                    a.data->>'plus_trial_duration_num_periods',
                    ''
                ) ~ '^[0-9]+$' THEN COALESCE(
                    a.data->>'plus_promo_duration_num_periods',
                    a.plus_promo_duration_num_periods::TEXT,
                    a.data->>'plus_trial_duration_num_periods'
                )::INTEGER END AS duration_num_periods,
                NULLIF(BTRIM(COALESCE(
                    a.data->>'plus_promo_duration_period',
                    a.plus_promo_duration_period,
                    a.data->>'plus_trial_duration_period',
                    ''
                )), '') AS duration_period,
                NULLIF(BTRIM({promotion_type}), '') AS promotion_type,
                NULLIF(BTRIM({promotion_type_label}), '') AS promotion_type_label,
                CASE
                    WHEN LOWER(COALESCE(a.data->>'plan_check_ok', '')) IN ('true', '1', 'yes') THEN TRUE
                    WHEN LOWER(COALESCE(a.data->>'plan_check_ok', '')) IN ('false', '0', 'no') THEN FALSE
                    ELSE NULL
                END AS plan_check_ok,
                NULLIF(BTRIM(COALESCE(a.data->>'plan_last_success_at', '')), '') AS plan_last_success_at
              FROM {table} a
             WHERE a.plus_promo_kind IS NULL
                OR a.data ?| ARRAY[
                    'plus_promo_eligible', 'plus_promo_kind', 'plus_discount_eligible',
                    'plus_promo_campaign_id', 'plus_promo_title', 'plus_promo_summary',
                    'plus_promo_discount_percentage', 'plus_promo_duration_num_periods',
                    'plus_promo_duration_period', 'plus_promo_promotion_type',
                    'plus_promo_promotion_type_label', 'plan_check_ok', 'plan_last_success_at'
                ]
        )
        UPDATE {table} a
           SET plus_promo_kind = c.promo_kind,
               plus_promo_eligible = c.promo_kind IN ('free_trial', 'discount', 'other_promo'),
               plus_discount_eligible = c.promo_kind = 'discount',
               plus_promo_campaign_id = c.campaign_id,
               plus_promo_title = c.title,
               plus_promo_summary = c.summary,
               plus_promo_discount_percentage = c.discount_percentage,
               plus_promo_duration_num_periods = c.duration_num_periods,
               plus_promo_duration_period = c.duration_period,
               plus_promo_promotion_type = c.promotion_type,
               plus_promo_promotion_type_label = c.promotion_type_label,
               plan_check_ok = CASE
                   WHEN a.data ? 'plan_check_ok' THEN c.plan_check_ok
                   ELSE COALESCE(a.plan_check_ok, c.plan_check_ok)
               END,
               plan_last_success_at = CASE
                   WHEN a.data ? 'plan_last_success_at' THEN c.plan_last_success_at
                   ELSE COALESCE(a.plan_last_success_at, c.plan_last_success_at)
               END,
               data = a.data - ARRAY[
                   'plus_promo_eligible', 'plus_promo_kind', 'plus_discount_eligible',
                   'plus_promo_campaign_id', 'plus_promo_title', 'plus_promo_summary',
                   'plus_promo_discount_percentage', 'plus_promo_duration_num_periods',
                   'plus_promo_duration_period', 'plus_promo_promotion_type',
                   'plus_promo_promotion_type_label', 'plan_check_ok', 'plan_last_success_at'
               ]::TEXT[]
          FROM classified c
         WHERE a.id = c.id
        """
    )
    return max(0, int(cur.rowcount or 0))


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
        (_qualified(ACCOUNTS), postgres_store.schema_name(), name),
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
        f"ON {_qualified(ACCOUNTS)} (LOWER(BTRIM(COALESCE(email, ''))))"
    )
    # 表达式统计属于索引，只有新建时收集一次；正常重启不重复全表 ANALYZE。
    cur.execute(f"ANALYZE {_qualified(ACCOUNTS)}")


def _migration_completed(conn, version: int | None = None) -> bool:
    table = postgres_store.qualified(_SCHEMA_MIGRATIONS)
    version = _SCHEMA_VERSION if version is None else int(version)
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) AS migration_table", (table,))
        if cur.fetchone()["migration_table"] is None:
            return False
        cur.execute(f"SELECT 1 FROM {table} WHERE version = %s", (version,))
        return cur.fetchone() is not None


def _render_generated_sql(column_sql: str) -> str:
    return column_sql.replace("{schema}", postgres_store.quote_identifier(postgres_store.schema_name()))


def _ensure_account_helper_functions(cur) -> None:
    """在当前 schema 创建只读生成列依赖的 IMMUTABLE 纯函数。"""
    from core.storage.account_filter_projections import ensure_functions
    ensure_functions(cur)
    parse_date_fn = postgres_store.qualified("parse_account_created_date")
    presence_fn = postgres_store.qualified("project_account_snapshot_presence")
    cur.execute(
        f"""
        CREATE OR REPLACE FUNCTION {parse_date_fn}(raw_value TEXT)
        RETURNS DATE LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $fn$
        DECLARE
            v TEXT := NULLIF(BTRIM(raw_value), '');
            m TEXT[];
            y INT; mo INT; d INT; hh INT; mi INT; ss INT;
            tz TEXT; tz_sign INT; tz_h INT; tz_m INT;
            ts TIMESTAMP;
        BEGIN
            IF v IS NULL THEN RETURN NULL; END IF;
            IF v ~ '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}$' THEN
                y := substring(v, 1, 4)::int;
                IF y < 1 THEN RETURN NULL; END IF;
                BEGIN
                    RETURN make_date(y, substring(v, 6, 2)::int, substring(v, 9, 2)::int);
                EXCEPTION WHEN datetime_field_overflow OR invalid_datetime_format THEN
                    RETURN NULL;
                END;
            END IF;
            m := regexp_match(
                v,
                '^([0-9]{{4}})-([0-9]{{2}})-([0-9]{{2}})[T ](0[0-9]|1[0-9]|2[0-3]):([0-5][0-9]):([0-5][0-9])(?:[.][0-9]+)?([zZ]|[+-][0-9]{{2}}(?::?[0-9]{{2}})?)?$'
            );
            IF m IS NULL THEN RETURN NULL; END IF;
            y := m[1]::int; mo := m[2]::int; d := m[3]::int;
            hh := m[4]::int; mi := m[5]::int; ss := m[6]::int;
            tz := m[7];
            IF y < 1 THEN RETURN NULL; END IF;
            BEGIN
                ts := make_timestamp(y, mo, d, hh, mi, ss);
            EXCEPTION WHEN datetime_field_overflow OR invalid_datetime_format THEN
                RETURN NULL;
            END;
            IF tz IS NULL THEN
                RETURN ts::date;
            END IF;
            IF tz IN ('z', 'Z') THEN
                RETURN (ts + INTERVAL '8 hours')::date;
            END IF;
            tz_sign := CASE WHEN left(tz, 1) = '-' THEN -1 ELSE 1 END;
            tz_h := substring(tz, 2, 2)::int;
            tz_m := CASE WHEN length(tz) = 3 THEN 0 ELSE right(tz, 2)::int END;
            IF tz_h > 15 OR tz_m > 59 THEN
                RETURN NULL;
            END IF;
            RETURN (ts - make_interval(mins => tz_sign * (tz_h * 60 + tz_m)) + INTERVAL '8 hours')::date;
        END;
        $fn$
        """
    )
    cur.execute(
        f"""
        CREATE OR REPLACE FUNCTION {presence_fn}(raw_value JSONB)
        RETURNS TEXT LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $fn$
        DECLARE
            snap JSONB;
            has_country BOOLEAN;
            requested_len INT;
            results_len INT;
            valid_requested INT;
            distinct_requested INT;
            valid_observed INT;
            distinct_observed INT;
        BEGIN
            IF raw_value IS NULL THEN RETURN 'unknown'; END IF;
            IF jsonb_typeof(raw_value) = 'string' THEN
                BEGIN
                    snap := (raw_value #>> '{{}}')::jsonb;
                EXCEPTION WHEN invalid_text_representation OR program_limit_exceeded THEN
                    RETURN 'unknown';
                END;
            ELSIF jsonb_typeof(raw_value) = 'object' THEN
                snap := raw_value;
            ELSE
                RETURN 'unknown';
            END IF;
            IF snap IS NULL OR jsonb_typeof(snap) <> 'object' OR snap->'ok' IS DISTINCT FROM 'true'::jsonb THEN
                RETURN 'unknown';
            END IF;

            -- 顶层或成功国家结果里任一有效优惠即判定 eligible
            IF jsonb_typeof(snap->'account_promotions') = 'array' AND EXISTS (
                SELECT 1 FROM jsonb_array_elements(snap->'account_promotions') e
                 WHERE jsonb_typeof(e) = 'object'
                   AND jsonb_typeof(e->'plan') = 'string'
                   AND e->>'plan' IN ('go', 'plus', 'team')
                   AND jsonb_typeof(e->'kind') = 'string'
                   AND e->>'kind' IN ('free_trial', 'discount', 'other_promo')
                   AND e->'eligible' = 'true'::jsonb
                   AND (e->'stale' IS NULL OR e->'stale' IN ('null'::jsonb, 'false'::jsonb))
                   AND (e->'expired' IS NULL OR e->'expired' IN ('null'::jsonb, 'false'::jsonb))
            ) THEN
                RETURN 'eligible';
            END IF;

            IF jsonb_typeof(snap->'plan_check_country_results') = 'array' AND EXISTS (
                SELECT 1
                  FROM jsonb_array_elements(snap->'plan_check_country_results') r
                 CROSS JOIN LATERAL jsonb_array_elements(
                     CASE WHEN jsonb_typeof(r) = 'object'
                           AND r->>'status' = 'success'
                           AND jsonb_typeof(r->'result') = 'object'
                           AND r->'result'->'ok' = 'true'::jsonb
                           AND jsonb_typeof(r->'result'->'account_promotions') = 'array'
                          THEN r->'result'->'account_promotions'
                          ELSE '[]'::jsonb END
                 ) e
                 WHERE jsonb_typeof(e) = 'object'
                   AND jsonb_typeof(e->'plan') = 'string'
                   AND e->>'plan' IN ('go', 'plus', 'team')
                   AND jsonb_typeof(e->'kind') = 'string'
                   AND e->>'kind' IN ('free_trial', 'discount', 'other_promo')
                   AND e->'eligible' = 'true'::jsonb
                   AND (e->'stale' IS NULL OR e->'stale' IN ('null'::jsonb, 'false'::jsonb))
                   AND (e->'expired' IS NULL OR e->'expired' IN ('null'::jsonb, 'false'::jsonb))
            ) THEN
                RETURN 'eligible';
            END IF;

            IF snap->'plan_check_partial' IS NOT NULL
               AND snap->'plan_check_partial' NOT IN ('null'::jsonb, 'false'::jsonb) THEN
                RETURN 'unknown';
            END IF;

            has_country :=
                (snap->'plan_check_countries' IS NOT NULL AND snap->'plan_check_countries' NOT IN ('null'::jsonb, '[]'::jsonb))
                OR (snap->'plan_check_country_results' IS NOT NULL AND snap->'plan_check_country_results' NOT IN ('null'::jsonb, '[]'::jsonb))
                OR (jsonb_typeof(snap->'account_promotions') = 'array' AND EXISTS (
                    SELECT 1 FROM jsonb_array_elements(snap->'account_promotions') e
                     WHERE jsonb_typeof(e) = 'object'
                       AND e->'country' IS NOT NULL
                       AND e->'country' NOT IN ('null'::jsonb, '""'::jsonb)
                ));

            IF NOT has_country THEN
                IF jsonb_typeof(snap->'promotion_query_snapshot') = 'object'
                   AND snap->'promotion_query_snapshot'->'truncated' = 'false'::jsonb
                   AND jsonb_typeof(snap->'account_promotions') = 'array'
                   AND jsonb_array_length(snap->'account_promotions') > 0
                   AND NOT EXISTS (
                       SELECT 1 FROM jsonb_array_elements(snap->'account_promotions') e
                        WHERE jsonb_typeof(e) <> 'object'
                           OR jsonb_typeof(e->'plan') IS DISTINCT FROM 'string'
                           OR e->>'plan' NOT IN ('go', 'plus', 'team')
                           OR jsonb_typeof(e->'kind') IS DISTINCT FROM 'string'
                           OR e->>'kind' IS DISTINCT FROM 'none'
                           OR e->'eligible' IS DISTINCT FROM 'false'::jsonb
                           OR (e->'stale' IS NOT NULL AND e->'stale' NOT IN ('null'::jsonb, 'false'::jsonb))
                           OR (e->'expired' IS NOT NULL AND e->'expired' NOT IN ('null'::jsonb, 'false'::jsonb))
                   )
                   AND (
                       SELECT COUNT(DISTINCT e->>'plan')
                         FROM jsonb_array_elements(snap->'account_promotions') e
                   ) = 3 THEN
                    RETURN 'none';
                END IF;
                RETURN 'unknown';
            END IF;

            IF jsonb_typeof(snap->'plan_check_countries') <> 'array'
               OR jsonb_typeof(snap->'plan_check_country_results') <> 'array' THEN
                RETURN 'unknown';
            END IF;
            requested_len := jsonb_array_length(snap->'plan_check_countries');
            results_len := jsonb_array_length(snap->'plan_check_country_results');
            IF requested_len <= 0 OR requested_len <> results_len THEN
                RETURN 'unknown';
            END IF;

            SELECT COUNT(*), COUNT(DISTINCT code)
              INTO valid_requested, distinct_requested
              FROM (
                  SELECT UPPER(BTRIM(elem #>> '{{}}')) AS code
                    FROM jsonb_array_elements(snap->'plan_check_countries') elem
                   WHERE jsonb_typeof(elem) = 'string'
                     AND UPPER(BTRIM(elem #>> '{{}}')) ~ '^[A-Z]{{2}}$'
              ) req;
            IF valid_requested <> requested_len OR distinct_requested <> requested_len THEN
                RETURN 'unknown';
            END IF;

            SELECT COUNT(*), COUNT(DISTINCT obs.code)
              INTO valid_observed, distinct_observed
              FROM (
                  SELECT UPPER(BTRIM(r->>'country')) AS code, r->'result' AS res
                    FROM jsonb_array_elements(snap->'plan_check_country_results') r
                   WHERE jsonb_typeof(r) = 'object'
                     AND jsonb_typeof(r->'country') = 'string'
                     AND UPPER(BTRIM(r->>'country')) ~ '^[A-Z]{{2}}$'
                     AND r->>'status' = 'success'
                     AND jsonb_typeof(r->'result') = 'object'
                     AND r->'result'->'ok' = 'true'::jsonb
                     AND jsonb_typeof(r->'result'->'promotion_query_snapshot') = 'object'
                     AND r->'result'->'promotion_query_snapshot'->'truncated' = 'false'::jsonb
                     AND jsonb_typeof(r->'result'->'account_promotions') = 'array'
                     AND jsonb_array_length(r->'result'->'account_promotions') > 0
                     AND NOT EXISTS (
                         SELECT 1 FROM jsonb_array_elements(r->'result'->'account_promotions') e
                          WHERE jsonb_typeof(e) <> 'object'
                             OR jsonb_typeof(e->'plan') IS DISTINCT FROM 'string'
                             OR e->>'plan' NOT IN ('go', 'plus', 'team')
                             OR jsonb_typeof(e->'kind') IS DISTINCT FROM 'string'
                             OR e->>'kind' IS DISTINCT FROM 'none'
                             OR e->'eligible' IS DISTINCT FROM 'false'::jsonb
                             OR (e->'stale' IS NOT NULL AND e->'stale' NOT IN ('null'::jsonb, 'false'::jsonb))
                             OR (e->'expired' IS NOT NULL AND e->'expired' NOT IN ('null'::jsonb, 'false'::jsonb))
                     )
                     AND (
                         SELECT COUNT(DISTINCT e->>'plan')
                           FROM jsonb_array_elements(r->'result'->'account_promotions') e
                     ) = 3
                     AND UPPER(BTRIM(r->>'country')) IN (
                         SELECT UPPER(BTRIM(elem #>> '{{}}'))
                           FROM jsonb_array_elements(snap->'plan_check_countries') elem
                          WHERE jsonb_typeof(elem) = 'string'
                     )
              ) obs;

            IF valid_observed = requested_len AND distinct_observed = requested_len THEN
                RETURN 'none';
            END IF;
            RETURN 'unknown';
        END;
        $fn$
        """
    )


def _apply_record_schema(cur) -> None:
    _ensure_account_helper_functions(cur)
    for spec in ALL_TABLES:
        columns = ["id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY"]
        columns += [f"{postgres_store.quote_identifier(col)} {sql}"
                    for col, sql in spec.promoted.items()]
        # generated 列会引用 data，所以建新表时先声明 data。
        columns.append("data JSONB NOT NULL DEFAULT '{}'::jsonb")
        columns += [f"{postgres_store.quote_identifier(col)} {_render_generated_sql(sql)}"
                    for col, sql in spec.generated.items()]
        cur.execute(f"CREATE TABLE IF NOT EXISTS {_qualified(spec)} ({', '.join(columns)})")
        # CREATE TABLE IF NOT EXISTS 不会给已存在的表补新提升列。存储层允许
        # 稀疏字段后续提升为可筛选列，因此这里必须把 schema 演进也做成幂等。
        for col, column_sql in spec.promoted.items():
            cur.execute(
                f"ALTER TABLE {_qualified(spec)} ADD COLUMN IF NOT EXISTS "
                f"{postgres_store.quote_identifier(col)} {column_sql}"
            )
        for col, column_sql in spec.generated.items():
            cur.execute(
                f"ALTER TABLE {_qualified(spec)} ADD COLUMN IF NOT EXISTS "
                f"{postgres_store.quote_identifier(col)} {_render_generated_sql(column_sql)}"
            )
        if spec is ACCOUNTS:
            _backfill_account_promotion_columns(cur)
            _ensure_account_normalized_email_index(cur)
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS "
                f"{postgres_store.quote_identifier('idx_registered_accounts_created_date_cover')} "
                f"ON {_qualified(ACCOUNTS)} (account_created_date, id) "
                "INCLUDE (archived, current_plan_type, plan_type, account_promotion_value, account_snapshot_presence)"
            )
            _ensure_account_original_email_index(cur)
        if spec is JOBS:
            cur.execute(
                "CREATE INDEX IF NOT EXISTS idx_registration_jobs_normalized_email_id "
                f"ON {_qualified(spec)} (LOWER(BTRIM(email)), id DESC)"
            )
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS "
                f"{postgres_store.quote_identifier('idx_registration_jobs_id_status_created')} "
                f"ON {_qualified(JOBS)} (id) INCLUDE (status, created_at)"
            )
        if spec is CODEX_CREDENTIALS:
            # 按规范邮箱定位沿用列表的BTRIM/大小写口径，避免每账号扫描全库凭证。
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS idx_codex_credentials_normalized_email "
                f"ON {_qualified(spec)} (LOWER(BTRIM(email)), id DESC)"
            )
        if spec is EMAIL_ADDRESS_ALLOCATIONS:
            # 已部署账本的归属列原为必填；人工库存尚无业务归属。
            for column in ("acquisition_id", "owner_kind", "owner_id"):
                cur.execute(f"ALTER TABLE {_qualified(spec)} ALTER COLUMN {postgres_store.quote_identifier(column)} DROP NOT NULL")
        for col in spec.unique:
            idx = postgres_store.quote_identifier(f"uq_{spec.name}_{col}")
            cur.execute(
                f"CREATE UNIQUE INDEX IF NOT EXISTS {idx} ON {_qualified(spec)} "
                f"({postgres_store.quote_identifier(col)}) "
                f"WHERE {postgres_store.quote_identifier(col)} IS NOT NULL"
            )
        for cols in spec.indexes:
            idx = postgres_store.quote_identifier(f"idx_{spec.name}_{'_'.join(cols)}")
            rendered = ", ".join(postgres_store.quote_identifier(c) for c in cols)
            cur.execute(f"CREATE INDEX IF NOT EXISTS {idx} ON {_qualified(spec)} ({rendered})")
        if spec is PROXY_LEASES:
            # 已部署索引不会被 IF NOT EXISTS 更新；只替换旧 endpoint 谓词。
            cur.execute("SELECT indexdef FROM pg_indexes WHERE schemaname = %s AND indexname = %s",
                        (postgres_store.schema_name(), "uq_proxy_leases_endpoint_partial"))
            endpoint_index = cur.fetchone()
            if endpoint_index and "endpoint_owner" not in endpoint_index["indexdef"]:
                cur.execute(f"DROP INDEX {postgres_store.qualified('uq_proxy_leases_endpoint_partial')}")
        for cols, predicate in spec.partial_unique:
            idx = postgres_store.quote_identifier(
                f"uq_{spec.name}_{'_'.join(cols)}_partial"
            )
            rendered = ", ".join(postgres_store.quote_identifier(c) for c in cols)
            cur.execute(
                f"CREATE UNIQUE INDEX IF NOT EXISTS {idx} ON {_qualified(spec)} ({rendered}) "
                f"WHERE {predicate}"
            )
        if spec is PROXY_POOL_RESOURCES:
            # 代理池维护/领取只关心活跃状态；历史 failed/retired
            # 已有十几万行，全表索引会把这些冷行也带进每个热点扫描。
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS "
                f"{postgres_store.quote_identifier('idx_proxy_pool_resources_live_profile')} "
                f"ON {_qualified(spec)} (profile_key, state) "
                "WHERE state IN ('fetching','checking','ready','leased','shared','rotation_wait')"
            )
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS "
                f"{postgres_store.quote_identifier('idx_proxy_pool_resources_live_state')} "
                f"ON {_qualified(spec)} (state) "
                "WHERE state IN ('fetching','checking','ready','leased','shared','rotation_wait')"
            )
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS "
                f"{postgres_store.quote_identifier('idx_proxy_pool_resources_maintenance_state')} "
                f"ON {_qualified(spec)} (state, id) "
                "WHERE state IN ('fetching','checking','ready','leased','shared','rotation_wait','cooldown','quarantine')"
            )
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS "
                f"{postgres_store.quote_identifier('idx_proxy_pool_resources_terminal_cleanup')} "
                f"ON {_qualified(spec)} (updated_at, id) "
                "WHERE state IN ('failed','retired','expired')"
            )
        if spec is PROXY_LEASES:
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS "
                f"{postgres_store.quote_identifier('idx_proxy_leases_active_children')} "
                f"ON {_qualified(spec)} ((data->>'pool_anchor_id'), expires_at) "
                "WHERE state IN ('shared_leased','pool_leased')"
            )

    # 业务查询不使用这些历史 GIN 索引。移除后可减少写放大和无效 WAL。
    cur.execute(
        "SELECT indexname FROM pg_indexes "
        "WHERE schemaname = %s AND indexname ~ '^idx_.*_data_gin$'",
        (postgres_store.schema_name(),),
    )
    for row in cur.fetchall():
        cur.execute(f"DROP INDEX IF EXISTS {postgres_store.qualified(row['indexname'])}")
    # 兼容旧库显式导入的 ID。后续导入仍由导入器调用 sync_identity()。
    for spec in ALL_TABLES:
        _sync_identity_cursor(cur, spec)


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
        table = _qualified(spec)
        additions = ", ".join(
            f"ADD COLUMN IF NOT EXISTS {postgres_store.quote_identifier(col)} {spec.generated[col]}"
            for col in columns
        )
        cur.execute(f"ALTER TABLE {table} {additions}")
    idx_cols = ("archived", "account_registration_region", "id")
    idx = postgres_store.quote_identifier(f"idx_{ACCOUNTS.name}_{'_'.join(idx_cols)}")
    rendered = ", ".join(postgres_store.quote_identifier(c) for c in idx_cols)
    cur.execute(f"CREATE INDEX IF NOT EXISTS {idx} ON {_qualified(ACCOUNTS)} ({rendered})")


_UI_QUERY_R3_ACCOUNT_COLUMNS = (
    "account_created_date",
    "account_snapshot_presence",
)


def _ensure_ui_query_indexes_r2(cur) -> None:
    """为老库幂等补齐账号重跑投影所需的轻量索引，不触发整表重写。"""
    idx = postgres_store.quote_identifier(f"idx_{JOBS.name}_attempt_id")
    cur.execute(f"CREATE INDEX IF NOT EXISTS {idx} ON {_qualified(JOBS)} (attempt_id)")


def _ensure_ui_query_r3(cur) -> None:
    """为老库幂等补齐账号入库日、快照优惠存在性生成列及覆盖索引。"""
    _ensure_account_helper_functions(cur)
    additions = ", ".join(
        f"ADD COLUMN IF NOT EXISTS {postgres_store.quote_identifier(col)} {_render_generated_sql(ACCOUNTS.generated[col])}"
        for col in _UI_QUERY_R3_ACCOUNT_COLUMNS
    )
    cur.execute(f"ALTER TABLE {_qualified(ACCOUNTS)} {additions}")
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS "
        f"{postgres_store.quote_identifier('idx_registered_accounts_created_date_cover')} "
        f"ON {_qualified(ACCOUNTS)} (account_created_date, id) "
        "INCLUDE (archived, current_plan_type, plan_type, account_promotion_value, account_snapshot_presence)"
    )
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS "
        f"{postgres_store.quote_identifier('idx_registration_jobs_id_status_created')} "
        f"ON {_qualified(JOBS)} (id) INCLUDE (status, created_at)"
    )
    cur.execute(f"ANALYZE {_qualified(ACCOUNTS)}")
    cur.execute(f"ANALYZE {_qualified(JOBS)}")


def _ensure_account_original_email_index(cur) -> None:
    """为换绑前的原邮箱表达式补齐部分索引，避免全表扫描解压 TOAST data。"""
    cur.execute(
        f"CREATE INDEX IF NOT EXISTS "
        f"{postgres_store.quote_identifier('idx_registered_accounts_original_email')} "
        f"ON {_qualified(ACCOUNTS)} "
        "(LOWER(BTRIM(SPLIT_PART(SPLIT_PART(COALESCE(data->>'original_email_line',''),'----',1),'====',1)))) "
        "WHERE COALESCE(data->>'original_email_line', '') <> ''"
    )


def _ensure_perf_indexes(cur) -> None:
    """补齐邮箱归属与列表查询的轻量部分索引。"""
    _ensure_account_original_email_index(cur)


def _ensure_snapshot_presence_null_safety(cur) -> None:
    """更新快照分类函数，只重算旧版误判为无优惠的生成列，保留业务字段。"""
    _ensure_account_helper_functions(cur)
    presence_fn = postgres_store.qualified("project_account_snapshot_presence")
    # 只更新生成列，避免 UPDATE OF data 触发器改写兼容优惠字段。
    cur.execute(
        f"UPDATE {_qualified(ACCOUNTS)} SET account_snapshot_presence = DEFAULT "
        "WHERE account_snapshot_presence = 'none' "
        f"AND {presence_fn}(data->'plan_last_success_result_json') "
        "IS DISTINCT FROM account_snapshot_presence"
    )


def ensure_record_schema(conn) -> None:
    """Prepare record tables in the caller's transaction; its commit owns the version."""
    postgres_store._guard_production_schema()
    if not _FORCE_SCHEMA_CHECK and _migration_completed(conn):
        return
    # 在线 CONCURRENTLY 构建持有会话级排他 gate；启动迁移在进入可阻塞
    # schema 锁前只尝试共享 gate，避免等待者保留快照并与第二次扫描形成死锁。
    if not try_advisory_xact_lock_shared(conn, _record_schema_online_gate_key()):
        raise RuntimeError("邮箱库存索引在线迁移进行中，请稍后重试")
    advisory_xact_lock(conn, _record_schema_lock_key())
    # 等锁期间可能已有其他进程完成迁移，取锁后再次读取已提交的版本。
    if not _FORCE_SCHEMA_CHECK and _migration_completed(conn):
        return
    postgres_store.ensure_collection_schema(conn)
    table = postgres_store.qualified(_SCHEMA_MIGRATIONS)
    with conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {table} (version INTEGER PRIMARY KEY)")
        cur.execute(f"SELECT version FROM {table}")
        applied = {row["version"] for row in cur.fetchall()}

    base_applied_now = _BASE_SCHEMA_VERSION not in applied or (_FORCE_SCHEMA_CHECK and _SCHEMA_VERSION in applied)
    if base_applied_now:
        # 保留 reset_ready() 在版本已齐备时对旧表和序列的检查。
        with conn.cursor() as cur:
            _apply_record_schema(cur)
    if _EMAIL_INVENTORY_SCHEMA_VERSION not in applied:
        from core.storage.email.inventory_indexes import ensure_indexes
        ensure_indexes(conn, concurrent=False)
    if _PROMOTION_OFFERS_SCHEMA_VERSION not in applied:
        from core.storage.accounts.promotion_offers import ensure_schema
        ensure_schema(conn)
    if _UI_QUERY_COLUMNS_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_ui_query_columns(cur)
    if _UI_QUERY_INDEXES_R2_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_ui_query_indexes_r2(cur)
    if _UI_QUERY_R3_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_ui_query_r3(cur)
    if _SNAPSHOT_PRESENCE_NULL_SAFETY_SCHEMA_VERSION not in applied:
        with conn.cursor() as cur:
            _ensure_snapshot_presence_null_safety(cur)
    if _PERF_INDEXES_SCHEMA_VERSION not in applied and not base_applied_now:
        with conn.cursor() as cur:
            _ensure_perf_indexes(cur)
    if _ACCOUNT_FILTER_PROJECTIONS_SCHEMA_VERSION not in applied and not base_applied_now:
        from core.storage.account_filter_projections import ensure_columns
        with conn.cursor() as cur:
            ensure_columns(cur, ACCOUNTS)

    if _RETIRED_FEATURES_SCHEMA_VERSION not in applied:
        from core.storage.retired_features import apply_retirement
        apply_retirement(conn)

    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {table} (version) VALUES (%s), (%s), (%s), (%s), (%s), (%s), (%s), (%s), (%s), (%s) ON CONFLICT DO NOTHING",
            (
                _BASE_SCHEMA_VERSION,
                _EMAIL_INVENTORY_SCHEMA_VERSION,
                _PROMOTION_OFFERS_SCHEMA_VERSION,
                _UI_QUERY_COLUMNS_SCHEMA_VERSION,
                _UI_QUERY_INDEXES_R2_SCHEMA_VERSION,
                _UI_QUERY_R3_SCHEMA_VERSION,
                _SNAPSHOT_PRESENCE_NULL_SAFETY_SCHEMA_VERSION,
                _PERF_INDEXES_SCHEMA_VERSION,
                _ACCOUNT_FILTER_PROJECTIONS_SCHEMA_VERSION,
                _RETIRED_FEATURES_SCHEMA_VERSION,
            ),
        )


def init() -> None:
    """初始化记录表，按数据库 schema 持久记录已完成的版本。"""
    global _READY_KEY, _FORCE_SCHEMA_CHECK
    url = postgres_store.database_url()
    if not url:
        raise RuntimeError("record_store 需要配置可用的 DATABASE_URL")
    ready_key = f"{url}::{postgres_store.schema_name()}"
    with _LOCK:
        if _READY_KEY == ready_key:
            return
        with _connect() as conn:
            ensure_record_schema(conn)
        # 文件删除只消费上一笔已提交事务的精确清单；失败保留进度，下次启动重试。
        from core.storage.retired_features import drain_pending_files
        drain_pending_files()
        _READY_KEY = ready_key
        _FORCE_SCHEMA_CHECK = False


def reset_ready() -> None:
    """强制下次 init() 重新建表检查。切 schema 后（测试）调用。"""
    global _READY_KEY, _FORCE_SCHEMA_CHECK
    with _LOCK:
        _READY_KEY = ""
        _FORCE_SCHEMA_CHECK = True


# ============================================================
# 行 <-> 扁平 dict
# ============================================================

# 读时现算的派生字段，永不入库。在这里统一拦掉，好过指望十几个调用点都记得
# 不要把它塞进来；它们仍会把值放在返回给接口的 dict 上，那是对的。
_NEVER_PERSIST = {"copy_line", "account_copy_line", "__record_version"}


def _jsonb_fragment(value: Any, spec: TableSpec) -> dict[str, Any]:
    """规范化显式 ``data`` 片段，避免把系统/提升字段塞回 JSONB。

    ``data`` 是兼容扁平 payload 的 JSONB 扩展入口，而不是另一份完整记录。
    因此其中的提升列、派生列、行 ID 和内部快照版本都必须丢弃；否则一次
    ``data`` 合并可能绕过 ``_NEVER_PERSIST``，或者让同一个字段同时存在于列和
    JSONB 两处，读回时产生语义漂移。
    """
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            value = {}
    if not isinstance(value, dict):
        return {}
    blocked = set(spec.promoted) | set(spec.generated) | {"id", "data"} | _NEVER_PERSIST
    return {key: item for key, item in value.items() if key not in blocked}


def _split(spec: TableSpec, payload: dict, *, partial: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """把扁平 payload 拆成 (提升列, data)。

    partial=True 表示这是一次部分更新：payload 里没出现的字段一律不碰。
    """
    promoted: dict[str, Any] = {}
    for col in spec.promoted:
        if col in spec.derived:
            sources, fn = spec.derived[col]
            if partial and not any(s in payload for s in sources):
                continue
            promoted[col] = fn(payload)
        elif col in payload:
            promoted[col] = payload[col]
    # 只有调用方明确传入的 data 才会作为 JSONB 片段合并；它仍需走同一套
    # 保留字段过滤，不能借 nested data 绕过派生/展示字段的持久化约束。
    rest = _jsonb_fragment(payload.get("data"), spec)
    rest.update({
        k: v for k, v in payload.items()
        if k not in spec.promoted and k not in spec.generated
        and k not in ("id", "data") and k not in _NEVER_PERSIST
    })
    return promoted, rest


def _build_set_clause(
    spec: TableSpec,
    changes: dict,
    *,
    partial: bool,
    remove_data_keys: Iterable[str] = (),
) -> tuple[list[str], list[Any]]:
    """把一次改动翻译成 SET 片段。JSONB `||` 走服务端合并，不需要先读全量。"""
    promoted, rest = _split(spec, dict(changes or {}), partial=partial)
    sets: list[str] = []
    args: list[Any] = []
    for col, value in promoted.items():
        sets.append(f"{postgres_store.quote_identifier(col)} = %s")
        args.append(value)
    data_keys_to_remove = tuple(dict.fromkeys(str(key) for key in remove_data_keys if str(key)))
    if rest or data_keys_to_remove:
        data_expression = "data"
        if rest:
            data_expression += " || %s::jsonb"
            args.append(json.dumps(rest, ensure_ascii=False))
        if data_keys_to_remove:
            data_expression = f"({data_expression}) - %s::text[]"
            args.append(list(data_keys_to_remove))
        sets.append(f"data = {data_expression}")
    if "updated_at" not in promoted:
        sets.append(f"{postgres_store.quote_identifier('updated_at')} = %s")
        args.append(_now())
    return sets, args


def _merge(spec: TableSpec, row: dict | None) -> dict | None:
    """把一行还原成调用方看到的扁平 dict。"""
    if row is None:
        return None
    data = row.get("data")
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except (TypeError, ValueError):
            data = {}
    out: dict[str, Any] = dict(data or {})
    out["id"] = row.get("id")
    if "__record_version" in row:
        # 仅供迁移/兼容快照写入做乐观并发保护；普通查询不选择该系统列。
        out["__record_version"] = row.get("__record_version")
    for col in spec.promoted:
        # 派生列只服务查询，不回灌到 payload，避免制造 payload 里本不存在的字段
        if col in spec.derived:
            continue
        out[col] = row.get(col)
    return out


def merge_row(table: str | TableSpec, row: dict | None) -> dict | None:
    """把 SQL 返回行恢复成业务扁平字典，供只读仓储复用。"""
    return _merge(_resolve(table), row)


def _resolve(table: str | TableSpec) -> TableSpec:
    if isinstance(table, TableSpec):
        return table
    spec = _BY_NAME.get(str(table))
    if spec is None:
        raise ValueError(f"未知表: {table!r}")
    return spec


# ============================================================
# 读
# ============================================================

def list_rows(
    table: str | TableSpec,
    *,
    where: str = "",
    params: Iterable[Any] = (),
    order_by: str = "id DESC",
    limit: int | None = None,
    offset: int = 0,
    conn=None,
    include_version: bool = False,
    data_exclude: Iterable[str] = (),
    exclude_columns: Iterable[str] = (),
) -> list[dict]:
    spec = _resolve(table)
    if not readonly_task_query():
        init()
    excluded_data = tuple(dict.fromkeys(str(key) for key in data_exclude if str(key)))
    excluded_columns = {str(key) for key in exclude_columns if str(key)}
    if excluded_data or excluded_columns:
        columns = ["id", *(col for col in spec.promoted if col not in excluded_columns)]
        selected = ", ".join(postgres_store.quote_identifier(col) for col in columns)
        selected += ", (data - %s::text[]) AS data"
        if include_version:
            selected += ", xmin::text AS __record_version"
        select_args: list[Any] = [list(excluded_data)]
    else:
        selected = "*, xmin::text AS __record_version" if include_version else "*"
        select_args = []
    sql = f"SELECT {selected} FROM {_qualified(spec)}"
    if where:
        sql += f" WHERE {where}"
    sql += f" ORDER BY {order_by}"
    args = [*select_args, *params]
    if limit is not None:
        sql += " LIMIT %s"
        args.append(int(limit))
    if offset:
        sql += " OFFSET %s"
        args.append(int(offset))
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return [_merge(spec, row) for row in cur.fetchall()]
    with _connect() as own, own.cursor() as cur:
        cur.execute(sql, args)
        return [_merge(spec, row) for row in cur.fetchall()]


def get_row(
    table: str | TableSpec,
    row_id: int,
    *,
    conn=None,
    include_version: bool = False,
    for_update: bool = False,
) -> dict | None:
    spec = _resolve(table)
    if for_update and conn is None:
        raise ValueError("for_update 需要调用者提供事务连接")
    init()
    selected = "*, xmin::text AS __record_version" if include_version else "*"
    sql = f"SELECT {selected} FROM {_qualified(spec)} WHERE id = %s"
    if for_update:
        sql += " FOR UPDATE"
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, (int(row_id),))
            return _merge(spec, cur.fetchone())
    with _connect() as own, own.cursor() as cur:
        cur.execute(sql, (int(row_id),))
        return _merge(spec, cur.fetchone())


def get_row_by(
    table: str | TableSpec,
    column: str,
    value: Any,
    *,
    lower: bool = False,
    conn=None,
    include_version: bool = False,
    for_update: bool = False,
) -> dict | None:
    spec = _resolve(table)
    if column not in spec.promoted:
        raise ValueError(f"{spec.name} 没有提升列 {column!r}，无法按它查询")
    if for_update and conn is None:
        raise ValueError("for_update 需要调用者提供事务连接")
    init()
    col = postgres_store.quote_identifier(column)
    clause = f"lower({col}) = lower(%s)" if lower else f"{col} = %s"
    selected = "*, xmin::text AS __record_version" if include_version else "*"
    sql = f"SELECT {selected} FROM {_qualified(spec)} WHERE {clause} LIMIT 1"
    if for_update:
        sql += " FOR UPDATE"
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, (value,))
            return _merge(spec, cur.fetchone())
    with _connect() as own, own.cursor() as cur:
        cur.execute(sql, (value,))
        return _merge(spec, cur.fetchone())


def count_rows(table: str | TableSpec, *, where: str = "", params: Iterable[Any] = (), conn=None) -> int:
    spec = _resolve(table)
    init()
    sql = f"SELECT count(*) AS n FROM {_qualified(spec)}"
    if where:
        sql += f" WHERE {where}"
    if conn is not None:
        with conn.cursor() as cur:
            cur.execute(sql, list(params))
            return int(cur.fetchone()["n"])
    with _connect() as own, own.cursor() as cur:
        cur.execute(sql, list(params))
        return int(cur.fetchone()["n"])


# ============================================================
# 写
# ============================================================

def insert_row(table: str | TableSpec, payload: dict, *, conn=None) -> int:
    spec = _resolve(table)
    init()
    body = dict(payload or {})
    now = _now()
    # 两个都用 setdefault：调用方给了就尊重它。迁移要保留历史时间戳，
    # 无条件盖成 now() 会把"这条记录上次何时变动"这个信息抹掉。
    body.setdefault("created_at", now)
    body.setdefault("updated_at", body["created_at"])
    promoted, rest = _split(spec, body, partial=False)
    explicit_id = body.get("id")
    cols, vals = [], []
    if explicit_id is not None:
        cols.append("id")
        vals.append(int(explicit_id))
    for col, value in promoted.items():
        cols.append(col)
        vals.append(value)
    cols.append("data")
    vals.append(json.dumps(rest, ensure_ascii=False))
    rendered = ", ".join(postgres_store.quote_identifier(c) for c in cols)
    placeholders = ", ".join("%s::jsonb" if c == "data" else "%s" for c in cols)
    sql = f"INSERT INTO {_qualified(spec)} ({rendered}) VALUES ({placeholders}) RETURNING id"

    def _run(cur):
        cur.execute(sql, vals)
        return int(cur.fetchone()["id"])

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def upsert_row_by(
    table: str | TableSpec,
    key: str,
    payload: dict,
    *,
    conn=None,
) -> int:
    """按唯一提升列原子新增或合并一行，返回行 ID。

    更新分支只覆盖本次 payload 明确给出的提升列，JSONB 则在数据库端合并；
    ``created_at`` 保留原值。它用于凭证、邮箱导入等天然幂等的写路径，避免
    ``SELECT`` 后 ``INSERT`` 的竞态窗口。
    """
    spec = _resolve(table)
    if key not in spec.unique:
        raise ValueError(f"{spec.name} 的 {key!r} 不是唯一提升列")
    init()
    body = dict(payload or {})
    if body.get(key) is None:
        raise ValueError(f"{key} 不能为空")
    now = _now()
    body.setdefault("created_at", now)
    body.setdefault("updated_at", now)
    promoted, rest = _split(spec, body, partial=False)

    cols = list(promoted) + ["data"]
    vals = [promoted[col] for col in promoted] + [json.dumps(rest, ensure_ascii=False)]
    rendered = ", ".join(postgres_store.quote_identifier(col) for col in cols)
    placeholders = ", ".join("%s::jsonb" if col == "data" else "%s" for col in cols)
    target = postgres_store.quote_identifier("target")
    updates = []
    for col in promoted:
        if col in {key, "created_at"}:
            continue
        # Insert defaults are not update intent. In particular, an upsert of
        # an unrelated field must not clear an existing deactivated account.
        if col in spec.derived:
            sources, _ = spec.derived[col]
            if not any(source in body for source in sources):
                continue
        quoted = postgres_store.quote_identifier(col)
        updates.append(f"{quoted} = EXCLUDED.{quoted}")
    updates.append(f"data = {target}.data || EXCLUDED.data")
    quoted_key = postgres_store.quote_identifier(key)
    sql = (
        f"INSERT INTO {_qualified(spec)} AS {target} ({rendered}) VALUES ({placeholders}) "
        f"ON CONFLICT ({quoted_key}) WHERE {quoted_key} IS NOT NULL DO UPDATE SET "
        f"{', '.join(updates)} RETURNING id"
    )

    def _run(cur):
        cur.execute(sql, vals)
        return int(cur.fetchone()["id"])

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def insert_row_if_absent(
    table: str | TableSpec,
    key: str,
    payload: dict,
    *,
    conn=None,
) -> int | None:
    """按唯一提升列新增；已存在时返回 ``None``，不会覆盖原记录。"""
    spec = _resolve(table)
    if key not in spec.unique:
        raise ValueError(f"{spec.name} 的 {key!r} 不是唯一提升列")
    init()
    body = dict(payload or {})
    if body.get(key) is None:
        raise ValueError(f"{key} 不能为空")
    now = _now()
    body.setdefault("created_at", now)
    body.setdefault("updated_at", body["created_at"])
    promoted, rest = _split(spec, body, partial=False)
    cols = list(promoted) + ["data"]
    vals = [promoted[col] for col in promoted] + [json.dumps(rest, ensure_ascii=False)]
    rendered = ", ".join(postgres_store.quote_identifier(col) for col in cols)
    placeholders = ", ".join("%s::jsonb" if col == "data" else "%s" for col in cols)
    quoted_key = postgres_store.quote_identifier(key)
    sql = (
        f"INSERT INTO {_qualified(spec)} ({rendered}) VALUES ({placeholders}) "
        f"ON CONFLICT ({quoted_key}) WHERE {quoted_key} IS NOT NULL DO NOTHING RETURNING id"
    )

    def _run(cur):
        cur.execute(sql, vals)
        row = cur.fetchone()
        return int(row["id"]) if row else None

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def patch_row(
    table: str | TableSpec,
    row_id: int,
    changes: dict,
    *,
    conn=None,
    remove_data_keys: Iterable[str] = (),
) -> bool:
    """只更新 changes 里出现的字段。

    JSONB `||` 是服务端合并：两个线程改不同字段不会互相覆盖，也不需要先读全量。
    """
    spec = _resolve(table)
    init()
    sets, args = _build_set_clause(
        spec, changes, partial=True, remove_data_keys=remove_data_keys,
    )
    args.append(int(row_id))
    sql = f"UPDATE {_qualified(spec)} SET {', '.join(sets)} WHERE id = %s"

    def _run(cur):
        cur.execute(sql, args)
        return cur.rowcount > 0

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def patch_row_if_version(
    table: str | TableSpec,
    row_id: int,
    changes: dict,
    expected_version: str,
    *,
    conn=None,
) -> bool:
    """仅在行版本仍等于快照版本时更新一行。

    这是兼容迁移/旧 façade 的乐观保护，不是业务写入的同步机制。业务代码应当
    直接提交明确字段的 ``patch_row``，避免先读后写；这里则让仍需接收旧快照的
    一次性入口在并发变化后安全放弃过期写入。
    """
    spec = _resolve(table)
    init()
    sets, args = _build_set_clause(spec, changes, partial=True)
    args.extend((int(row_id), str(expected_version)))
    sql = (
        f"UPDATE {_qualified(spec)} SET {', '.join(sets)} "
        "WHERE id = %s AND xmin::text = %s"
    )

    def _run(cur):
        cur.execute(sql, args)
        return cur.rowcount > 0

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def patch_rows_where(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
) -> int:
    """Update rows matching a trusted SQL predicate and return affected count."""
    spec = _resolve(table)
    init()
    sets, args = _build_set_clause(spec, changes, partial=True)
    args.extend(params)
    sql = f"UPDATE {_qualified(spec)} SET {', '.join(sets)} WHERE {where}"

    def _run(cur):
        cur.execute(sql, args)
        return int(cur.rowcount)

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def patch_rows_where_returning(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
    id_only: bool = False,
) -> list[dict]:
    """批量部分更新并返回真正命中的业务行；id_only 仅返回 ID 字典。"""
    spec = _resolve(table)
    init()
    sets, args = _build_set_clause(spec, changes, partial=True)
    args.extend(params)
    projection = "id" if id_only else "*"
    sql = f"UPDATE {_qualified(spec)} SET {', '.join(sets)} WHERE {where} RETURNING {projection}"

    def _run(cur):
        cur.execute(sql, args)
        return [dict(row) if id_only else _merge(spec, row) for row in cur.fetchall()]

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def claim_row(
    table: str | TableSpec,
    row_id: int,
    *,
    changes: dict,
    guard: str,
    guard_params: Iterable[Any] = (),
    conn=None,
) -> bool:
    """条件更新实现原子抢占：guard 不成立就不改，返回 False。

    取代"读出来判断状态再写回"的两步写法——那种写法在两个进程之间没有互斥，
    两边都会读到 idle 然后都以为抢到了。
    """
    spec = _resolve(table)
    init()
    sets, args = _build_set_clause(spec, changes, partial=True)
    args.append(int(row_id))
    args.extend(guard_params)
    sql = (f"UPDATE {_qualified(spec)} SET {', '.join(sets)} "
           f"WHERE id = %s AND ({guard}) RETURNING id")

    def _run(cur):
        cur.execute(sql, args)
        return cur.fetchone() is not None

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def claim_next_row(
    table: str | TableSpec,
    *,
    changes: dict,
    where: str,
    params: Iterable[Any] = (),
    order_by: str = "id",
    conn=None,
) -> dict | None:
    """用 ``FOR UPDATE SKIP LOCKED`` 原子领取一个符合条件的最早记录。"""
    spec = _resolve(table)
    init()
    sets, set_args = _build_set_clause(spec, changes, partial=True)
    args = [*params, *set_args]
    sql = (
        f"WITH candidate AS (SELECT id FROM {_qualified(spec)} WHERE {where} "
        f"ORDER BY {order_by} FOR UPDATE SKIP LOCKED LIMIT 1) "
        f"UPDATE {_qualified(spec)} AS target SET {', '.join(sets)} "
        "FROM candidate WHERE target.id = candidate.id RETURNING target.*"
    )
    def _run(cur):
        cur.execute(sql, args)
        return _merge(spec, cur.fetchone())

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def delete_rows(table: str | TableSpec, ids: Iterable[int], *, conn=None) -> int:
    spec = _resolve(table)
    init()
    wanted = [int(i) for i in ids]
    if not wanted:
        return 0
    sql = f"DELETE FROM {_qualified(spec)} WHERE id = ANY(%s)"

    def _run(cur):
        cur.execute(sql, (wanted,))
        return cur.rowcount

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def delete_rows_where_returning(
    table: str | TableSpec,
    *,
    where: str,
    params: Iterable[Any] = (),
    conn=None,
) -> list[dict]:
    """删除命中行并返回删除前内容，便于 API 准确报告和清理单个附属文件。"""
    spec = _resolve(table)
    init()
    sql = f"DELETE FROM {_qualified(spec)} WHERE {where} RETURNING *"

    def _run(cur):
        cur.execute(sql, list(params))
        return [_merge(spec, row) for row in cur.fetchall()]

    if conn is not None:
        with conn.cursor() as cur:
            return _run(cur)
    with _connect() as own, own.cursor() as cur:
        return _run(cur)


def transaction():
    """跨表事务。

    insert_account 之类的操作要同时改账号和邮箱池，必须在一个事务里提交，
    否则会出现"账号建好了但邮箱没标记 used"。用法：

        with record_store.transaction() as conn:
            record_store.patch_row(ACCOUNTS, acc_id, {...}, conn=conn)
            record_store.patch_row(OUTLOOK_POOL, pool_id, {...}, conn=conn)
    """
    init()
    return _connect()


def advisory_xact_lock(conn, key: str) -> None:
    """在当前数据库事务内锁定一个稳定业务键。

    PostgreSQL 的事务级 advisory lock 会在提交/回滚时自动释放，跨进程有效，适合
    没有自然唯一约束但必须串行判定与创建的业务（例如同一注册任务链的 retry）。
    """
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (str(key),))


def lock_task_schema(conn, schema: str) -> None:
    """注册事实和统一任务迁移都创建 registration_attempts，沿用已部署的锁名。"""
    advisory_xact_lock(conn, f"operation-schema:{schema}")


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
    cur.execute(f"LOCK TABLE {_qualified(spec)} IN SHARE ROW EXCLUSIVE MODE")
    cur.execute(f"SELECT COALESCE(max(id), 0) AS m FROM {_qualified(spec)}")
    current = int(cur.fetchone()["m"])
    if current == 0:
        return current

    # A few historical tables may have an id primary key without an owned
    # identity/serial sequence. They remain usable for explicit-id imports;
    # startup must not fail merely because there is no sequence to repair.
    cur.execute(
        "SELECT pg_get_serial_sequence(%s, 'id') AS sequence_name",
        (_qualified(spec),),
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
    spec = _resolve(table)
    init()
    with _connect() as conn, conn.cursor() as cur:
        # Serialize with writers so an INSERT cannot allocate a new id between
        # max() and setval(), and never move the sequence behind used values.
        return _sync_identity_cursor(cur, spec)
