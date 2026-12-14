"""基础行表原子领取与删除。"""

from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import BigInteger, any_, bindparam, delete, update
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.sql.elements import Grouping, TextClause

from core.storage import records
from core.storage.record_tables.spec import TableSpec
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import patch_values, row_session, mapped_clause
from core.storage.record_rows.bulk import delete_rows_where_returning as delete_rows_where_returning
from core.storage.record_rows.locked_claims import claim_next_row as claim_next_row


def claim_row(
    table: str | TableSpec,
    row_id: int,
    *,
    changes: dict,
    guard: str,
    guard_params: Iterable[Any] = (),
    conn=None,
) -> bool:
    """条件更新实现原子抢占：guard 不成立就不改，返回 False。

    取代"读出来判断状态再写回"的两步写法——那种写法在两个进程之间没有互斥，
    两边都会读到 idle 然后都以为抢到了。
    """
    spec = records._resolve(table)
    records.init()
    model = record_model(spec)
    condition = mapped_clause(model, guard, guard_params)
    if isinstance(condition, TextClause):
        condition = Grouping(condition)
    statement = update(model).where(model.id == int(row_id), condition).values(
        **patch_values(spec, model, changes),
    ).returning(model.id).execution_options(synchronize_session=False)
    with row_session(conn) as session:
        return session.scalar(statement) is not None


def delete_rows(table: str | TableSpec, ids: Iterable[int], *, conn=None) -> int:
    spec = records._resolve(table)
    records.init()
    wanted = [int(i) for i in ids]
    if not wanted:
        return 0
    model = record_model(spec)
    wanted_ids = bindparam("record_delete_ids", wanted, type_=ARRAY(BigInteger))
    statement = delete(model).where(model.id == any_(wanted_ids)).execution_options(synchronize_session=False)
    with row_session(conn) as session:
        return session.execute(statement).rowcount
