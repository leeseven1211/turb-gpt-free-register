"""代理租约的兼容入口。"""
from core.storage.proxy.lease_correlation import (
    bind_browser_relay as bind_browser_relay,
    close_browser_relay as close_browser_relay,
    correlate as correlate,
    private_browser_relays as private_browser_relays,
)
from core.storage.proxy.lease_facets import (
    clear_filter_values_cache as clear_filter_values_cache,
    distinct_filter_values as distinct_filter_values,
)
from core.storage.proxy.lease_lifecycle import (
    ACTIVE_STATES as ACTIVE_STATES,
    PROXY_LEASES as PROXY_LEASES,
    _cleanup_expired as _cleanup_expired,
    abort as abort,
    activate as activate,
    active_rows as active_rows,
    release as release,
    reserve_pending as reserve_pending,
)
from core.storage.proxy.lease_listing import (
    LEASE_WINDOWS as LEASE_WINDOWS,
    count_leases as count_leases,
    list_page as list_page,
    list_page_with_total as list_page_with_total,
)
from core.storage.proxy.lease_reuse import (
    REUSE_LIMIT_DEFAULT as REUSE_LIMIT_DEFAULT,
    REUSE_LIMIT_MAX as REUSE_LIMIT_MAX,
    REUSE_LIMIT_MIN as REUSE_LIMIT_MIN,
    DuplicateProxyLeaseError as DuplicateProxyLeaseError,
    ProxyReuseLimitError as ProxyReuseLimitError,
    normalize_reuse_limit as normalize_reuse_limit,
    plan_check_exit_ip_count as plan_check_exit_ip_count,
)
