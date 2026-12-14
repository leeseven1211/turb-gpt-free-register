"""本地邮箱领取与使用证据的受限事务能力。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.email import local_email_claims as claims
from core.storage.email.usage_work import UsageWork


class InventoryWork:
    def __init__(self, connection):
        self.__current = connection
        self.__children = []

    @property
    def __connection(self):
        if self.__current is None:
            raise RuntimeError('email_work_scope_closed')
        return self.__current

    def close(self):
        for child in self.__children:
            child.close()
        self.__children.clear()
        self.__current = None

    def lock_outcome_target(self, address, source):
        return claims.lock_outcome_target(address, source, conn=self.__connection)

    def lock_registered_address(self, address):
        records.advisory_xact_lock(self.__connection, 'registered-account:' + address)

    def usage(self):
        work = UsageWork(self.__connection)
        self.__children.append(work)
        return work

    def save_outcome(self, source, row, previous, status, note):
        return claims.save_outcome(source, row, previous, status, note, conn=self.__connection)

    def lock_claim_intent(self, stable_id):
        return claims.lock_claim_intent(stable_id, conn=self.__connection)

    def lock_claimed_pool_row(self, source, pool_id):
        return claims.lock_claimed_pool_row(source, pool_id, conn=self.__connection)

    def bind_job(self, row, source, claim_id, batch, job_id):
        return claims.bind_job(self.__connection, row, source, claim_id, batch, job_id)

    def lock_available_pool_row(self, source, *, batch):
        return claims.lock_available_pool_row(source, batch=batch, conn=self.__connection)

    def save_claim(self, source, pool_id, original, address, *, stable_id, owner_kind, owner_id):
        return claims.save_claim(source, pool_id, original, address, stable_id=stable_id,
            owner_kind=owner_kind, owner_id=owner_id, conn=self.__connection)


@contextmanager
def inventory_scope():
    with records.transaction() as connection:
        work = InventoryWork(connection)
        try:
            yield work
        finally:
            work.close()
