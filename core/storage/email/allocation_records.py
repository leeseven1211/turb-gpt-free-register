"""母资源、子地址账本和固定收件配置版本的读写。"""
from __future__ import annotations

from typing import Any

from core.storage import postgres as postgres_store
from core.storage import records as record_store
from core.storage.email.allocation_contracts import (
    DEFAULT_MAX_CHILDREN,
)


def get_parent(source: str, parent_id: int, *, conn=None) -> dict | None:
    from core.storage.email import address_allocations as legacy

    return record_store.get_row(legacy._parent_table(source), int(parent_id), conn=conn)


def configure_parent(source: str, parent_id: int, *, enabled: bool = True,
                     max_children: int = DEFAULT_MAX_CHILDREN, inbox_profile_id: int | None = None,
                     conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    if int(max_children) < 0:
        raise ValueError("母资源派生上限不能为负数")
    table = legacy._parent_table(source)
    with legacy._connection(conn) as current:
        row = record_store.get_row(table, parent_id, conn=current, for_update=True)
        if not row:
            raise ValueError("母邮箱资源不存在")
        policy = dict(row.get("derivation_policy") or {})
        policy.update(enabled=bool(enabled), max_children=int(max_children))
        if inbox_profile_id is not None:
            if not legacy.get_inbox_profile(inbox_profile_id, conn=current):
                raise ValueError("收件配置版本不存在")
            policy["inbox_profile_id"] = int(inbox_profile_id)
        record_store.patch_row(table, parent_id, {"derivation_policy": policy}, conn=current)
        return record_store.get_row(table, parent_id, conn=current)


def get_allocation(allocation_id: int, *, conn=None) -> dict | None:
    return record_store.get_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, allocation_id, conn=conn)


def find_allocation(*, address: str = "", acquisition_id: str = "", conn=None) -> dict | None:
    from core.storage.email import address_allocations as legacy

    if acquisition_id:
        return record_store.get_row_by(record_store.EMAIL_ADDRESS_ALLOCATIONS, "acquisition_id", acquisition_id, conn=conn)
    if address:
        return record_store.get_row_by(record_store.EMAIL_ADDRESS_ALLOCATIONS, "address_norm", legacy.normalize_address(address), conn=conn)
    raise ValueError("需要完整地址或领取身份")


def list_allocations(*, source: str = "", parent_id: int | None = None, owner_kind: str = "",
                     owner_id: Any = "", state: str = "", limit: int = 100, offset: int = 0,
                     q: str = "", parent_q: str = "", related_q: str = "", created_from: str = "", created_to: str = "", conn=None) -> list[dict]:
    predicates, values = allocation_filters(source=source, parent_id=parent_id, owner_kind=owner_kind,
        owner_id=owner_id, state=state, q=q, parent_q=parent_q, related_q=related_q,
        created_from=created_from, created_to=created_to)
    return record_store.list_rows(record_store.EMAIL_ADDRESS_ALLOCATIONS, where=" AND ".join(predicates), params=values,
                                  order_by="id ASC", limit=max(1, int(limit)), offset=max(0, int(offset)), conn=conn)


