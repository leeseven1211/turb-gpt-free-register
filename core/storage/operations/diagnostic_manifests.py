"""受控历史清单的专用持久化，不经过通用批量参数裁剪。"""
from core.storage.operations import common
from core.storage.operations.diagnostic_revisions import json_value, proposal_digest, positive_id

TABLE = "operation_diagnostic_manifests"


def find_cur(cur, batch_key, *, lock=False):
    cur.execute(f"SELECT * FROM {common._table(TABLE)} WHERE batch_key=%s" + (" FOR UPDATE" if lock else ""), (batch_key,))
    row = cur.fetchone()
    return dict(row) if row else None


def save_cur(cur, manifest):
    digest = proposal_digest(manifest)
    prior = find_cur(cur, manifest["batch_key"], lock=True)
    if prior:
        if prior["manifest_hash"] != digest:
            raise ValueError("批次已对应另一份诊断清单")
        return prior, True
    cur.execute(f"INSERT INTO {common._table(TABLE)} (batch_key,manifest_hash,manifest) "
                "VALUES (%s,%s,%s::jsonb) RETURNING *", (manifest["batch_key"], digest, json_value(manifest)))
    return dict(cur.fetchone()), False


def attach_cur(cur, manifest_id, *, command_id, task_id):
    cur.execute(f"UPDATE {common._table(TABLE)} SET command_id=%s,task_id=%s, "
                f"task_uuid=(SELECT task_uuid FROM {common._table('operation_tasks')} WHERE id=%s) WHERE id=%s",
                (command_id, task_id, task_id, manifest_id))


def get_cur(cur, manifest_id):
    cur.execute(f"SELECT * FROM {common._table(TABLE)} WHERE id=%s", (int(positive_id(manifest_id)),))
    row = cur.fetchone()
    if not row:
        raise LookupError("诊断清单不存在")
    return dict(row)


def entries_cur(cur, manifest_id, run_ids):
    # 只反序列化当前块，历史清单可以超过一个命令块。
    cur.execute(f"""SELECT item FROM {common._table(TABLE)} m
        CROSS JOIN LATERAL jsonb_array_elements(m.manifest->'entries') item
        WHERE m.id=%s AND item #>> '{{proposal,run_id}}'=ANY(%s::text[])""",
                (int(positive_id(manifest_id)), [positive_id(value) for value in run_ids]))
    return {row["item"]["proposal"]["run_id"]: row["item"] for row in cur.fetchall()}
