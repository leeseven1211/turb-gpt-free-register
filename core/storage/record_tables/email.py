"""邮箱资产、领取归属和同步记录的表定义。"""

from __future__ import annotations

from core.storage.record_tables.spec import TableSpec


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
