"""固定 SQL 编译观测，返回已生成文本；不接受任意 SQL、连接或表规格。"""
from unittest.mock import Mock


def account_projection_table():
    from core.storage import postgres
    from sqlalchemy.dialects.postgresql import dialect
    preparer = dialect().identifier_preparer
    return f"{preparer.quote_schema(postgres.schema_name())}.{preparer.quote('registered_accounts')}"


def rule_history_fingerprint():
    from core.storage.operations.diagnostic_history_sources import history_input_fingerprint_sql
    return history_input_fingerprint_sql(run_alias="r")


def rule_event_predicate():
    from core.storage.operations.diagnostic_correction_source import rule_event_predicate_sql
    return rule_event_predicate_sql(run_alias="r", event_alias="e")


def diagnostic_basis():
    from core.storage.operations import diagnostics
    return diagnostics.diagnostic_basis_sql(run_alias="r")


def diagnostic_event_detail():
    from core.storage.operations import diagnostics
    return diagnostics._event_detail_sql('"e"')


def diagnostic_event_token():
    from core.storage.operations import diagnostics
    return diagnostics.diagnostic_event_token_sql(event_alias="e")


def read_rule_events(cursor, run):
    if not isinstance(cursor, Mock):
        raise TypeError("离线规则观测只接受 Mock 游标")
    from core.storage.operations.diagnostic_correction_source import read_rule_events_cur
    return read_rule_events_cur(cursor, run)


def prepare_diagnostic(cursor, *, run, observation, legacy):
    if not isinstance(cursor, Mock):
        raise TypeError("离线诊断观测只接受 Mock 游标")
    from core.storage.operations.diagnostics import prepare_diagnostic_cur
    return prepare_diagnostic_cur(cursor, run=run, observation=observation, legacy=legacy)
