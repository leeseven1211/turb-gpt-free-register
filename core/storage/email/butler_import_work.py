"""人工导入工作单元：原请求、批次所有权与槽位回执共享事务。"""
from contextlib import contextmanager
from datetime import datetime, timezone
from core.storage import records
from core.storage.email import butler_manual_imports as imports
from core.storage.email.collections import insert_many


class EmailImportWork:
    def __init__(self, connection, batch_id=None):
        self.__current = connection
        self.__batch_id = batch_id
        if batch_id:
            records.advisory_xact_lock(connection, 'butler-manual-import:' + batch_id)

    @property
    def __connection(self):
        if self.__current is None:
            raise RuntimeError('email_work_scope_closed')
        return self.__current

    def close(self):
        self.__current = None

    def batch(self):
        return imports.batch(self.__batch_id, conn=self.__connection)

    def items(self, batch_id=None):
        return imports.items(batch_id or self.__batch_id, conn=self.__connection)

    def update_batch(self, batch, changes):
        return records.patch_row(records.EMAIL_BUTLER_IMPORT_BATCHES, batch['id'], changes,
                                 conn=self.__connection)

    def patch_active_batch(self, batch, changes):
        return imports.patch_active_batch(batch, changes, conn=self.__connection)

    def request_execution(self, batch_id=None):
        return imports.request_execution(batch_id or self.__batch_id, conn=self.__connection)

    def release_owner(self, batch):
        return records.claim_row(records.EMAIL_BUTLER_IMPORT_BATCHES, batch['id'],
            changes={'worker_owner': None, 'worker_execution_id': None},
            guard="data->>'worker_execution_id' = %s",
            guard_params=(str(batch['worker_execution_id']),), conn=self.__connection)

    def previous_request(self, request_id):
        return records.get_row_by(records.EMAIL_BUTLER_IMPORT_BATCHES, 'request_id', request_id,
                                  conn=self.__connection)

    def preview(self, token):
        return records.get_row_by(records.EMAIL_BUTLER_IMPORT_PREVIEWS, 'preview_token', token,
                                  conn=self.__connection)

    def fixed_profile(self, connection):
        from core.storage.email.local_imports import _fixed_butler_profile
        return _fixed_butler_profile(self.__connection, _connection=connection)

    def create_batch(self, payload):
        row_id = records.insert_row(records.EMAIL_BUTLER_IMPORT_BATCHES, payload, conn=self.__connection)
        return records.get_row(records.EMAIL_BUTLER_IMPORT_BATCHES, row_id, conn=self.__connection)

    def insert_items(self, payloads):
        return insert_many(self.__connection, records.EMAIL_BUTLER_IMPORT_ITEMS, payloads)

    def item(self, item_id):
        return records.get_row(records.EMAIL_BUTLER_IMPORT_ITEMS, item_id, conn=self.__connection)

    def patch_item(self, item_id, changes):
        return imports.patch_item(item_id, changes, conn=self.__connection)

    def claim_item(self, item_id, execution_id):
        current = self.item(item_id)
        if current['status'] == 'imported':
            return None
        self.patch_item(item_id, {'status': 'submitting', 'error_code': None,
            'first_submitted_at': current.get('first_submitted_at') or datetime.now(timezone.utc).isoformat()})
        return {'execution_id': execution_id}

    def pool_email(self, address, *, lower=True):
        return records.get_row_by(records.EMAIL_BUTLER_POOL, 'email', address, lower=lower,
                                  conn=self.__connection)

    def save_binding(self, lease, *, profile, client_id, acquisition_id, original_ref_verified):
        from core.storage.email.butler_bindings import save_binding
        return save_binding(lease, base=profile['inbox_locator']['api_base'],
            address=str(lease['email']).strip().lower(), credential_ref=profile['credential_ref'],
            client_id=client_id, acquisition_id=acquisition_id,
            original_ref_verified=original_ref_verified, conn=self.__connection)

    def conflicts(self, addresses, *, exclude_item_id):
        return imports.conflicts(addresses, exclude_item_id=exclude_item_id, conn=self.__connection)

    def import_resource(self, candidate, *, profile, receipt, item_id):
        from core.storage.email.local_imports import import_resources
        return import_resources([candidate], source='email_butler', _fixed_profile=profile,
            _handoffs={receipt['email']: receipt}, _manual_item_id=item_id, _conn=self.__connection)


@contextmanager
def batch_scope(batch_id):
    with records.transaction() as connection:
        work = EmailImportWork(connection, batch_id)
        try:
            yield work
        finally:
            work.close()


@contextmanager
def request_scope(request_id):
    with records.transaction() as connection:
        records.advisory_xact_lock(connection, 'butler-import-request:' + request_id)
        work = EmailImportWork(connection)
        try:
            yield work
        finally:
            work.close()


@contextmanager
def receipt_scope(address):
    with records.transaction() as connection:
        records.advisory_xact_lock(connection, 'registered-account:' + address)
        work = EmailImportWork(connection)
        try:
            yield work
        finally:
            work.close()
