"""邮箱有效期资格 SQL，使用数据库时钟并拒绝无效元数据。"""
from __future__ import annotations


def eligibility_sql(alias: str) -> str:
    """Use DB time and fail closed for noncanonical imported expiry metadata."""
    epoch = f"{alias}.data->>'expires_at_epoch'"
    expiry = f"{alias}.data->>'expires_at'"
    instant = f"to_timestamp(({epoch})::double precision) AT TIME ZONE 'UTC'"
    canonical = (f"(NULLIF(BTRIM({expiry}), '') IS NULL OR "
                 f"{expiry} = to_char({instant}, 'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"') OR "
                 f"{expiry} = to_char({instant}, 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"Z\"'))")
    return (f"((NULLIF(BTRIM({expiry}), '') IS NULL AND NULLIF(BTRIM({epoch}), '') IS NULL) OR "
            f"CASE WHEN {epoch} ~ '^[0-9]+([.][0-9]+)?$' THEN "
            f"CASE WHEN ({epoch})::numeric BETWEEN 0 AND 253402300799.999999 THEN "
            f"({epoch})::numeric > EXTRACT(EPOCH FROM clock_timestamp()) AND {canonical} "
            f"ELSE FALSE END ELSE FALSE END)")
