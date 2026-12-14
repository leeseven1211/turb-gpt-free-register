"""Team ORM 外层回滚用例的有限事务命令。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.teams import repository as teams
from tests.storage_support.isolation import require_isolated


class _TeamWork:
    def __init__(self, connection):
        self._connection = connection

    def update_probe(self, identity, *, status):
        return teams.update_probe(identity, status=status, conn=self._connection)

    def put_auth_context(self, team_id, account_id, *, workspace_id, identity_ref, encrypted_context):
        return teams.put_auth_context(team_id, account_id, workspace_id=workspace_id, identity_ref=identity_ref,
                                      encrypted_context=encrypted_context, conn=self._connection)

    def save_request_receipt(self, request_key, *, path, fingerprint, response, status_code):
        return teams.save_request_receipt(request_key, path=path, fingerprint=fingerprint, response=response,
                                          status_code=status_code, conn=self._connection)


@contextmanager
def team_transaction():
    require_isolated()
    with records.transaction() as connection:
        yield _TeamWork(connection)
