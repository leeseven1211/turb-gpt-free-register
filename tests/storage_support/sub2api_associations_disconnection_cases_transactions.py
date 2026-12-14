"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage import records, sub2api as store, sub2api_monitor as monitor_store
from tests.storage_support.isolation import require_isolated


def disconnection_fences_late_completion_and_new_generation_database_9(
    fixtureaccount_id,
    fixturebackend,
    fixturecredential_id,
    fixtureemail,
    fixturefilename,
    updated_generation,
):
    require_isolated()
    with records.transaction() as conn:
        monitor_store.queue_sync_many(
            conn,
            fixturebackend,
            [
                {
                    "filename": fixturefilename,
                    "account_id": fixtureaccount_id,
                    "credential_id": fixturecredential_id,
                    "email": fixtureemail,
                    "generation": updated_generation,
                    "remote_account_ids": [318],
                }
            ],
        )


def only_new_manual_target_restores_guard_without_double_counting_database_5(
    fixturebackend, fixturecredential_id, fixturegeneration
):
    require_isolated()
    with records.transaction() as conn:
        result = store.restore_manual_association(conn, credential_id=fixturecredential_id, backend=fixturebackend, generation=fixturegeneration, remote_account_id=320)
    return result


def manual_association_does_not_complete_existing_queued_sync_database_5(
    fixturebackend, fixturecredential_id, fixturegeneration
):
    require_isolated()
    with records.transaction() as conn:
        result = store.restore_manual_association(conn, credential_id=fixturecredential_id, backend=fixturebackend, generation=fixturegeneration, remote_account_id=320)
    return result
