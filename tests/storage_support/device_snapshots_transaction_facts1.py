"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def loads_expose_verified_row_digest_and_resaving_metadata_keeps_evidence_id_facts_1(first):
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT snapshot_digest,encrypted_payload FROM {pg.qualified('account_device_snapshots')} WHERE id=%s",
            (first["id"],),
        )
        digest, ciphertext = cur.fetchone()
    return ciphertext, digest


def caller_first_write_initializes_in_the_same_transaction_facts_2(AbortTransaction, case_snapshot):
    from core.storage.accounts import device_snapshots as case_store

    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {pg.qualified('registered_accounts')} (email, created_at, updated_at) VALUES (%s, now(), now()) RETURNING id",
            ("uncommitted@example.test",),
        )
        account_id = cur.fetchone()[0]
        case_store.save_snapshot(account_id, "uncommitted@example.test", case_snapshot, conn=conn)
        raise AbortTransaction()


def caller_transaction_rollback_undoes_snapshot_without_implicit_commit_facts_3(
    AbortTransaction, case_account_id, case_email, case_snapshot
):
    from core.storage.accounts import device_snapshots as case_store

    require_isolated()
    with pg.connect() as conn:
        case_store.save_snapshot(case_account_id, case_email, case_snapshot, conn=conn)
        raise AbortTransaction()
