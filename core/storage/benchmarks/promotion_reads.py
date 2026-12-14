"""优惠基准的独立集合和投影读取。"""
from __future__ import annotations

from typing import Any, Sequence


def _old_ids(values: Sequence[str]) -> list[int]:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres, records
    from core.storage.benchmarks.promotion_predicates import _promotion_filter_sql, _qualified

    table = _qualified(postgres, records.ACCOUNTS.name)
    predicate, params = _promotion_filter_sql(values)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT a.id FROM {table} a WHERE a.archived IS FALSE AND {predicate} ORDER BY a.id", params)
        return [int(row[0]) for row in cur.fetchall()]


def _new_ids(values: Sequence[str]) -> list[int]:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres, records
    from core.storage.benchmarks.promotion_predicates import _new_query_sql, _qualified

    table = _qualified(postgres, records.ACCOUNTS.name)
    where, params = _new_query_sql(values)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT a.id FROM {table} a WHERE {where} ORDER BY a.id", params)
        return [int(row[0]) for row in cur.fetchall()]


def _old_count(values: Sequence[str]) -> int:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres, records
    from core.storage.benchmarks.promotion_predicates import _promotion_filter_sql, _qualified

    table = _qualified(postgres, records.ACCOUNTS.name)
    predicate, params = _promotion_filter_sql(values)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {table} a WHERE a.archived IS FALSE AND {predicate}", params)
        return int(cur.fetchone()[0])


def _new_count(values: Sequence[str]) -> int:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import admin_repository
    from core.storage.benchmarks.promotion_predicates import _spec

    return int(admin_repository.account_query_count(_spec(values)))


def _old_facets(values: Sequence[str] = ()) -> dict[str, dict[str, int]]:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres
    from core.storage.benchmarks.promotion_predicates import _old_facets_query

    sql, params = _old_facets_query(values)
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    result: dict[str, dict[str, int]] = {}
    for facet, value, count in rows:
        normalized = str(value or "").strip().lower()
        if normalized:
            result.setdefault(str(facet), {})[normalized] = int(count)
    return result


def _new_facets(values: Sequence[str]) -> dict[str, dict[str, int]]:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import admin_repository
    from core.storage.benchmarks.promotion_predicates import _spec

    from .promotion_values import _normalize_all_facets
    return _normalize_all_facets(admin_repository.account_query_facets(_spec(values)))


def _actual_offer_truth() -> dict[str, set[int]]:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres

    accounts = postgres.qualified("registered_accounts")
    offers = postgres.qualified("account_promotion_offers")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""SELECT p.offer_key, (a.data->>'account_ordinal')::integer
                  FROM {offers} p
                  JOIN {accounts} a ON a.id = p.account_id
                 GROUP BY p.offer_key, a.data->>'account_ordinal'
                 ORDER BY p.offer_key, 2"""
        )
        truth: dict[str, set[int]] = {}
        for key, ordinal in cur.fetchall():
            truth.setdefault(str(key), set()).add(int(ordinal))
        return truth


def _account_ordinal_ids() -> dict[int, int]:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres

    accounts = postgres.qualified("registered_accounts")
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""SELECT id, (data->>'account_ordinal')::integer
                  FROM {accounts}
                 WHERE data ? 'account_ordinal'"""
        )
        return {int(ordinal): int(account_id) for account_id, ordinal in cur.fetchall()}


def _explain(sql: str, params: Sequence[Any]) -> Any:
    from .isolation import require_isolated
    require_isolated()
    from core.storage import postgres

    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"EXPLAIN (FORMAT JSON, COSTS TRUE, BUFFERS TRUE) {sql}", params)
        row = cur.fetchone()
    return row[0] if row else None


def relation_targets(schema):
    from core.storage import postgres

    from .isolation import require_isolated
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s), to_regclass(%s)",
                    (f"{schema}.registered_accounts", f"{schema}.account_promotion_offers"))
        return cur.fetchone()


def projection_summary():
    from core.storage import postgres

    from .isolation import require_isolated
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT offer_key, COUNT(DISTINCT account_id), COUNT(*) "
                    f"FROM {postgres.qualified('account_promotion_offers')} GROUP BY offer_key ORDER BY offer_key")
        return [{"offer_key": str(row[0]), "accounts": int(row[1]), "rows": int(row[2])}
                for row in cur.fetchall()]


def old_ids(values: Sequence[str]):
    return _old_ids(values)


def new_ids(values: Sequence[str]):
    return _new_ids(values)


def old_count(values: Sequence[str]):
    return _old_count(values)


def new_count(values: Sequence[str]):
    return _new_count(values)


def old_facets(values: Sequence[str]=()):
    return _old_facets(values)


def new_facets(values: Sequence[str]):
    return _new_facets(values)


def actual_offer_truth():
    return _actual_offer_truth()


def account_ordinal_ids():
    return _account_ordinal_ids()
