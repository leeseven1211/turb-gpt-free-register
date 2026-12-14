"""受控历史清单的专用持久化，不经过通用批量参数裁剪。"""
from core.storage.operations import common
from core.storage.operations.diagnostic_revisions import json_value, proposal_digest, positive_id
from sqlalchemy import select
from core.storage.orm.operation_entities import DiagnosticManifest as Manifest, OperationTask
from core.storage.orm.operation_commands import by_id, change, columns, first, insert_returning

TABLE = "operation_diagnostic_manifests"


def find_cur(cur, batch_key, *, lock=False):
    statement = select(*columns(Manifest)).where(Manifest.batch_key == batch_key)
    return first(cur.connection, statement.with_for_update() if lock else statement)


def save_cur(cur, manifest):
    digest = proposal_digest(manifest)
    prior = find_cur(cur, manifest["batch_key"], lock=True)
    if prior:
        if prior["manifest_hash"] != digest:
            raise ValueError("批次已对应另一份诊断清单")
        return prior, True
    return insert_returning(cur.connection, Manifest, {
        "batch_key": manifest["batch_key"], "manifest_hash": digest, "manifest": manifest,
    }), False


def attach_cur(cur, manifest_id, *, command_id, task_id):
    change(cur.connection, Manifest, {
        "command_id": command_id, "task_id": task_id,
        "task_uuid": select(OperationTask.task_uuid).where(OperationTask.id == task_id).scalar_subquery(),
    }, Manifest.id == manifest_id)


def get_cur(cur, manifest_id):
    row = by_id(cur.connection, Manifest, int(positive_id(manifest_id)))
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
