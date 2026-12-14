"""注册事实迁移的显式数据库配置检查；不建表。"""
from core.storage import postgres


def database_configured() -> bool:
    return postgres.enabled()
