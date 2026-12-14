"""Sub2API 导入账号的锁序、邮箱事实和持久写入。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.email.validity import facts_for_address, lock_email_validity


def prepare_identity(*, include_codex):
    records.sync_identity(records.ACCOUNTS)
    if include_codex:
        records.sync_identity(records.CODEX_CREDENTIALS)


def patch_codex_status(filename, changes):
    reference = records.get_row_by(records.CODEX_CREDENTIALS, "filename", filename)
    return records.patch_row(records.CODEX_CREDENTIALS, int(reference["id"]), changes)


class AccountImportWork:
    def __init__(self, connection, email):
        self.__connection = connection
        self.__email = email

    def _close(self):
        self.__connection = None

    def _connection(self):
        if self.__connection is None:
            raise RuntimeError("账号导入工作单元已离开事务范围")
        return self.__connection

    def current_account(self):
        return records.get_row_by(records.ACCOUNTS, "email", self.__email,
                                  lower=True, conn=self._connection(), for_update=True)

    def save_account(self, existing, payload):
        if existing is None:
            payload.update(facts_for_address(self.__email, source=payload["email_source"], conn=self._connection()))
            account_id = records.insert_row(records.ACCOUNTS, payload, conn=self._connection())
        else:
            account_id = int(existing["id"])
            records.patch_row(records.ACCOUNTS, account_id, payload, conn=self._connection())
        return {**(existing or {}), **payload, "id": account_id}


@contextmanager
def account_import_scope(email):
    with records.transaction() as connection:
        lock_email_validity(connection, shared=True)
        records.advisory_xact_lock(connection, f"registered-account:{email.lower()}")
        work = AccountImportWork(connection, email)
        try:
            yield work
        finally:
            work._close()
