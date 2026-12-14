"""退役归档的小型身份关系索引和跨文件引用范围。"""
from __future__ import annotations


def _string(value):
    return None if value is None else str(value)


def _identity(section, row):
    if section == "tasks":
        kind, identifier, row_uuid, retired = "task", row.get("id"), row.get("task_uuid"), row.get("task_type") in owner._RETIRED
    elif section == "runs":
        kind, identifier, row_uuid, retired = "run", row.get("id"), row.get("run_uuid"), False
    elif section == "batches":
        kind, identifier, row_uuid, retired = "batch", row.get("id"), row.get("batch_uuid"), row.get("batch_type") in owner._RETIRED
    elif section == "batch_items":
        kind, row_uuid, retired = "link", None, False
        identifier = owner.json.dumps([row.get("task_id"), row.get("run_id"), row.get("batch_id")], separators=(",", ":"))
    else:
        return None
    identifier = owner._string(identifier) if identifier is not None else "uuid:" + str(row_uuid or "")
    if identifier == "uuid:":
        raise ValueError("retired_features_archive_missing_identity")
    return (kind, identifier, owner._string(row_uuid), owner._string(row.get("task_id")), owner._string(row.get("task_uuid")),
            owner._string(row.get("run_id")), owner._string(row.get("batch_id")), owner._string(row.get("source_system")),
            owner._string(row.get("source_id")), retired)


def _index(conn, path):
    try:
        with owner._opened(path) as (directory, raw, version):
            identities = {}
            for event, name, row in owner._walk(raw):
                if event == "row" and name in {"tasks", "runs", "batches", "batch_items"}:
                    item = owner._identity(name, row)
                    key = item[:2]
                    if key in identities and identities[key] != item:
                        raise ValueError("retired_features_archive_conflicting_identity")
                    identities[key] = item
            owner._unchanged(directory, raw, path.name, version)
    except owner._ArchiveMissing:
        # 上次逐文件动作可能成功、但其队列删除尚未提交，保留已保存身份供其它分片使用。
        return
    with conn.cursor() as cur:
        # 发布混合档后、删除队列提交前可能退出。原始身份必须保留到整批完成，
        # 不能用重试时已净化的文件覆盖它；外部改写若复用身份则拒绝猜测归属。
        cur.execute(f"SELECT kind,identity,uuid,task_id,task_uuid,run_id,batch_id,source_system,source_id,retired "
                    f"FROM {owner.postgres.qualified(owner._IDENTITIES)} WHERE path=%s", (str(path),))
        previous = {tuple(row.values())[:2]: tuple(row.values()) for row in cur.fetchall()}
        pending = []
        for key, item in identities.items():
            if key not in previous:
                pending.append(item)
                continue
            old = previous[key]
            if old[:-1] != item[:-1] or item[0] in {"task", "batch"} and old[-1] != item[-1]:
                raise ValueError("retired_features_archive_conflicting_identity")
        if pending:
            cur.executemany(f"INSERT INTO {owner.postgres.qualified(owner._IDENTITIES)} "
                            "(path,kind,identity,uuid,task_id,task_uuid,run_id,batch_id,source_system,source_id,retired) "
                            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                            ((str(path), *item) for item in pending))
        cur.execute(f"UPDATE {owner.postgres.qualified(owner._QUEUE)} SET source_version=%s WHERE path=%s", (owner.Jsonb(version), str(path)))
    conn.commit()


def _mark_relations(conn):
    table = owner.postgres.qualified(owner._IDENTITIES)
    with conn.cursor() as cur:
        # 临时生命周期的新表尚无统计信息，先采样，确保跨档关联使用身份索引。
        cur.execute(f"ANALYZE {table}")
        cur.execute(f"SELECT 1 FROM {table} WHERE kind='task' GROUP BY identity HAVING bool_or(retired) AND NOT bool_and(retired) "
                    f"UNION ALL SELECT 1 FROM {table} WHERE kind='task' AND uuid IS NOT NULL GROUP BY uuid "
                    "HAVING bool_or(retired) AND NOT bool_and(retired) LIMIT 1")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_identity")
        cur.execute(f"""SELECT 1 FROM {table} r WHERE r.kind='run'
            AND EXISTS (SELECT 1 FROM {table} t WHERE t.kind='task' AND t.retired AND
                ((r.task_id IS NOT NULL AND t.identity=r.task_id) OR (r.task_uuid IS NOT NULL AND t.uuid=r.task_uuid)))
            AND EXISTS (SELECT 1 FROM {table} t WHERE t.kind='task' AND NOT t.retired AND
                ((r.task_id IS NOT NULL AND t.identity=r.task_id) OR (r.task_uuid IS NOT NULL AND t.uuid=r.task_uuid))) LIMIT 1""")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_owner")
        cur.execute(f"""UPDATE {table} r SET retired=EXISTS(SELECT 1 FROM {table} t WHERE t.kind='task' AND t.retired
            AND ((r.task_id IS NOT NULL AND t.identity=r.task_id) OR (r.task_uuid IS NOT NULL AND t.uuid=r.task_uuid)))
            WHERE r.kind='run'""")
        cur.execute(f"SELECT 1 FROM {table} WHERE kind='run' GROUP BY identity HAVING bool_or(retired) AND NOT bool_and(retired) "
                    f"UNION ALL SELECT 1 FROM {table} WHERE kind='run' AND uuid IS NOT NULL GROUP BY uuid "
                    "HAVING bool_or(retired) AND NOT bool_and(retired) LIMIT 1")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_identity")
        cur.execute(f"""SELECT 1 FROM {table} l WHERE l.kind='link'
            AND EXISTS (SELECT 1 FROM {table} p WHERE p.retired AND
                ((p.kind='task' AND p.identity=l.task_id) OR (p.kind='run' AND p.identity=l.run_id)))
            AND EXISTS (SELECT 1 FROM {table} p WHERE NOT p.retired AND
                ((p.kind='task' AND p.identity=l.task_id) OR (p.kind='run' AND p.identity=l.run_id))) LIMIT 1""")
        if cur.fetchone():
            raise ValueError("retired_features_archive_conflicting_owner")
        cur.execute(f"""UPDATE {table} l SET retired=EXISTS(SELECT 1 FROM {table} parent WHERE parent.retired AND
            ((parent.kind='task' AND l.task_id IS NOT NULL AND parent.identity=l.task_id)
             OR (parent.kind='run' AND l.run_id IS NOT NULL AND parent.identity=l.run_id))) WHERE l.kind='link'""")
    conn.commit()


