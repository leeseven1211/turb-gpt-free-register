"""账号生命周期仓储的兼容入口。"""
from __future__ import annotations

from core.storage.accounts.deactivation import (
    account_is_deactivated as account_is_deactivated,
    logger as logger,
    mark_account_deactivated as mark_account_deactivated,
    mark_codex_account_deactivated as mark_codex_account_deactivated,
    restore_account_after_deactivation as restore_account_after_deactivation,
)
from core.storage.accounts.email_change import (
    _locked_account_by_id as _locked_account_by_id,
    claim_account_email_change as claim_account_email_change,
    finish_account_email_change as finish_account_email_change,
    mark_account_email_change_running as mark_account_email_change_running,
)
from core.storage.accounts.liveness import update_account_liveness as update_account_liveness
