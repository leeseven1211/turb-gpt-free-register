"""邮箱提供方的域名库存归属查询，私有快照与匹配器只在存储层使用。"""
from __future__ import annotations


def contains_domain_email(email: str) -> bool:
    """保持旧域名池快照的匹配与读取次数，不向外暴露整池或私有查找器。"""
    from core.storage import db_legacy

    return db_legacy._find_domain_email(db_legacy._load_domain_pool(), email) is not None
