"""旧整表调用的逐行乐观并发兼容；不覆盖或删除未明确给出的行。"""
from __future__ import annotations

import json


def _row_signature(row: dict) -> str:
    """用于判断一行是否变化。派生字段不参与，避免它自己触发一次写。"""
    return json.dumps(
        {k: v for k, v in row.items() if k != "copy_line"},
        ensure_ascii=False, sort_keys=True, default=str,
    )


def _sync_table(spec, rows: list[dict], *, conn=None) -> None:
    """兼容接缝：逐行应用显式 payload，绝不把它当成全表快照。

    正常业务写入口不应调用本函数；它只为迁移期私有 façade 和旧测试保留。旧实现
    会先读整表、用全量快照覆盖字段，并删除快照中缺失的当前行，这两种行为都会把
    并发新增或更新抹掉。现在只处理调用者明确给出的行，不扫描、不删除；带有
    ``__record_version`` 的旧快照还会经过 ``xmin`` 乐观校验。没有版本的现有行
    也拒绝覆盖（相同行则 no-op），任何冲突都抛出 ``SnapshotConflictError``，不能
    让上层把“没有写入”误报成成功。
    """

    def _apply(active) -> None:
        for row in rows:
            payload = dict(row or {})
            rid = payload.pop("id", None)
            version = payload.pop("__record_version", None)
            if rid is None:
                new_id = owner.record_store.insert_row(spec, payload, conn=active)
                row["id"] = new_id
                continue
            rid = int(rid)
            if version is not None:
                applied = owner.record_store.patch_row_if_version(
                    spec, rid, payload, str(version), conn=active,
                )
                if not applied:
                    raise owner.SnapshotConflictError(
                        f"{spec.name}#{rid} 的兼容快照版本已变化，拒绝覆盖"
                    )
                continue
            existing = owner.record_store.get_row(spec, rid, conn=active)
            if existing is None:
                owner.record_store.insert_row(spec, {**payload, "id": rid}, conn=active)
            elif owner._row_signature(existing) != owner._row_signature({**payload, "id": rid}):
                # 没有 xmin 就无法区分“调用方有意修改的字段”和“旧快照里的
                # 陈旧字段”。宁可显式拒绝，也不能把整个旧快照重新 patch 回去。
                raise owner.SnapshotConflictError(
                    f"{spec.name}#{rid} 缺少快照版本，拒绝覆盖现有行"
                )

    if conn is not None:
        _apply(conn)
        return
    with owner.record_store.transaction() as own:
        _apply(own)


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.db_legacy as owner
