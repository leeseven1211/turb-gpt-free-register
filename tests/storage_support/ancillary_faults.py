"""固定故障注入保留原动态替换位置，连接仅在隔离辅助层传递。"""
from contextlib import contextmanager
from unittest.mock import patch


@contextmanager
def stale_otp_heartbeat():
    from core.storage.email import address_allocations
    with patch.object(address_allocations, "renew_otp_lease",
                      side_effect=address_allocations.StaleOtpFence("资格失效")):
        yield


@contextmanager
def fail_second_device_migration():
    from core.storage.migrations import session_device_profiles
    apply_one = session_device_profiles._apply_one

    def fail_second(conn, config, candidate, cipher):
        if candidate['account_id'] == 2:
            raise RuntimeError('synthetic failure')
        return apply_one(conn, config, candidate, cipher)

    with patch.object(session_device_profiles, '_apply_one', side_effect=fail_second):
        yield


@contextmanager
def offline_import_admission(records):
    from core.storage.email.butler_import_work import EmailImportWork
    with records.transaction() as connection:
        class Admission:
            def email_import_scope(self, batch_id):
                work = EmailImportWork(connection, batch_id)
                works.append(work)
                return work

            def active_execution_keys(self, *, prefix):
                return ()
        works = []
        try:
            yield Admission()
        finally:
            for work in works:
                work.close()
