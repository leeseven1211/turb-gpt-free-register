"""只包装离线合成连接，避免普通测试调用内部连接适配入口。"""
from core.storage.operations.account_stage_work import account_stage_scope


def synthetic_stage_scope(connection):
    return account_stage_scope(connection)
