"""邮箱收尾的隔离 PostgreSQL 建数、维护快照与独立断言。"""
from psycopg.rows import dict_row
from core.storage import postgres, records, registration
from core.storage.email import inbox_cutover
from core.storage.maintenance import butler_source, butler_read_bindings
from tests.storage_support.isolation import require_isolated


def maintenance_snapshot():
    schema = require_isolated()
    records.init()
    registration.init()
    account = records.insert_row(records.ACCOUNTS, {'email': 'current@fixture.test',
        'original_email_line': 'prior@fixture.test----fixture', 'access_token': 'fixture'})
    records.insert_row(records.OUTLOOK_POOL, {'email': 'pool@fixture.test', 'status': 'available'})
    profile = records.insert_row(records.EMAIL_INBOX_PROFILES, {'inbox_key': 'fixture-maintenance',
        'connector': 'forward_imap', 'revision': 1, 'credential_ref': 'fixture-reference', 'state': 'active'})
    records.insert_row(records.ICLOUD_HIDE_POOL, {'email': 'parent@fixture.test', 'status': 'available',
        'derivation_policy': {'inbox_profile_id': profile}})
    from core.storage import runtime_config_schema
    from cryptography.fernet import Fernet
    cipher_key = Fernet.generate_key()
    cipher = Fernet(cipher_key)
    cfg = {'TURB_CONFIG_ENCRYPTION_KEY': cipher_key.decode()}
    with postgres.connect() as conn:
        runtime_config_schema.ensure_tables(conn)
        with conn.cursor() as cur:
            for key, value in {'EMAIL_BUTLER_API_BASE': 'https://fixture.test/v1',
                    'EMAIL_BUTLER_API_KEY': 'fixture-api-key'}.items():
                cur.execute(f'INSERT INTO {postgres.qualified("runtime_config_values")} '
                    '(key,value_encrypted,updated_revision) VALUES (%s,%s,1)',
                    (key, cipher.encrypt(value.encode()).decode()))
    with postgres.connect(row_factory=dict_row) as conn:
        conn.execute('SET TRANSACTION READ ONLY')
        facts = butler_source.collect(conn, schema)
        credentials = butler_source.connection_values(conn, cfg, schema)
        profiles, references, tombstones = butler_read_bindings.collect_sources(conn, schema)
    return {'facts': facts, 'profiles': profiles, 'references': references,
        'tombstones': tombstones, 'account': account, 'profile': profile, 'credentials': credentials}


def cutover_roundtrip():
    require_isolated()
    records.init()
    policies = [{}, {'derivation_policy': None}, {'derivation_policy': {}},
        {'derivation_policy': {'enabled': False}}]
    keys = [records.insert_row(records.ICLOUD_HIDE_POOL, {'email': f'parent{index}@fixture.test',
        'status': 'available', **policy}) for index, policy in enumerate(policies)]
    before = [{name: value for name, value in records.get_row(records.ICLOUD_HIDE_POOL, key).items() if name == 'derivation_policy'} for key in keys]
    plan = inbox_cutover.plan_cutover(api_base='https://fixture.test/v1',
        mailbox_email='final@fixture.test', credential_ref='EMAIL_DERIVATION_BUTLER_SECRET_FIXTURE',
        include_unpinned_parents=True)
    receipt = inbox_cutover.apply_cutover(plan)
    changed = [records.get_row(records.ICLOUD_HIDE_POOL, key) for key in keys]
    restored = inbox_cutover.rollback_cutover(receipt)
    repeated = inbox_cutover.rollback_cutover(receipt)
    after = [{name: value for name, value in records.get_row(records.ICLOUD_HIDE_POOL, key).items() if name == 'derivation_policy'} for key in keys]
    return before, after, changed, receipt, restored, repeated


def inventory_expiries():
    require_isolated()
    from time import time
    from core.storage.email import local_inventory
    records.init()
    for index, epoch in enumerate(('invalid', '0', '-1', '253402300799.9999999')):
        records.insert_row(records.OUTLOOK_POOL, {'email': f'invalid{index}@fixture.test',
            'status': 'available', 'expires_at_epoch': epoch})
    invalid = local_inventory.summary('outlook', include_next_expiry=True)['next_expiry_epoch']
    future = time() + 3600
    records.insert_row(records.OUTLOOK_POOL, {'email': 'future@fixture.test',
        'status': 'available', 'expires_at_epoch': str(future)})
    valid = local_inventory.summary('outlook', include_next_expiry=True)['next_expiry_epoch']
    return invalid, valid, future


def safe_pool_listing():
    require_isolated()
    from core.storage.email import listing
    from core.storage.query_support import PageRequest
    records.init()
    records.insert_row(records.OUTLOOK_POOL, {'email': 'safe@fixture.test', 'status': 'available',
        'password': 'fixture', 'client_id': '  ', 'refresh_token': 'fixture',
        'code_url': 'https://fixture.test/code', 'note': 'keep-visible',
        'inbox_locator': {'server': 'fixture'}, 'butler_handoff': {'state': 'issued'}})
    return listing.list_email_pool(PageRequest(filters={'source': 'outlook'}))
