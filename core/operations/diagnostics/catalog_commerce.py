"""销售任务的静态诊断目录。"""

LEGACY_GROUPS = (
    ("configuration", "identified", """
        sales_browser_unsupported sales_executor_disabled sales_invalid_base_url sales_invalid_env_reference
        sales_invalid_sync_interval sales_platform_unsupported shop_auth_missing shop_url_invalid source_auth_missing
        source_kind_invalid source_local_identity_invalid source_url_invalid
    """),
    ("authentication", "identified", """
        shop_auth_invalid source_auth_invalid shop_executor_mismatch shop_identity_mismatch
        sales_browser_permission_denied sales_browser_token_missing sales_browser_multiple_accounts
    """),
    ("resource", "identified", """
        product_not_found sales_product_not_found sales_product_unavailable sales_shop_not_found sales_source_disabled
        sales_source_not_found shop_not_found source_account_not_found source_not_found
    """),
    ("transport", "identified", """
        shop_timeout source_timeout
    """),
    ("transport", "coarse", """
        shop_network_error source_network_error
    """),
    ("account_state", "identified", """
        historical_listing_invalid_status sales_shop_archived sold_listing_immutable sold_status_immutable
        sales_item_released sales_release_sold sales_readd_requires_reconciliation
    """),
    ("remote_service", "identified", """
        shop_import_rejected shop_protocol_error shop_response_incomplete shop_response_invalid source_protocol_error
        source_response_incomplete source_response_invalid
    """),
    ("remote_service", "coarse", """
        shop_http_error source_http_error
    """),
    ("workflow", "identified", """
        external_inventory_conflict external_inventory_immutable historical_listing_already_bound
        invalid_listing_binding invalid_source_id invalid_status listing_binding_immutable
        listing_fingerprint_conflict listing_intent_active listing_intent_changed listing_intent_missing
        listing_inventory_conflict listing_inventory_unconfirmed listing_material_changed
        listing_material_email_mismatch listing_material_immutable listing_material_incomplete
        listing_material_unavailable listing_order_conflict listing_state_conflict listing_target_changed
        listing_target_immutable listing_target_unbound order_ref_conflict product_shop_mismatch sales_invalid_body
        sales_invalid_field sales_invalid_ids sales_invalid_price sales_invalid_query sales_invalid_request_key
        sales_invalid_sold_at sales_invalid_source_id sales_invalid_status sales_request_conflict
        sales_task_action_invalid shop_config_busy shop_configuration_changed sales_release_busy
        sales_release_inventory_present shop_delete_busy source_archive_unconfirmed source_configuration_changed
        source_identity_immutable source_match_ambiguous source_match_not_found source_match_unavailable
        sales_browser_tab_missing
    """),
    ("workflow", "coarse", """
        source_archive_failed sales_task_retry_failed
    """),
    ("local_runtime", "identified", """
        listing_decryption_failed listing_encryption_unavailable sales_scheduler_storage_failed
        sales_task_submission_failed sales_browser_unavailable sales_browser_timeout sales_browser_response_invalid
    """),
)

COMPONENTS = ("sales_shop", "sales_source")
OPERATIONS = (
    'sales_preflight',
    'sales_shop_verify',
    'sales_product_query',
    'sales_orders_query',
    'sales_inventory_import',
    'sales_inventory_readback',
    'sales_history_read',
    'sales_history_save',
    'sales_listing_save',
    'sales_source_read',
    'sales_source_archive',
)
REASON_DEFINITIONS = ()
REASON_ALIASES = {}
PROVIDER_ALIASES = {}
