"""调用方持有邮箱行及地址锁后，集合读取删除与退租判定所需事实。"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from core.storage import postgres as pg, records as store
from core.storage.email.ownership import account_registration_confirmed, normalize_address
from core.storage.email.ownership_queries import listing_ctes


def _address(row: Mapping) -> str:
    return str(row.get('email') or '').strip().lower()


@dataclass
class DeletionSnapshot:
    """与 deletion 单邮箱判据一致；方法不再读取数据库。"""

    confirmed_addresses: set[str] = field(default_factory=set)
    confirmed_account_ids: set[int] = field(default_factory=set)
    existing_confirmed_addresses: set[str] = field(default_factory=set)
    candidate_addresses: set[str] = field(default_factory=set)
    account_addresses: set[str] = field(default_factory=set)
    account_ids: set[int] = field(default_factory=set)
    active_addresses: set[str] = field(default_factory=set)
    used_addresses: set[str] = field(default_factory=set)
    pools: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))

    def confirmed(self, row: Mapping) -> bool:
        # 池内 token 是退租安全的成功证据，但不单独构成本地删除保护。
        if str(row.get('access_token') or '').strip():
            return True
        address = _address(row)
        if not address:
            return False
        return address in self.confirmed_addresses

    def protection_reason(self, row: Mapping) -> str:
        address = _address(row)
        if address in self.candidate_addresses:
            return (
                'registration_confirmed'
                if address in self.existing_confirmed_addresses
                else 'email_account_linked'
            )
        return ''

    def active(self, row: Mapping) -> bool:
        return _address(row) in self.active_addresses

    def return_block_reason(self, row: Mapping, *, unused_inventory: bool = False) -> str:
        address = _address(row)
        if not address:
            return 'registration_result_unverified'
        if self.confirmed(row):
            return 'registration_confirmed'
        if self.active(row):
            return 'registration_active'
        if not unused_inventory or row.get('used_at') or row.get('registered_account_id'):
            return 'registration_result_unverified'
        account_id = row.get('registered_account_id')
        if (address in self.account_addresses
                or account_id is not None and int(account_id) in self.account_ids
                or address in self.used_addresses):
            return 'registration_result_unverified'
        matches = self.pools.get(address, ())
        if len(matches) != 1 or any(
                pool['status'] not in {'available', 'tombstone'}
                or pool['used_at'] or pool['registered_account_id'] for pool in matches):
            return 'registration_result_unverified'
        return ''


def _account_confirmed(row: Mapping) -> bool:
    return account_registration_confirmed({
        **row['data'], 'account_has_access_token': row['account_has_access_token'],
    })


def load_snapshot(targets: Sequence[Mapping], *, conn) -> DeletionSnapshot:
    """只使用传入连接集合读取；不初始化表、不加锁、不提交事务。"""
    snapshot = DeletionSnapshot()
    if not targets:
        return snapshot
    addresses = sorted({_address(row) for row in targets})
    with conn.cursor() as cur:
        cur.execute(f"""SELECT id,lower(email) AS address,
            lower(btrim(split_part(split_part(COALESCE(data->>'original_email_line',''),'----',1),'====',1))) AS original_address,
            data,account_has_access_token
            FROM {pg.qualified(store.ACCOUNTS.name)}
            WHERE lower(btrim(coalesce(email,'')))=ANY(%s)
               OR lower(btrim(split_part(split_part(coalesce(data->>'original_email_line',''),'----',1),'====',1)))=ANY(%s)""",
            (addresses, addresses))
        for row in cur.fetchall():
            identities = {normalize_address(row['address']), normalize_address(row['original_address'])} - {''}
            snapshot.account_addresses.update(identities)
            snapshot.account_ids.add(int(row['id']))
            snapshot.candidate_addresses.update(identities & set(addresses))
            if _account_confirmed(row):
                snapshot.confirmed_addresses.update(identities)
                snapshot.existing_confirmed_addresses.update(identities)
                snapshot.confirmed_account_ids.add(int(row['id']))
        ctes = listing_ctes(conn)
        cur.execute(f"{ctes} SELECT address FROM address_history WHERE address=ANY(%s)", (addresses,))
        snapshot.confirmed_addresses.update(row['address'] for row in cur.fetchall())

        histories = (
            (store.LOCAL_EMAIL_CLAIMS, 'lower(address_norm)', 'FALSE', ()),
            (store.REGISTRATION_BATCH_EMAIL_CLAIMS, 'lower(email)', 'FALSE', ()),
            (store.JOBS, 'lower(email)',
             "status IN ('pending','queued','running','stopping','cancelling')", ()),
            (store.EMAIL_USAGE_REPORTS, 'lower(address_norm)', 'FALSE', ()),
            (store.EMAIL_OTP_REQUESTS, 'lower(address_key)',
             "state='active' AND lease_expires_at>%s", (store._now(),)),
            (store.EMAIL_ADDRESS_ALLOCATIONS, 'lower(address_norm)', 'FALSE', ()),
            (store.EMAIL_BUTLER_CLAIM_INTENTS,
             "lower(COALESCE(NULLIF(address_norm,''),data->'mailbox'->>'email',''))", 'FALSE', ()),
        )
        statements, parameters = [], []
        for table, address, active, active_params in histories:
            statements.append(f"""SELECT {address} AS address,{active} AS active
                FROM {pg.qualified(table.name)} WHERE {address}=ANY(%s)""")
            parameters.extend((*active_params, addresses))
        cur.execute(' UNION ALL '.join(statements), parameters)
        for row in cur.fetchall():
            snapshot.used_addresses.add(row['address'])
            if row['active']:
                snapshot.active_addresses.add(row['address'])

        optional = {name: pg.qualified(name) for name in (
            'registration_attempts', 'registration_events', 'registration_runs')}
        cur.execute("""SELECT name,to_regclass(name) IS NOT NULL AS present
            FROM unnest(%s::text[]) AS names(name)""", (list(optional.values()),))
        present = {row['name'] for row in cur.fetchall() if row['present']}
        if optional['registration_attempts'] in present:
            active = (f"""EXISTS (SELECT 1 FROM {optional['registration_runs']} r
                WHERE r.attempt_id=a.id AND r.status IN ('queued','running'))"""
                if optional['registration_runs'] in present else 'FALSE')
            cur.execute(f"""SELECT lower(btrim(a.email)) AS address,
                lower(btrim(a.email_snapshot)) AS snapshot_address,{active} AS active
                FROM {optional['registration_attempts']} a
                WHERE lower(btrim(a.email))=ANY(%s) OR lower(btrim(a.email_snapshot))=ANY(%s)""",
                (addresses, addresses))
            for row in cur.fetchall():
                address = normalize_address(row['address'])
                snapshot_address = normalize_address(row['snapshot_address'])
                identities = {address, snapshot_address} - {''}
                snapshot.used_addresses.update(identities)
                if row['active']:
                    snapshot.active_addresses.update(identities)

        from core.storage.email.local_inventory import TABLES
        statements = [f"""SELECT lower(email) AS address,status,used_at,registered_account_id
            FROM {pg.qualified(table.name)} WHERE lower(email)=ANY(%s)"""
            for table in TABLES.values()]
        cur.execute(' UNION ALL '.join(statements), tuple(addresses for _ in statements))
        for row in cur.fetchall():
            snapshot.pools[row['address']].append(dict(row))
    return snapshot
