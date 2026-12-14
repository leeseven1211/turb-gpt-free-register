"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage import records
from core.storage import sub2api_monitor as monitor_store
from tests.storage_support.isolation import require_isolated


def cancelled_target_migrates_without_enabling_automatic_dispatch_database_21(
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
                    "remote_account_ids": [320],
                }
            ],
        )
