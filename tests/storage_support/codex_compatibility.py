"""Codex 历史兼容入口的固定测试动作；调用时解析原模块以保留替换。"""
from core import db
from tests.storage_support.isolation import require_isolated


def archive_codex(*args, **kwargs):
    require_isolated()
    return db.archive_codex(*args, **kwargs)


def codex_accounts_summary(*args, **kwargs):
    require_isolated()
    return db.codex_accounts_summary(*args, **kwargs)


def delete_codex_credential(*args, **kwargs):
    require_isolated()
    return db.delete_codex_credential(*args, **kwargs)


def get_account(*args, **kwargs):
    require_isolated()
    return db.get_account(*args, **kwargs)


def legacy_codex_directory():
    require_isolated()
    return db._CODEX_DIR


def legacy_codex_export_state():
    require_isolated()
    return db._CODEX_EXPORT_STATE


def list_codex_accounts(*args, **kwargs):
    require_isolated()
    return db.list_codex_accounts(*args, **kwargs)


def mark_codex_exported(*args, **kwargs):
    require_isolated()
    return db.mark_codex_exported(*args, **kwargs)


def mark_codex_oauth_refresh(*args, **kwargs):
    require_isolated()
    return db.mark_codex_oauth_refresh(*args, **kwargs)


def mark_codex_sub2_sync_error(*args, **kwargs):
    require_isolated()
    return db.mark_codex_sub2_sync_error(*args, **kwargs)


def mark_codex_sub2_uploaded(*args, **kwargs):
    require_isolated()
    return db.mark_codex_sub2_uploaded(*args, **kwargs)


def read_codex_credential(*args, **kwargs):
    require_isolated()
    return db.read_codex_credential(*args, **kwargs)


def reset_codex_exported(*args, **kwargs):
    require_isolated()
    return db.reset_codex_exported(*args, **kwargs)


def save_codex_credential_record(*args, **kwargs):
    require_isolated()
    return db.save_codex_credential_record(*args, **kwargs)


def update_account_liveness(*args, **kwargs):
    require_isolated()
    return db.update_account_liveness(*args, **kwargs)


def write_codex_credential(*args, **kwargs):
    require_isolated()
    return db.write_codex_credential(*args, **kwargs)

def public_codex_row(row):
    return db._codex_public_row(row)


def scrub_persisted_state(value):
    from core.storage.operations.store import _scrub
    return _scrub(value)


def insufficient_privilege(message):
    from psycopg.errors import InsufficientPrivilege
    return InsufficientPrivilege(message)
