"""账号生命周期仓储的兼容入口。"""
from __future__ import annotations

from core.storage.accounts.deactivation import (
    _deactivation_mail_precedes_restoration as _deactivation_mail_precedes_restoration,
    account_is_deactivated as account_is_deactivated,
    deactivation_mail_precedes_restoration as deactivation_mail_precedes_restoration,
    logger as logger,
    mark_account_deactivated as mark_account_deactivated,
    mark_codex_account_deactivated as mark_codex_account_deactivated,
    restore_account_after_deactivation as restore_account_after_deactivation,
    update_account_deactivation_mail as update_account_deactivation_mail,
)
from core.storage.accounts.email_change import (
    _locked_account_by_id as _locked_account_by_id,
    claim_account_email_change as claim_account_email_change,
    finish_account_email_change as finish_account_email_change,
    mark_account_email_change_running as mark_account_email_change_running,
)
from core.storage.accounts.liveness import update_account_liveness as update_account_liveness
