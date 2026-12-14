"""在隔离库中独立执行结果字段筛选表达式，调用方仅传业务结果。"""
from unittest.mock import patch
from psycopg.types.json import Jsonb
from core.storage.operations import bulk_common, bulk_selections, store
from tests.storage_support.isolation import require_isolated


def result_filter_matches(state, fields, key, wanted, summary=None, schema=None):
    require_isolated()
    with patch.object(bulk_common, "source_summary_sql", side_effect=lambda alias="tr": f"{alias}.source_summary"), \
            patch.object(bulk_selections, "source_summary_sql", side_effect=lambda alias="tr": f"{alias}.source_summary"):
        predicate, args = bulk_selections.result_predicate({"result_filters": {key: wanted}})
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""WITH tr AS (SELECT 1::bigint AS id,%s::text AS outcome,
            %s::jsonb AS result,%s::jsonb AS source_summary)
            SELECT ({predicate}) AS matches FROM tr""",
            (state, Jsonb({"result": fields, "schema": schema}), Jsonb(summary or {}), *args))
        return cur.fetchone()["matches"]
