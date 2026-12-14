"""历史派生地址的账号绑定与 Outlook 固定收件资料。"""
from core.storage.email import address_allocations as store


def mark_registered(address: str, account_id: int, *, conn) -> int | None:
    binding = store.find_allocation(address=address, conn=conn)
    if binding is None:
        return None
    store.mark_allocation_state(int(binding['id']), 'used', account_id=int(account_id), conn=conn)
    return int(binding['id'])


def outlook_profile(parent: dict, conn) -> dict:
    return store.create_inbox_profile(
        inbox_key=f"outlook-pool:{int(parent['id'])}", connector='outlook',
        credential_ref=f"parent:outlook:{int(parent['id'])}",
        inbox_locator={'parent_id': int(parent['id']), 'email': str(parent.get('email') or '')},
        data={'evidence_rules_version': 1}, conn=conn,
    )
