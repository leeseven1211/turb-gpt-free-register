"""固定 SQL 场景，只回传已加载的观测值。"""

import time
from sqlalchemy import select
from core.storage import postgres as pg
from core.storage.orm.device_snapshots import DeviceSnapshot
from core.storage.orm.session import orm_session
from tests.storage.test_query_efficiency import _QueryCounter
from tests.storage_support.isolation import require_isolated


def read_and_write_query_counts_stay_constant_facts_1(case_account_id, case_email, case_snapshot):
    from core.storage.accounts import device_snapshots as case_store

    require_isolated()
    with pg.connect() as conn:
        with _QueryCounter() as count:
            case_store.save_snapshot(case_account_id, case_email, case_snapshot, conn=conn)
        observed_1 = count.count
        with _QueryCounter() as count:
            loaded = case_store.load_registration_snapshot(case_account_id, case_email, conn=conn)
        observed_2 = count.count
        observed_3 = loaded["device_id"]
        with _QueryCounter() as count:
            repeated = case_store.save_snapshot(case_account_id, case_email, case_snapshot, conn=conn)
        observed_4 = count.count
        observed_5 = repeated["created"]
    return observed_1, observed_2, observed_3, observed_4, observed_5


def schema_translation_does_not_reuse_another_tenants_rows_facts_2():
    require_isolated()
    with pg.connect() as conn, orm_session(conn) as session:
        entities = list(session.scalars(select(DeviceSnapshot)))
        observed_1 = len(entities)
        observed_2 = entities[0].account_id
    return observed_1, observed_2


def account_lock_wait_uses_the_shared_deadline_and_rolls_back_facts_3(case_account_id, case_email, case_snapshot):
    from core.storage.accounts import device_snapshots as case_store

    require_isolated()
    with pg.connect(deadline=time.monotonic() + 0.2) as contender:
        case_store.save_snapshot(case_account_id, case_email, case_snapshot, conn=contender)