def allocation_filters(*, source="", parent_id=None, owner_kind="", owner_id="", state="",
                       q="", parent_q="", related_q="", created_from="", created_to="") -> tuple[list[str], list]:
    """列表与总数共用同一组筛选，所有用户文本仅作为绑定参数。"""
    predicates, values = [], []
    for name, value in (("source", source), ("parent_id", parent_id), ("owner_kind", owner_kind), ("owner_id", owner_id), ("state", state)):
        if value is not None and value != "":
            predicates.append(f'"{name}" = %s')
            values.append(str(value) if name == "owner_id" else value)
    for column, value in (("address", q), ("parent_address", parent_q)):
        if str(value or "").strip():
            predicates.append(f"{column} ILIKE %s")
            values.append("%" + str(value).strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
    if str(related_q or "").strip():
        predicates.append("(owner_id ILIKE %s OR account_id::text ILIKE %s)")
        term = "%" + str(related_q).strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        values.extend((term, term))
    if created_from:
        predicates.append("created_at::timestamptz >= %s::timestamptz")
        values.append(created_from)
    if created_to:
        predicates.append("created_at::timestamptz < (%s::date + INTERVAL '1 day')")
        values.append(created_to)
    return predicates, values


def allocation_summary(*, source: str = "", conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    with legacy._connection(conn) as current, current.cursor() as cur:
        where = " WHERE source = %s" if source else ""
        cur.execute(f"SELECT state, count(*) AS n FROM {postgres_store.qualified(record_store.EMAIL_ADDRESS_ALLOCATIONS.name)}{where} GROUP BY state", (source,) if source else ())
        counts = {row["state"]: int(row["n"]) for row in cur.fetchall()}
        parents = parent_allocation_counts(source=source, conn=current)
        return {"total": sum(counts.values()), "parent_count": len(parents),
                **{state: counts.get(state, 0) for state in sorted(legacy._STATES)}}


def parent_allocation_counts(*, source: str = "", parent_ids: list[int] | None = None, conn=None) -> list[dict]:
    """管理列表一次聚合母资源历史额度，避免逐母资源查询账本。"""
    from core.storage.email import address_allocations as legacy

    clauses, values = [], []
    if source:
        clauses.append("source = %s")
        values.append(source)
    if parent_ids is not None:
        clauses.append("parent_id = ANY(%s)")
        values.append([int(item) for item in parent_ids])
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with legacy._connection(conn) as current, current.cursor() as cur:
        cur.execute(f"""SELECT source, parent_id, count(*) AS issued,
                        count(*) FILTER (WHERE state = 'available') AS available,
                        count(*) FILTER (WHERE state = 'disabled') AS disabled,
                        count(*) FILTER (WHERE state = 'reserved') AS reserved,
                        count(*) FILTER (WHERE state = 'used') AS used,
                        count(*) FILTER (WHERE state = 'replaced') AS replaced,
                        count(*) FILTER (WHERE state = 'retired') AS retired
                        FROM {postgres_store.qualified(record_store.EMAIL_ADDRESS_ALLOCATIONS.name)}{where}
                        GROUP BY source, parent_id ORDER BY source, parent_id""", values)
        return [dict(row) for row in cur.fetchall()]


def mark_allocation_state(allocation_id: int, state: str, *, account_id: int | None = None,
                          data: dict | None = None, conn=None) -> dict | None:
    from core.storage.email import address_allocations as legacy

    if state not in legacy._STATES:
        raise ValueError("未知的子地址状态")
    with legacy._connection(conn) as current:
        row = record_store.get_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, allocation_id, conn=current, for_update=True)
        if not row:
            return None
        if state in {"available", "disabled"} and (row["state"] not in {"available", "disabled"} or any(
            row.get(key) is not None for key in ("acquisition_id", "owner_kind", "owner_id", "account_id")
        )):
            raise ValueError("已领取或已绑定的子地址不能重新投入库存")
        if row["state"] in {"replaced", "retired"} and state != row["state"]:
            raise ValueError("已替换或退役的子地址不能重新分配")
        metadata = legacy._metadata(data)
        if set(metadata) & set(record_store.EMAIL_ADDRESS_ALLOCATIONS.promoted):
            raise ValueError("子地址身份字段不能通过扩展事实修改")
        changes = {**metadata, "state": state}
        if account_id is not None:
            changes["account_id"] = int(account_id)
        record_store.patch_row(record_store.EMAIL_ADDRESS_ALLOCATIONS, allocation_id, changes, conn=current)
        return legacy.get_allocation(allocation_id, conn=current)


def create_inbox_profile(*, inbox_key: str, connector: str, credential_ref: str,
                         inbox_locator: dict, data: dict | None = None, conn=None) -> dict:
    from core.storage.email import address_allocations as legacy

    if not all(str(value or "").strip() for value in (inbox_key, connector, credential_ref)):
        raise ValueError("收件配置需要稳定身份、连接器和密钥引用")
    metadata = legacy._metadata(data)
    locator = legacy._metadata(inbox_locator)
    with legacy._connection(conn) as current:
        record_store.advisory_xact_lock(current, f"email-inbox-profile:{inbox_key}")
        versions = record_store.list_rows(record_store.EMAIL_INBOX_PROFILES, where="inbox_key = %s", params=(inbox_key,),
                                          order_by="revision DESC", limit=1, conn=current)
        previous = versions[0] if versions else None
        if previous and previous["state"] == "active" and all(previous.get(key) == value for key, value in {
            "connector": connector, "credential_ref": credential_ref, "inbox_locator": locator, **metadata,
        }.items()):
            return previous
        profile_id = record_store.insert_row(record_store.EMAIL_INBOX_PROFILES, {
            **metadata, "inbox_key": inbox_key, "revision": int(previous["revision"]) + 1 if previous else 1,
            "connector": connector, "credential_ref": credential_ref, "inbox_locator": locator,
            "evidence_rules_version": metadata.get("evidence_rules_version", 1), "state": "active",
        }, conn=current)
        return legacy.get_inbox_profile(profile_id, conn=current)


def get_inbox_profile(profile_id: int, *, conn=None) -> dict | None:
    return record_store.get_row(record_store.EMAIL_INBOX_PROFILES, profile_id, conn=conn)


def list_inbox_profiles(*, inbox_key: str = "", state: str = "", conn=None) -> list[dict]:
    clauses, values = [], []
    for name, value in (("inbox_key", inbox_key), ("state", state)):
        if value:
            clauses.append(f"{name} = %s")
            values.append(value)
    return record_store.list_rows(record_store.EMAIL_INBOX_PROFILES, where=" AND ".join(clauses), params=values,
                                  order_by="id DESC", conn=conn)


def retire_inbox_profile(profile_id: int, *, conn=None) -> dict | None:
    from core.storage.email import address_allocations as legacy

    record_store.patch_row(record_store.EMAIL_INBOX_PROFILES, profile_id, {"state": "retired"}, conn=conn)
    return legacy.get_inbox_profile(profile_id, conn=conn)


def address_is_taken(address: str, *, conn=None) -> bool:
    """包含归档账号和所有池记录，完整地址一经使用便不跨意图复用。"""
    from core.storage.email import address_allocations as legacy

    normalized = legacy.normalize_address(address)
    with legacy._connection(conn) as current:
        if legacy.find_allocation(address=normalized, conn=current):
            return True
        for table in (record_store.ACCOUNTS, *legacy._PARENT_TABLES.values()):
            if record_store.get_row_by(table, "email", normalized, lower=True, conn=current):
                return True
        return False


def _new_address(parent_address: str, tag_length: int) -> tuple[str, str]:
    from core.storage.email import address_allocations as legacy

    local, separator, domain = parent_address.rpartition("@")
    if not separator or not local or not domain or "+" in local:
        raise ValueError("母资源必须是未带标签的完整邮箱地址")
    tag = "".join(legacy.secrets.choice(legacy.string.ascii_lowercase + legacy.string.digits) for _ in range(tag_length))
    address = f"{local}+{tag}@{domain}"
    if len((local + "+" + tag).encode("utf-8")) > 64 or len(address.encode("utf-8")) > 254:
        raise ValueError("派生地址超过邮箱长度限制")
    return address, tag
