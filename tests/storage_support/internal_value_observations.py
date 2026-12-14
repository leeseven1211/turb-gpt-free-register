"""内部纯值投影的有限观察入口；不返回会话、表或可执行查询能力。"""
from core.storage.accounts import password_recovery
from core.storage.operations import store, recovery


def scrub_operation_value(value):
    return store._scrub(value)


def classify_lost_receipt(run):
    return recovery._recovery_result(run)


def validate_replay_session(protocol, session_info, owner, provenance):
    return password_recovery._validate_protocol_session(
        protocol, session_info, password_recovery._owner(owner), provenance)
