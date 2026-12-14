"""销售条目、店铺与持久上架命令。"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from config import sales as sales_config
from core.operations import task_gateway
from core.storage.sales.work_unit import sales_scope
from core.storage.operations import store as operations
from core.storage.runtime_config import RuntimeConfigStoreError, decrypt_private_text, encrypt_private_text

from . import jobs, matching, store
from .adapters import LiandongAdapter
from .errors import SalesError
from .sources import AccountSource

shop_adapter = LiandongAdapter
account_source = AccountSource


list_jobs = jobs.list_jobs

from .service_settings import (
    executor_id as executor_id,
    require_executor as require_executor,
    require_shop as require_shop,
    _shop_settings as _shop_settings,
    _same_shop as _same_shop,
    _product as _product,
    binding as binding,
    _same_product as _same_product,
    _source_record as _source_record,
    _source as _source,
    save_source as save_source,
    save_shop as save_shop,
    delete_shop as delete_shop,
)

from .service_items import (
    _result as _result,
    _summary as _summary,
    _missing_account as _missing_account,
    add_accounts as add_accounts,
    _status_changes as _status_changes,
    change_status as change_status,
    release_items as release_items,
)

from .service_submission import (
    _checked_adapter as _checked_adapter,
    _refresh_products as _refresh_products,
    _store_shop_error as _store_shop_error,
    check_shop as check_shop,
    _preflight as _preflight,
    _encrypt as _encrypt,
    _request_receipt as _request_receipt,
    submit_listing as submit_listing,
    _freeze_batch as _freeze_batch,
    submit_sync as submit_sync,
)

from .service_confirmation import (
    _frozen_material as _frozen_material,
    _inventory_facts as _inventory_facts,
    _confirm as _confirm,
    _record_order as _record_order,
    _record_listing_error as _record_listing_error,
    _confirm_listing as _confirm_listing,
)

from .service_listing import (
    execute_listing as execute_listing,
    _execute_pending as _execute_pending,
    _import_missing as _import_missing,
)

from .service_archive import (
    _archive_item as _archive_item,
    process_archives as process_archives,
    execute_sync as execute_sync,
)
