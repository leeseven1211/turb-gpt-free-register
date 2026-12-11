"""行表字段、生成列和索引的结构定义。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TableSpec:
    """一张表的结构。

    promoted: 列名 -> SQL 类型。这些列同时也是 payload 里的同名字段，读出来时
              会合并回扁平 dict，调用方感知不到拆分。
    derived:  列名 -> (来源字段, 计算函数)。用于 payload 里没有同名字段、但需要
              索引的列（例如 deactivated 由 account_status 推导）。部分更新时，
              只有来源字段出现在本次改动里才重算，避免无关更新把它连带清零。
    """
    name: str
    promoted: dict[str, str]
    generated: dict[str, str] = field(default_factory=dict)
    unique: tuple[str, ...] = ()
    indexes: tuple[tuple[str, ...], ...] = ()
    partial_unique: tuple[tuple[tuple[str, ...], str], ...] = ()
    derived: dict[str, tuple[tuple[str, ...], Any]] = field(default_factory=dict)
