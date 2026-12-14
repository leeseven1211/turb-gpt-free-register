"""邮箱并发用例固定锁协调与数据库故障注入，保留原等待和异常。"""
from contextlib import contextmanager
from threading import Event, current_thread
from unittest.mock import patch
from core.storage import records as record_store
from tests.storage_support.isolation import require_isolated


@contextmanager
def parallel_import_address_locks():
    require_isolated()
    first_locked, second_attempted, second_locked = Event(), Event(), Event()
    first_keys, seen_threads = {}, set()
    original_lock = record_store.advisory_xact_lock

    def coordinated_lock(conn, key):
        thread = current_thread().name
        if not key.startswith('registered-account:') or thread in seen_threads:
            return original_lock(conn, key)
        seen_threads.add(thread)
        if thread.startswith('import-outlook'):
            first_keys['outlook'] = key
            original_lock(conn, key)
            first_locked.set()
            if not second_attempted.wait(5):
                raise AssertionError('second importer did not request its first address')
            if first_keys['generic'] != key and not second_locked.wait(5):
                raise AssertionError('second importer did not lock its different first address')
            return
        first_keys['generic'] = key
        if not first_locked.wait(5):
            raise AssertionError('first importer did not lock its first address')
        second_attempted.set()
        original_lock(conn, key)
        second_locked.set()

    with patch.object(record_store, 'advisory_xact_lock', side_effect=coordinated_lock):
        yield


@contextmanager
def competing_admin_and_outcome(address, admin_has_row, outcome_needs_row):
    require_isolated()
    original_lock, original_get = record_store.advisory_xact_lock, record_store.get_row

    def coordinated_lock(conn, key):
        if current_thread().name.startswith('inventory-admin') and key == 'registered-account:' + address:
            # The admin already owns the pool row. Let the outcome
            # reach that row before either operation proceeds.
            admin_has_row.set()
            if not outcome_needs_row.wait(5):
                raise AssertionError('outcome did not reach the pool row')
        return original_lock(conn, key)

    def coordinated_get(table, row_id, **kwargs):
        if (current_thread().name.startswith('inventory-outcome')
                and table == record_store.EMAIL_BUTLER_POOL and kwargs.get('for_update')):
            outcome_needs_row.set()
        return original_get(table, row_id, **kwargs)

    with patch.object(record_store, 'advisory_xact_lock', side_effect=coordinated_lock), patch.object(
        record_store, 'get_row', side_effect=coordinated_get
    ):
        yield


@contextmanager
def observed_delete_lock(address, delete_waiting):
    require_isolated()
    original_lock = record_store.advisory_xact_lock
    def observed_lock(conn, key):
        if key == 'registered-account:' + address:
            delete_waiting.set()
        return original_lock(conn, key)

    with patch.object(record_store, 'advisory_xact_lock', side_effect=observed_lock):
        yield


def outlook_profile_factory(invoked):
    def factory(parent, conn):
        require_isolated()
        from core.storage.email import address_allocations as allocations
        invoked.append(parent["id"])
        return allocations.create_inbox_profile(inbox_key=f"outlook:{parent['id']}", connector="outlook",
            credential_ref=f"pool:outlook:{parent['id']}", inbox_locator={"parent_id": parent["id"]}, conn=conn)
    return factory


@contextmanager
def paused_icloud_delete(parent_id, before_delete, release_delete):
    require_isolated()
    original_patch = record_store.patch_row
    def paused_delete(spec, row_id, changes, **kwargs):
        if spec is not record_store.ICLOUD_HIDE_POOL or row_id != parent_id or changes.get("status") != "tombstone":
            return original_patch(spec, row_id, changes, **kwargs)
        before_delete.set()
        if not release_delete.wait(5):
            raise RuntimeError("测试删除等待超时")
        return original_patch(spec, row_id, changes, **kwargs)
    with patch.object(record_store, "patch_row", side_effect=paused_delete):
        yield


@contextmanager
def deadlock_on_first_hme_claim(attempts):
    require_isolated()
    claim_next_row = record_store.claim_next_row
    from psycopg.errors import DeadlockDetected

    def claim_with_deadlock(*args, **kwargs):
        row = claim_next_row(*args, **kwargs)
        attempts.append(row["email"] if row else None)
        if len(attempts) == 1:
            raise DeadlockDetected("模拟领取事务发生 deadlock")
        return row

    with patch.object(record_store, "claim_next_row", side_effect=claim_with_deadlock):
        yield


@contextmanager
def return_completion_lock_order(admin_locked, sender_needs_pool, assert_wait):
    require_isolated()
    original_get_by, original_get = record_store.get_row_by, record_store.get_row

    def admin_get(table, *args, **kwargs):
        result = original_get_by(table, *args, **kwargs)
        if current_thread().name.startswith('return-admin') and table == record_store.EMAIL_BUTLER_POOL:
            admin_locked.set()
            assert_wait(sender_needs_pool.wait(5))
        return result

    def sender_get(table, *args, **kwargs):
        if current_thread().name.startswith('return-finish') and table == record_store.EMAIL_BUTLER_POOL:
            sender_needs_pool.set()
        return original_get(table, *args, **kwargs)

    with patch.object(record_store, 'get_row_by', side_effect=admin_get), patch.object(
        record_store, 'get_row', side_effect=sender_get
    ):
        yield
