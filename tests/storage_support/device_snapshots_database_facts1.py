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
        observed_1 = cur.fetchone()
    return observed_1


def caller_first_write_initializes_in_the_same_transaction_facts_2():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (pg.qualified("account_device_snapshots"),))
        observed_1 = cur.fetchone()[0]
        cur.execute(
            f"SELECT count(*) FROM {pg.qualified('registered_accounts')} WHERE email=%s", ("uncommitted@example.test",)
        )
        observed_2 = cur.fetchone()[0]
    return observed_1, observed_2
