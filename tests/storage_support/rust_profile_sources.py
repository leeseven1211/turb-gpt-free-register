"""Rust 原生快照回归的隔离数据库准备与独立观测。"""
from core.storage import postgres
from core.storage.accounts import device_snapshots
from tests.storage_support.isolation import require_isolated
from tests.storage_support.record_fixtures import create_account, update_account


def prepare_account(email):
    require_isolated()
    device_snapshots._READY_KEY = None
    device_snapshots.init()
    return create_account({"email": email})


def save(account_id, email, snapshot):
    require_isolated()
    return device_snapshots.save_snapshot(account_id, email, snapshot)


def change_email(account_id, email):
    require_isolated()
    update_account(account_id, {"email": email})


def swap_ciphertext(source_id, target_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        table = postgres.qualified("account_device_snapshots")
        cur.execute(
            f"UPDATE {table} SET encrypted_payload = "
            f"(SELECT encrypted_payload FROM {table} WHERE id=%s) WHERE id=%s",
            (source_id, target_id),
        )


def remove_snapshot_table():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TABLE {postgres.qualified('account_device_snapshots')}")


def snapshot_table_exists():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (postgres.qualified("account_device_snapshots"),))
        return cur.fetchone()[0] is not None
