"""Codex 凭证、代理租约与浏览器流量记录的表定义。"""

from __future__ import annotations

from core.storage.record_tables.spec import TableSpec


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
