"""已注册账号仓储兼容入口。"""
from core.storage.accounts.codex_writes import (  # noqa: F401
    update_account_codex_operation_state,
    update_account_codex_status,
)
from core.storage.accounts.credential_writes import (  # noqa: F401
    _account_extra,
    _mutate_account_extra,
    clear_account_totp_pending,
    mark_account_totp_disabled_for_rotation,
    stage_account_totp_secret,
    update_account_email_verification_checkpoint,
    update_account_login_password,
    update_account_password_capability,
    update_account_roxy_profile as _update_account_roxy_profile,
    update_account_roxy_profile_window_name as _update_account_roxy_profile_window_name,
    update_account_totp_secret,
    update_account_twofa_status,
)
from core.storage.accounts.plan_writes import (  # noqa: F401
    update_account_plan_check,
)
from core.storage.accounts.projection import (  # noqa: F401
    _account_line,
    _account_matches_plan_filter,
    _account_password,
    _decorate_account,
    account_line,
    account_password,
    decorate_account,
)
from core.storage.accounts.record_mutations import (  # noqa: F401
    archive_account,
    archive_accounts,
    delete_account,
    delete_accounts,
    set_accounts_email_invalid,
    update_account_note,
    update_accounts_note,
)
from core.storage.accounts.record_reads import (  # noqa: F401
    _account_matches_query,
    _filtered_decorated_accounts,
    _parse_iso_dt,
    count_accounts,
    get_account,
    get_account_by_email,
    get_account_chatgpt_session,
    list_account_plan_check_statuses,
    list_accounts,
    list_accounts_page,
)
from core.storage.accounts.registration_proxy_backfill import (  # noqa: F401
    RegistrationProxyBackfillPage,
    _backfill_account_registration_proxy_context,
    backfill_account_registration_proxy_context,
    backfill_account_registration_proxy_context_page,
)
from core.storage.accounts.registration_writes import (  # noqa: F401
    insert_account,
    update_account_registration_proxy,
)
from core.storage.accounts.token_writes import (  # noqa: F401
    sync_account_token_metadata,
    update_account_session,
    update_account_token_metadata,
)


def update_account_roxy_profile(email: str, profile_id: str, *, retained: bool = True) -> bool:
    """沿原仓储入口的元数据变更函数保存浏览器绑定。"""
    return _update_account_roxy_profile(
        email, profile_id, retained=retained, mutate_extra=_mutate_account_extra,
    )


def update_account_roxy_profile_window_name(email: str, window_name: str) -> bool:
    """沿原仓储入口保存窗口名称，复用当前元数据变更依赖。"""
    return _update_account_roxy_profile_window_name(
        email, window_name, mutate_extra=_mutate_account_extra,
    )
