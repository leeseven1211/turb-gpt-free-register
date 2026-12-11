"""构造操作网关测试使用的配置快照。"""
from __future__ import annotations

from types import MappingProxyType


class _ConfigSnapshot:
    __slots__ = ("revision", "values", "sources")

    def __init__(self, values: MappingProxyType, revision: int = 41) -> None:
        self.revision = revision
        self.values = values
        self.sources = MappingProxyType({"SYNTHETIC_DRIVER": "test.config"})

    def as_dict(self):
        return {key: value for key, value in self.values.items()}
