"""账号回归用例的固定存储动态替换接口，故障和线程逻辑由测试提供。"""
from core.storage import records


class _WriteInterception:
    def __init__(self, before_write):
        self._original = records.patch_row
        self._before_write = before_write

    def __call__(self, spec, row_id, changes, **kwargs):
        identities = (
            (records.ACCOUNTS, "account"), (records.OUTLOOK_POOL, "outlook"),
            (records.ICLOUD_HIDE_POOL, "icloud"), (records.CODEX_CREDENTIALS, "codex"),
        )
        entity = next((name for table, name in identities if table is spec), "other")
        self._before_write(entity, changes)
        return self._original(spec, row_id, changes, **kwargs)


def intercept_writes(before_write):
    return _WriteInterception(before_write)


class _ReadInterception:
    def __init__(self, after_read):
        self._original = records.get_row
        self._after_read = after_read

    def __call__(self, *args, **kwargs):
        snapshot = self._original(*args, **kwargs)
        self._after_read(snapshot)
        return snapshot


def intercept_reads(after_read):
    return _ReadInterception(after_read)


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


def account_snapshot_from_runtime_cursor(cursor, account_id):
    from tests.storage_support.isolation import require_isolated

    require_isolated()
    return records.get_row(records.ACCOUNTS, account_id, conn=cursor.connection)


class RegistrationRowsObserver:
    def __init__(self):
        self._original = records.list_rows

    def __call__(self, spec, *args, **kwargs):
        from tests.storage_support.isolation import require_isolated

        require_isolated()
        if spec is not records.JOBS:
            raise ValueError("注册历史观测仅允许固定作业实体")
        return self._original(spec, *args, **kwargs)