def _references(raw):
    values, sources = set(), set()
    dedicated = False
    for event, name, row in owner._walk(raw):
        if event != "row" or name not in owner._SECTIONS:
            continue
        dedicated = dedicated or name in owner._DEDICATED
        for key in ("task_id", "run_id", "task_uuid", "run_uuid", "batch_id"):
            if row.get(key) is not None:
                values.add(str(row[key]))
        if name in {"tasks", "runs", "batches"} and row.get("id") is not None:
            values.add(str(row["id"]))
        if name == "run_logs" and str(row.get("log_ref", "")).startswith("run:"):
            values.add(str(row["log_ref"])[4:])
        if name == "dependencies":
            for prefix in ("parent", "child"):
                system, identifier = row.get(prefix + "_source_system"), row.get(prefix + "_source_id")
                if system is not None and identifier is not None:
                    sources.add((str(system), str(identifier)))
        if name == "diagnostic_manifests":
            manifest = row.get("manifest")
            if isinstance(manifest, dict) and isinstance(manifest.get("entries"), list):
                for entry in manifest["entries"]:
                    proposal = entry.get("proposal") if isinstance(entry, dict) else None
                    if isinstance(proposal, dict):
                        values.update(str(proposal[key]) for key in ("task_id", "run_id", "task_uuid", "run_uuid") if proposal.get(key) is not None)
    return values, sources, dedicated


def _scope(conn, values, sources):
    table = owner.postgres.qualified(owner._IDENTITIES)
    result = {key: set() for key in ("task", "task_uuid", "run", "run_uuid", "batch", "source", "kept_task", "kept_task_uuid", "kept_run", "kept_run_uuid")}
    with conn.cursor() as cur:
        cur.execute(f"SELECT kind,identity,uuid,retired FROM {table} WHERE kind IN ('task','run') "
                    "AND (identity=ANY(%s) OR uuid=ANY(%s))", (list(values), list(values)))
        for row in cur.fetchall():
            if row["retired"]:
                result[row["kind"]].add(row["identity"])
                if row["uuid"]:
                    result[row["kind"] + "_uuid"].add(row["uuid"])
            else:
                result["kept_" + row["kind"]].add(row["identity"])
                if row["uuid"]:
                    result["kept_" + row["kind"] + "_uuid"].add(row["uuid"])
        cur.execute(f"""SELECT DISTINCT candidate.id FROM (
            SELECT identity AS id FROM {table} WHERE kind='batch' AND retired AND identity=ANY(%s)
            UNION SELECT batch_id AS id FROM {table} WHERE kind='task' AND retired AND batch_id=ANY(%s)
            ) candidate WHERE NOT EXISTS (SELECT 1 FROM {table} kept WHERE kept.kind IN ('task','run','link')
                AND NOT kept.retired AND kept.batch_id=candidate.id)""", (list(values), list(values)))
        result["batch"].update(row["id"] for row in cur.fetchall())
        for system, identifier in sources:
            cur.execute(f"SELECT retired FROM {table} WHERE kind='task' AND source_system=%s "
                        "AND (source_id=%s OR identity=%s)", (system, identifier, identifier))
            rows = cur.fetchall()
            if rows and all(row["retired"] for row in rows):
                result["source"].add((system, identifier))
    conn.commit()
    return result


def _related(row, scope):
    old_task = owner._string(row.get("task_id")) in scope["task"] or owner._string(row.get("task_uuid")) in scope["task_uuid"]
    old_run = owner._string(row.get("run_id")) in scope["run"] or owner._string(row.get("run_uuid")) in scope["run_uuid"]
    if (old_task or old_run) and (owner._string(row.get("task_id")) in scope["kept_task"]
                                or owner._string(row.get("task_uuid")) in scope["kept_task_uuid"]
                                or owner._string(row.get("run_id")) in scope["kept_run"]
                                or owner._string(row.get("run_uuid")) in scope["kept_run_uuid"]):
        raise ValueError("retired_features_archive_conflicting_owner")
    return old_task or old_run


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.retired_archives as owner
