"""邮箱池仓储的稳定入口及历史 core.db 兼容导出。"""
from __future__ import annotations

import json as json
import logging
import time as time
from contextlib import nullcontext as nullcontext
from typing import Any as Any

from core.storage import compat_export as compat_export
from core.storage import postgres as postgres_store  # noqa: F401
from core.storage import records as record_store  # noqa: F401
from core.storage._common import _LOCK, _POOL_SOURCE_SPECS, _locked_row_by_email, _now  # noqa: F401
from core.storage.accounts.repository import account_line as _account_line  # noqa: F401
from core.storage.email.pool_domain import (  # noqa: F401
    _find_domain_email,
    claim_next_domain_email,
    delete_domain_email,
    domain_email_pool_summary,
    get_domain_email_by_email,
    list_domain_email_pool,
    release_domain_email,
    release_unconsumed_domain_email,
)
from core.storage.email.pool_icloud_claims import (  # noqa: F401
    claim_next_icloud_hide_email,
    release_icloud_hide_email,
    release_unconsumed_icloud_hide_email,
)
from core.storage.email.pool_icloud_reads import (  # noqa: F401
    _find_icloud_hide_email,
    delete_icloud_hide_email,
    get_icloud_hide_email_by_email,
    icloud_hide_email_pool_summary,
    icloud_hide_email_pool_summary_by_account,
    list_icloud_hide_email_pool,
)
from core.storage.email.pool_icloud_sync import (  # noqa: F401
    sync_icloud_hide_aliases,
)
from core.storage.email.pool_lifecycle import (  # noqa: F401
    _POOL_EXPORT_KINDS,
    _delete_pool_email,
    _pool_row_by_email,
    _pool_summary,
    _release_pool_email,
    delete_pool_emails,
)
from core.storage.email.pool_mailbox_sources import (  # noqa: F401
    claim_next_generic_api_email,
    claim_next_outlook,
    delete_generic_api_email,
    delete_outlook,
    generic_api_email_pool_summary,
    get_generic_api_email_by_email,
    get_outlook_by_email,
    import_generic_api_emails,
    import_outlook_accounts,
    list_generic_api_email_pool,
    list_outlook_pool,
    outlook_pool_summary,
    release_generic_api_email,
    release_outlook,
    release_unconsumed_generic_api_email,
    release_unconsumed_outlook,
)
from core.storage.email.pool_material import (  # noqa: F401
    _decorate_generic_api_email,
    _decorate_outlook,
    _generic_api_email_line,
    _outlook_line,
    _registered_email_line,
    email_pool_secret,
    generic_api_email_line,
    outlook_line,
    registered_email_line,
)
from core.storage.email.pool_registered_imports import (  # noqa: F401
    import_registered_email_accounts,
)

logger = logging.getLogger(__name__)
