"""运行进程公开存储生命周期；连接配置与池仅属于数据层。"""
from core.storage import postgres


def require_ready() -> None:
    postgres.require_ready()


def close() -> None:
    postgres.close_pools()


def domain_identity() -> str:
    """实例锁使用的非敏感存储域标识。"""
    return postgres.schema_name()
