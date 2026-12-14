"""Sub2API 巡检 501 条边界的专用合成数据与独立快照。"""

from core.storage import postgres, records, sub2api
from tests.storage_support.isolation import require_isolated
from tests.storage_support import other_records


class ChunkData:
    def __init__(self):
        require_isolated()
        records.init()
        sub2api.init()
        self.backend = "monitor-chunk-backend"
        with records.transaction() as conn, conn.cursor() as cur:
            cur.execute(
                f"""INSERT INTO {records._qualified(records.ACCOUNTS)} (email,created_at,updated_at)
                    SELECT 'chunk-'||number||'@example.test',%s,%s
                    FROM generate_series(1,501) number RETURNING id""",
                (records._now(), records._now()),
            )
            self.accounts = sorted(row["id"] for row in cur.fetchall())
        self.owner = self.accounts[0]
        self.email = other_records.snapshot_account(self.owner)["email"]
        self.filename = "monitor-chunk.json"
        self.credential_id = other_records.create_codex_credential(
            {
                "filename": self.filename,
                "email": self.email,
                "content": {
                    "email": self.email,
                    "access_token": "isolated-access",
                    "refresh_token": "isolated-refresh",
                },
            }
        )

    def repair_states(self):
        require_isolated()
        with records.transaction() as conn:
            conn.execute(
                f"""INSERT INTO {postgres.qualified("sub2api_monitor_repairs")} (backend,account_id,data)
                    SELECT %s,id,jsonb_build_object('stage','sync_wait','manual_requested',true,
                        'remote_account_ids',jsonb_build_array(100000+id),
                        'superseded_targets',jsonb_build_object((100000+id)::text,200000+id))
                    FROM {records._qualified(records.ACCOUNTS)} WHERE id=ANY(%s)""",
                (self.backend, self.accounts),
            )
        return {
            account_id: {
                "stage": "waiting_manual",
                "attempt_count": 2,
                "remote_account_ids": [100000 + account_id, 300000 + account_id],
                "superseded_targets": {str(200000 + account_id): 400000 + account_id},
            }
            for account_id in self.accounts
        }

    def intent(self):
        return {
            "filename": self.filename,
            "credential_id": self.credential_id,
            "account_id": self.owner,
            "email": self.email,
            "generation": "new-generation",
            "remote_account_ids": list(range(5000, 5501)),
        }

    def seed_jobs(self):
        require_isolated()
        with records.transaction() as conn:
            conn.execute(
                f"""INSERT INTO {sub2api._table()}
                    (filename,backend,target_key,remote_account_id,account_id,credential_id,email,
                     generation,status,stage,trigger,dispatch_requested,error_code)
                    SELECT %s,%s,target,target,%s,%s,%s,
                        'old-generation','success','complete','sub2api_monitor',FALSE,'old-code'
                    FROM generate_series(5000,5500) target""",
                (self.filename, self.backend, self.owner, self.credential_id, self.email),
            )

    def rows(self, kind):
        require_isolated()
        if kind not in {"repairs", "jobs"}:
            raise ValueError("未知巡检快照类型")
        table = (
            postgres.qualified("sub2api_monitor_repairs") if kind == "repairs" else sub2api._table()
        )
        order = "account_id" if kind == "repairs" else "id"
        with records.transaction() as conn:
            return list(
                conn.execute(
                    f"SELECT * FROM {table} WHERE backend=%s ORDER BY {order}", (self.backend,)
                ).fetchall()
            )
