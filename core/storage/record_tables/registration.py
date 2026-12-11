"""注册作业与批次内邮箱领取记录的表定义。"""

from __future__ import annotations

from core.storage.record_tables.spec import TableSpec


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
