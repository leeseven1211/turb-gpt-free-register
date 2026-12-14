"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage import records, sub2api as store
from tests.storage_support.isolation import require_isolated


def manual_upload_can_record_link_for_archived_credential_database_2(
    fixturebackend, fixturecredential_id, fixturegeneration
):
    require_isolated()
    with records.transaction() as conn:
        result = store.restore_manual_association(conn, credential_id=fixturecredential_id, backend=fixturebackend, generation=fixturegeneration, remote_account_id=320)
    return result
