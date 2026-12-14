"""原租约的唯一映射与历史引用在同一事务内保存。"""
from contextlib import nullcontext
import hashlib
from core.storage import records
from core.storage.email import butler_identity_reads as identity_reads


class BindingError(RuntimeError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def _refs(row, *, verified=False):
    """每个原意图分别保存证据，不能将一个意图的释放权转给另一个。"""
    row = row or {}
    values = row.get('verified_acquisition_refs' if verified else 'acquisition_refs') or []
    result = {value for value in values if isinstance(value, str) and value}
    original = row.get('acquisition_id')
    if original and (not verified or row.get('original_ref_verified')):
        result.add(str(original))
    return result


def save_binding(lease, *, base, address, credential_ref, client_id, acquisition_id='', conn=None,
                 original_ref_verified=True):
    if isinstance(conn, LeaseBindingWork):
        return conn.save_binding(lease, base=base, address=address, credential_ref=credential_ref,
            client_id=client_id, acquisition_id=acquisition_id,
            original_ref_verified=original_ref_verified)
    key = hashlib.sha256(f'{base}:{client_id}:{lease["id"]}'.encode()).hexdigest()
    with (nullcontext(conn) if conn is not None else records.transaction()) as conn:
        if acquisition_id:
            intent_key = hashlib.sha256(f'{base}:{client_id}:{acquisition_id}'.encode()).hexdigest()
            records.advisory_xact_lock(conn, 'butler-v2-binding-intent:' + intent_key)
            conflicts = identity_reads.conflicting_bindings(base, client_id, lease['id'], acquisition_id, conn=conn)
            if conflicts:
                raise BindingError('lease_mapping_ambiguous', '原操作已经对应其他租约，不能重新绑定')
        records.advisory_xact_lock(conn, 'butler-v2-binding:' + key)
        old = records.get_row_by(records.EMAIL_BUTLER_LEASE_BINDINGS, 'binding_key', key, conn=conn)
        if old and (old['address_norm'] != address or old['service'] != lease['service']):
            raise BindingError('lease_identity_mismatch', '已有租约映射与原地址不一致')
        references, verified_references = _refs(old), _refs(old, verified=True)
        if acquisition_id:
            references.add(acquisition_id)
            if original_ref_verified:
                verified_references.add(acquisition_id)
        primary_ref = (old or {}).get('acquisition_id') or acquisition_id or ''
        payload = {'binding_key': key, 'address_norm': address, 'email': address, 'api_base': base,
                   'client_id': client_id, 'lease_id': lease['id'], 'service': lease['service'],
                   'status': lease['status'], 'expires_at': lease.get('expires_at'),
                   'provider': lease.get('provider'), 'external_ref': lease.get('external_ref'),
                   'credential_ref': credential_ref or (old or {}).get('credential_ref') or '',
                   'acquisition_id': primary_ref, 'acquisition_refs': sorted(references),
                   'verified_acquisition_refs': sorted(verified_references),
                   'original_ref_verified': (primary_ref in verified_references if primary_ref else
                                             bool(original_ref_verified or (old or {}).get('original_ref_verified')))}
        if old:
            records.patch_row(records.EMAIL_BUTLER_LEASE_BINDINGS, old['id'], payload, conn=conn)
            row_id = old['id']
        else:
            row_id = records.insert_row(records.EMAIL_BUTLER_LEASE_BINDINGS, payload, conn=conn)
        return records.get_row(records.EMAIL_BUTLER_LEASE_BINDINGS, row_id, conn=conn)



class LeaseBindingWork:
    """供存储反调租约核验时使用，避免把物理连接传入业务。"""
    def __init__(self, connection):
        self.__current = connection

    @property
    def __connection(self):
        if self.__current is None:
            raise RuntimeError('email_work_scope_closed')
        return self.__current

    def close(self):
        self.__current = None

    def address_bindings(self, base, address):
        return identity_reads.address_bindings(base, address, conn=self.__connection)

    def save_binding(self, lease, **parameters):
        return save_binding(lease, conn=self.__connection, **parameters)


def read_address_bindings(base, address, *, conn=None):
    if isinstance(conn, LeaseBindingWork):
        return conn.address_bindings(base, address)
    return identity_reads.address_bindings(base, address, conn=conn)


def acquisition_refs(row: dict | None, *, verified: bool = False) -> set[str]:
    """只读取已加载映射的操作引用，不返回连接或延迟读取能力。"""
    return _refs(row, verified=verified)
