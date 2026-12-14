"""离线账号用例的固定数据库禁连替换目标。"""
from core.storage import postgres


def postgres_target():
    return postgres
