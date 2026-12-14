"""优惠基准的隔离建数与存储统计。"""
from __future__ import annotations

import json
from typing import Any, Sequence

from .promotion_payload import OfferDefinition
from sqlalchemy import func, insert, select
from core.storage.orm.record_entities import AccountIdentity
from core.storage.orm.session import orm_session

_BENCHMARK_SCHEMA_PREFIX = "test_promotion_bench_"


def _assert_fresh_schema(schema: str) -> None:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres

    if not schema.startswith(_BENCHMARK_SCHEMA_PREFIX):
        raise RuntimeError("拒绝使用非本基准生成的 schema")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = %s)",
            (schema,),
        )
        if cur.fetchone()[0]:
            raise RuntimeError("基准 schema 已存在，拒绝复用或覆盖")


def _seed_accounts(accounts: int, json_bytes: int, definitions: Sequence[OfferDefinition]) -> dict[str, Any]:
    from core.storage import postgres, records
    from core.storage.benchmarks.promotion_payload import _legacy_columns, _offer_records, _random_payload
    from core.storage.benchmarks.promotion_predicates import _qualified

    from .isolation import require_isolated
    require_isolated()
    records.init()
    from core.storage.accounts import promotion_offers

    with postgres.connect() as conn:
        promotion_offers.ensure_schema(conn)
    table = _qualified(postgres, records.ACCOUNTS.name)
    rows_written = 0
    logical_total = 0
    logical_min: int | None = None
    logical_max = 0
    batch_size = 500
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT pg_get_serial_sequence(%s, 'id')",
            (f"{postgres.schema_name()}.{records.ACCOUNTS.name}",),
        )
        sequence = cur.fetchone()[0]
        if not sequence:
            raise RuntimeError("找不到 registered_accounts.id 序列")
        # 让 smoke 明确覆盖数据库 ID 不从 1 开始时的 ordinal 映射。
        cur.execute("SELECT setval(%s::regclass, %s, TRUE)", (sequence, 1000))
        for start in range(1, accounts + 1, batch_size):
            batch: list[tuple[Any, ...]] = []
            for index in range(start, min(accounts + 1, start + batch_size)):
                records_for_account = _offer_records(index, definitions)
                legacy = _legacy_columns(index, records_for_account)
                data: dict[str, Any] = {
                    "synthetic": True,
                    "account_ordinal": index,
                    "account_promotions": records_for_account,
                    "extra_json": _random_payload(index, max(256, json_bytes - 256)),
                }
                if records_for_account is None:
                    data.pop("account_promotions")
                data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
                logical_length = len(data_json.encode("utf-8"))
                logical_total += logical_length
                logical_min = logical_length if logical_min is None else min(logical_min, logical_length)
                logical_max = max(logical_max, logical_length)
                batch.append(
                    (
                        f"promotion-benchmark-{index}@example.test",
                        "2026-11-26T00:00:00",
                        "2026-11-26T00:00:00",
                        False,
                        "synthetic",
                        "free",
                        "success",
                        True,
                        legacy.get("plus_promo_kind"),
                        legacy.get("plus_promo_eligible"),
                        legacy.get("plus_discount_eligible"),
                        legacy.get("plus_promo_discount_percentage"),
                        legacy.get("plus_promo_duration_num_periods"),
                        legacy.get("plus_promo_duration_period"),
                        data_json,
                    )
                )
            fields = ("email", "created_at", "updated_at", "archived", "email_source", "current_plan_type",
                      "plan_check_status", "plan_check_ok", "plus_promo_kind", "plus_promo_eligible",
                      "plus_discount_eligible", "plus_promo_discount_percentage",
                      "plus_promo_duration_num_periods", "plus_promo_duration_period", "data")
            values = [dict(zip(fields, (*row[:-1], json.loads(row[-1])))) for row in batch]
            with orm_session(conn) as session:
                session.execute(insert(AccountIdentity), values,
                                execution_options={"render_nulls": True, "use_insertmanyvalues": False})
            rows_written += len(batch)
            if rows_written == accounts or rows_written % 10000 == 0:
                print(json.dumps({"合成账号": rows_written}, ensure_ascii=False), flush=True)
        cur.execute(f"ANALYZE {table}")
        cur.execute(
            f"ANALYZE {postgres.qualified('account_promotion_offers')}"
        )
        with orm_session(conn) as session:
            counts = session.execute(select(func.count(), func.count().filter(
                AccountIdentity.data.has_key("account_promotions"))).select_from(AccountIdentity)).one()
            id_min, id_max = session.execute(select(func.min(AccountIdentity.id), func.max(AccountIdentity.id))).one()
        if id_min != 1001 or id_max != 1000 + rows_written:
            raise RuntimeError(
                f"合成账号 ID 未按 smoke 起点生成: min={id_min}, max={id_max}"
            )
    return {
        "rows_written": rows_written,
        "id_range": {"min": int(id_min), "max": int(id_max)},
        "table_counts": {"accounts": int(counts[0]), "with_json": int(counts[1])},
        "json_logical_bytes": {
            "min": logical_min or 0,
            "max": logical_max,
            "average": round(logical_total / rows_written, 2) if rows_written else 0,
            "total": logical_total,
        },
    }


def _relation_sizes(postgres: Any, relation: str) -> dict[str, Any]:
    from .isolation import require_isolated
    require_isolated()
    from core.storage.benchmarks.promotion_predicates import _qualified
    qualified = _qualified(postgres, relation)
    schema = postgres.schema_name()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT c.reltoastrelid::regclass::text, pg_relation_size(c.oid),
                      pg_total_relation_size(c.oid), pg_indexes_size(c.oid)
               FROM pg_class c
               JOIN pg_namespace n ON n.oid = c.relnamespace
               WHERE n.nspname=%s AND c.relname=%s""",
            (schema, relation),
        )
        row = cur.fetchone()
        if not row:
            raise RuntimeError(f"找不到基准表 {qualified}")
        toast_name, relation_bytes, total_bytes, index_bytes = row
        toast_bytes = 0
        if toast_name:
            cur.execute("SELECT pg_total_relation_size(%s::regclass)", (toast_name,))
            toast_bytes = int(cur.fetchone()[0] or 0)
    return {
        "relation": qualified,
        "relation_bytes": int(relation_bytes),
        "total_bytes": int(total_bytes),
        "index_bytes": int(index_bytes),
        "toast_relation": toast_name,
        "toast_total_bytes": toast_bytes,
    }


def assert_fresh_schema(schema: str):
    return _assert_fresh_schema(schema)


def seed_accounts(accounts: int, json_bytes: int, definitions: Sequence[OfferDefinition]):
    return _seed_accounts(accounts, json_bytes, definitions)


def projection_sizes():
    """只统计本基准的两张既定关系，不接受任意表名或存储模块。"""
    from core.storage import postgres
    from .isolation import require_isolated
    require_isolated()
    return {name: _relation_sizes(postgres, name) for name in (
        "registered_accounts", "account_promotion_offers",
    )}
