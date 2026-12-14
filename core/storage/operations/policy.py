"""任务事实的公开纯规则，不提供连接、表名或可执行表达式。"""
from core.storage.operations import common
from core.storage.operations import permits, sentinel_checks

ACTIVE_RUN_STATUSES = common._ACTIVE_RUN_STATUSES


def account_is_deactivated(account):
    return common._account_is_deactivated(account)


def task_is_user_deleted(task):
    return common._task_is_user_deleted(task)


def scrub_operation_data(value):
    return common._scrub(value)


def redact_credential_patterns(value):
    return common._PROXY_RE.sub(r'\g<scheme>***@', common._JWT_RE.sub('[REDACTED_TOKEN]', value))


def capacity_reasons(scopes, counts):
    return permits._capacity_reasons(scopes, counts)


def participates_settlement(execution_key, task_type, metadata):
    return permits._participates_settlement(execution_key, task_type, metadata)


def normalize_sentinel_key(value):
    return sentinel_checks._key(value)
