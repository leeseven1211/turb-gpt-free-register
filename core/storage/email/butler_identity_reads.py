"""恢复固定邮箱归属所需的集合查询，保留历史排序。"""
from core.storage import records


def latest_hme_parent_allocation(address):
    return records.list_rows(records.EMAIL_ADDRESS_ALLOCATIONS,
        where="source = %s AND LOWER(parent_address) = %s", params=("icloud_hide", address),
        order_by="id DESC", limit=1)


def hme_routes(addresses):
    if not addresses:
        return []
    return records.list_rows(records.EMAIL_ADDRESS_ALLOCATIONS,
        where="source = %s AND (address_norm = ANY(%s) OR LOWER(parent_address) = ANY(%s))",
        params=("icloud_hide", addresses, addresses), order_by="id DESC")


def hme_parent_inventory(addresses):
    if not addresses:
        return []
    return records.list_rows(records.ICLOUD_HIDE_POOL,
        where="LOWER(email) = ANY(%s)", params=(addresses,))


def butler_inventory(addresses):
    if not addresses:
        return []
    return records.list_rows(records.EMAIL_BUTLER_POOL,
        where="LOWER(email) = ANY(%s)", params=(addresses,))


def latest_claimed_intent(address):
    return records.list_rows(records.EMAIL_BUTLER_CLAIM_INTENTS,
        where="address_norm = %s AND status = %s", params=(address, "claimed"), order_by="id DESC", limit=1)


def address_bindings(base, address, *, conn=None):
    return records.list_rows(records.EMAIL_BUTLER_LEASE_BINDINGS,
        where='api_base = %s AND address_norm = %s AND service = %s',
        params=(base, address, 'openai'), order_by='id DESC', conn=conn)


def conflicting_bindings(base, client_id, lease_id, acquisition_id, *, conn):
    return records.list_rows(records.EMAIL_BUTLER_LEASE_BINDINGS,
        where="api_base = %s AND client_id = %s AND service = %s AND lease_id <> %s "
              "AND (acquisition_id = %s OR COALESCE(data->'acquisition_refs', '[]'::jsonb) ? %s)",
        params=(base, client_id, 'openai', lease_id, acquisition_id, acquisition_id), conn=conn)


def fixed_profile(profile_id):
    return records.get_row(records.EMAIL_INBOX_PROFILES, int(profile_id)) if profile_id else None


def local_butler_email(address):
    return records.get_row_by(records.EMAIL_BUTLER_POOL, 'email', address, lower=True)


def local_claim(address):
    return records.get_row_by(records.LOCAL_EMAIL_CLAIMS, 'address_norm', address, lower=True)


def account_exists(address, *, conn=None):
    return records.get_row_by(records.ACCOUNTS, 'email', address, lower=True, conn=conn)
