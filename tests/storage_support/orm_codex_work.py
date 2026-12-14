"""Codex ORM 用例的固定事务能力，连接不离开支持层。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.codex import bulk_submission, refresh_markers, workspace_metadata
from tests.storage_support.isolation import require_isolated


class _CredentialWork:
    def __init__(self, connection):
        self._connection = connection

    def credentials(self, *, filenames):
        return bulk_submission.credentials(self._connection, filenames=filenames)

    def accounts(self, *, account_ids, for_update=False):
        return bulk_submission.accounts(self._connection, account_ids=account_ids, for_update=for_update)

    def read_marker(self, filename, *, for_update):
        return refresh_markers.read_settlement_marker(self._connection, filename, for_update=for_update)

    def patch_marker(self, original, changes):
        return refresh_markers.patch_settlement_marker(self._connection, original, changes)

    def update_credential(self, identity, changes):
        return records.patch_row(records.CODEX_CREDENTIALS, identity, changes, conn=self._connection)

    def account_session(self, email):
        return workspace_metadata._account_session(self._connection, email)


@contextmanager
def credential_transaction():
    require_isolated()
    with records.transaction() as connection:
        yield _CredentialWork(connection)
