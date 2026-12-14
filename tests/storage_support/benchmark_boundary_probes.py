"""基准隔离校验的固定离线探针，不改变被测目标的拒绝逻辑。"""
from contextlib import contextmanager
from unittest.mock import patch

import psycopg
from core.storage.benchmarks import performance_seed, promotion_reads


def seed_target():
    return performance_seed._seed_accounts(rows=1, record_store=None, postgres_store=None)


def read_probes():
    return (
        lambda: promotion_reads._old_ids(()), lambda: promotion_reads._new_ids(()),
        lambda: promotion_reads._old_count(()), lambda: promotion_reads._new_count(()),
        lambda: promotion_reads._old_facets(()), lambda: promotion_reads._new_facets(()),
        promotion_reads._actual_offer_truth, promotion_reads._account_ordinal_ids,
        lambda: promotion_reads._explain('synthetic', ()),
    )


def initialize_team_schema():
    from core.storage.teams import schema
    return schema.init()


@contextmanager
def mock_cursor_execute():
    with patch.object(psycopg.Cursor, 'execute') as original:
        yield original


def cursor_hook():
    return psycopg.Cursor.execute
