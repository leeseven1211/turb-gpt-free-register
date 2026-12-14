"""结算域技术身份；构造参数兼容旧签名，连接地址只由存储层解析。"""
from dataclasses import dataclass, field

from core.storage.database_identity import DatabaseIdentity, capture_database


@dataclass(frozen=True)
class SettlementDomain:
    database_url: DatabaseIdentity = field(repr=False)
    operation_schema: str
    permit_schema: str
    domain_id: str

    def __post_init__(self):
        object.__setattr__(self, 'database_url', capture_database(self.database_url))
