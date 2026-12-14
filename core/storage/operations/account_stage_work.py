"""账号请求在原受理事务内只获得阶段领取能力。"""
from contextlib import contextmanager

from core.storage.accounts import stage_claims


class AccountStageWork:
    def __init__(self, connection):
        self.__connection = connection

    def close(self):
        self.__connection = None

    def __active_connection(self):
        if self.__connection is None:
            raise RuntimeError('账号阶段领取工作单元已退出')
        return self.__connection

    def claim_live_check(self, *, acc_id, trigger='manual', repository=stage_claims):
        return repository.claim_account_live_check(acc_id=acc_id, trigger=trigger,
                                                   conn=self.__active_connection())

    def claim_plan_check(self, *, acc_id, trigger='manual', repository=stage_claims):
        return repository.claim_account_plan_check(acc_id=acc_id, trigger=trigger,
                                                   conn=self.__active_connection())


@contextmanager
def account_stage_scope(connection):
    work = AccountStageWork(connection)
    try:
        yield work
    finally:
        work.close()


def account_stage_work(value):
    return value if isinstance(value, AccountStageWork) else AccountStageWork(value)
