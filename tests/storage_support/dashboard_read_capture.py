"""总览 JSONB 读取量的真实数据库观测器。"""

from contextlib import contextmanager
import re
from unittest.mock import patch

import psycopg

from core.storage import postgres
from tests.storage_support import dashboard_aggregation_reads_database_facts1
from tests.storage_support import dashboard_aggregation_reads_transaction_facts1
from tests.storage_support.isolation import require_isolated


@contextmanager
def account_json_reads():
    require_isolated()
    function = postgres.qualified("observe_dashboard_json")
    dashboard_aggregation_reads_transaction_facts1._account_json_reads_facts_1()
    original = psycopg.Cursor.execute
    original_server = psycopg.ServerCursor.execute
    counts = {}

    def observed_query(query):
        if isinstance(query, str):
            query = re.sub(
                r"\b(?:a|account)\.data\b",
                lambda match: f"{function}({match.group(0)})",
                query,
            )
        return query

    def execute(cursor, query, params=None, **kwargs):
        return original(cursor, observed_query(query), params, **kwargs)

    def server_execute(cursor, query, params=None, **kwargs):
        return original_server(cursor, observed_query(query), params, **kwargs)

    with (
        patch.object(psycopg.Cursor, "execute", execute),
        patch.object(psycopg.ServerCursor, "execute", server_execute),
    ):
        yield counts
    dashboard_aggregation_reads_database_facts1._account_json_reads_facts_1(counts)
