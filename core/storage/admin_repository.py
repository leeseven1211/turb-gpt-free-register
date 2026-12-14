"""管理后台只读仓储的兼容入口。"""
from core.storage import postgres as postgres_store, records as record_store  # noqa: F401
from core.storage.accounts.listing import (  # noqa: F401
    _ACCOUNT_FACET_CACHE,
    _ACCOUNT_FACET_CACHE_LOCK,
    _ACCOUNT_FACET_CACHE_MAX,
    _ACCOUNT_FACET_CACHE_TTL,
    clear_account_facet_cache,
    list_accounts,
)
from core.storage.accounts.listing_facets import (  # noqa: F401
    _account_list_grouped_facets_eligible,
    _account_list_grouped_facets_sql,
    _account_password_combined_facets_eligible,
    _account_password_combined_facets_sql,
    _list_account_facet_query,
)
from core.storage.accounts.listing_scope import (  # noqa: F401
    _ACCOUNT_MAIL_DETECTED,
    _account_page_sql,
    _account_password_page_result,
    _account_password_page_sql,
    _account_password_shared_page_eligible,
    _account_where,
    _attach_account_memberships,
    _read_account_memberships,
)
from core.storage.accounts.query_summary import account_query_cache_identity, account_query_count, account_query_facets  # noqa: F401
from core.storage.accounts.status_listing import list_account_statuses  # noqa: F401
from core.storage.codex.listing import (  # noqa: F401
    _CODEX_EXPORTED_SQL,
    _SUB2API_ID_SQL,
    _codex_item,
    _decode_codex_statistics,
    list_codex,
)
from core.storage.dashboard_queries import dashboard_aggregates  # noqa: F401
from core.storage.email.listing import (  # noqa: F401
    _POOL_SPECS,
    _compute_email_usage_state,
    _pool_union,
    email_pool_existing_emails,
    list_email_pool,
)
from core.storage.query_support import PageRequest, _connect, _facet_dict, _q, _revision, _text  # noqa: F401
from core.storage.registration.batch_listing import (  # noqa: F401
    _PROGRESS_BATCHES_CACHE,
    _PROGRESS_BATCHES_CACHE_LOCK,
    _PROGRESS_BATCHES_CACHE_MAX,
    _PROGRESS_BATCHES_CACHE_TTL,
    clear_progress_batches_cache,
)
from core.storage.registration.list_projection import (  # noqa: F401
    _ACCOUNT_TOTP_SETUP_PENDING,
    _JOB_CODEX_REQUIRED,
    _JOB_DISPLAY_STATUS,
    _JOB_PASSWORD_PRESENT,
    _JOB_PASSWORD_REQUIRED,
    _JOB_PLAN_CHECK_REQUIRED,
    _JOB_SETUP_COMPLETE,
    _JOB_TABLE_DATA_SQL,
    _JOB_TOTP_PRESENT,
    _JOB_TWOFA_REQUIRED,
    _PROGRESS_BIG_DATA_KEYS,
    _PROGRESS_JOB_COLUMNS,
    _PROGRESS_SUMMARY_DATA_SQL,
    _PROGRESS_SUMMARY_STAGE_COLUMNS,
    _job_where,
    _progress_data_sql,
)
from core.storage.registration.listing import _job_revision_fingerprint, list_jobs  # noqa: F401
from core.storage.registration.progress_reads import registration_log_bindings, registration_progress_history  # noqa: F401
from core.storage.accounts.query import (  # noqa: F401
    _ACCOUNT_ACCESS_TOKEN_PRESENT,
    _ACCOUNT_STATUS,
    _ACCOUNT_EMAIL_STATUS,
    _ACCOUNT_TOKEN_EXPIRED,
    _ACCOUNT_TOKEN_LIVE_FAILED,
    _ACCOUNT_TOKEN_STATE,
    _ACCOUNT_PASSWORD_PRESENT,
    _ACCOUNT_TOTP_PRESENT,
    _ACCOUNT_PLAN_VALUE,
    _filter_values,
    _promotion_table,
    _promotion_filter_values,
    _promotion_offer_values,
    _dynamic_offer_filter_values,
    _offer_legacy_values,
    _promotion_offer_predicate,
    _ACCOUNT_PROMO_KIND,
    _ACCOUNT_PROMOTION_VALUE,
    _ACCOUNT_PROMOTION_FACET_VALUE,
    _ACCOUNT_RISK_VALUE,
    _registration_driver_matches,
    _latest_account_drivers_cte_sql,
    _account_registration_driver_sql,
    _account_registration_driver_filter_sql,
    _ACCOUNT_QUOTA_VALUE,
    _account_facet_expressions,
    _offer_filter_values,
    _plus_plan_predicate,
    _account_facet_predicates,
    _selected_promotion_match,
    _promotion_dynamic_facet_sql,
    _registration_cohort_source_sql,
    compile_account_predicates as _compile_account_predicates,
)
