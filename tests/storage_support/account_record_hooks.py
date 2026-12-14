"""账号回归用例的固定存储动态替换接口，故障和线程逻辑由测试提供。"""
from core.storage import records


def patch_target():
    return records


def original_patch():
    return records.patch_row


def original_read():
    return records.get_row


def is_outlook_table(spec):
    return spec is records.OUTLOOK_POOL


def is_icloud_table(spec):
    return spec is records.ICLOUD_HIDE_POOL


def is_codex_table(spec):
    return spec is records.CODEX_CREDENTIALS


def icloud_parent_kind():
    return records.ICLOUD_HIDE_POOL.name


def non_icloud_mailbox_cases():
    return (
        ("outlook", {"password": "synthetic-password", "client_id": "synthetic-client", "refresh_token": "synthetic-refresh"}),
        ("generic_api", {"code_url": "https://example.test/inbox"}),
    )


def seed_invalid_parent(source, payloads):
    from tests.storage_support.isolation import require_isolated

    require_isolated()
    spec = {"outlook": records.OUTLOOK_POOL, "generic_api": records.GENERIC_API_POOL}[source]
    records.reset_ready()
    records.init()
    return [records.insert_row(spec, dict(row)) for row in payloads]


def linked_invalid_snapshots(account_id, pool_id, allocation_id):
    from tests.storage_support.isolation import require_isolated

    require_isolated()
    return [records.get_row(spec, row_id) for spec, row_id in (
        (records.ACCOUNTS, account_id), (records.GENERIC_API_POOL, pool_id),
        (records.EMAIL_ADDRESS_ALLOCATIONS, allocation_id),
    )]


def row_writer_target():
    return records


def account_snapshot_from_runtime_cursor(cursor, account_id):
    from tests.storage_support.isolation import require_isolated

    require_isolated()
    return records.get_row(records.ACCOUNTS, account_id, conn=cursor.connection)
