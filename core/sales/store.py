"""账号贩卖区仓储的兼容入口。"""
from core.sales.errors import SalesError as SalesError
from core.sales.item_policy import require_unreleased as require_unreleased, require_unsold as require_unsold
from core.storage.sales.db import _table as _table, init as init, reset_ready as reset_ready
from core.storage.sales.events import list_events as list_events
from core.storage.sales.inventory import (
    confirm_inventory as confirm_inventory,
    freeze_listing as freeze_listing,
    reconcile_inventory_target as reconcile_inventory_target,
)
from core.storage.sales.item_mutations import add_item as add_item, patch_item as patch_item, release_item as release_item
from core.storage.sales.item_reads import (
    find_inventory_items as find_inventory_items,
    get_item as get_item,
    get_items as get_items,
    list_archive_pending as list_archive_pending,
    list_items as list_items,
    list_listing_pending as list_listing_pending,
)
from core.storage.sales.products import (
    bound_product_ids as bound_product_ids,
    get_product as get_product,
    list_products as list_products,
    replace_products as replace_products,
)
from core.storage.sales.shops import (
    delete_shop as delete_shop,
    get_shop as get_shop,
    list_shops as list_shops,
    patch_shop as patch_shop,
    save_shop as save_shop,
)
from core.storage.sales.sources import (
    get_source as get_source,
    has_source_items as has_source_items,
    list_sources as list_sources,
    save_source as save_source,
)
