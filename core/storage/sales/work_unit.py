"""销售事务内的有限仓储能力，业务层不持有连接或游标。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.sales import item_mutations, item_reads, inventory, products as sales_products, shops, sources
from core.storage.operations import sales_queries, store as operations
from core.storage.operations.submission import submit_operation


class SalesWork:
    def __init__(self, connection):
        self.__connection = connection

    def _connection(self):
        if self.__connection is None:
            raise RuntimeError("销售工作单元已离开事务范围")
        return self.__connection

    def _close(self):
        self.__connection = None

    @contextmanager
    def savepoint(self):
        with self._connection().transaction():
            yield

    def lock_request(self, key):
        sales_queries.lock_sales_request(self._connection(), key)

    def read_request(self, source_system, source_id):
        return sales_queries.read_sales_request(source_system, source_id, conn=self._connection())

    def active_payloads(self, task_type, source_system):
        return sales_queries.active_sales_payloads(task_type, source_system, conn=self._connection())

    def submit_sync(self, payload, *, source_id=None, trigger="manual"):
        return submit_operation(
            conn=self._connection(), task_type="sales_sync", account_id=None, email="", trigger=trigger,
            source_id=source_id, resource_family="sales_sync", data=payload, dispatch=False,
        )

    def checkpoint_execution(self, *, run_id, execution_id):
        with self._connection().cursor() as cursor:
            return operations._remote_checkpoint_fence(
                cursor, run_id, execution_id=execution_id, lease_token=None, require_lease=False,
            )

    def add_item(self, *, source_id, account_id, email, plan='', note='', restore_released=False):
        return item_mutations.add_item(
            source_id=source_id,
            account_id=account_id,
            email=email,
            plan=plan,
            note=note,
            restore_released=restore_released,
            conn=self._connection(),
        )

    def confirm_inventory(
        self,
        item_id,
        *,
        shop_id,
        product_id,
        external_inventory_id,
        sold=False,
        order_ref='',
        order_amount=None,
        currency='CNY',
        paid_at=None,
        archive=True
    ):
        return inventory.confirm_inventory(
            item_id=item_id,
            shop_id=shop_id,
            product_id=product_id,
            external_inventory_id=external_inventory_id,
            sold=sold,
            order_ref=order_ref,
            order_amount=order_amount,
            currency=currency,
            paid_at=paid_at,
            archive=archive,
            conn=self._connection(),
        )

    def delete_shop(self, shop_id):
        return shops.delete_shop(shop_id=shop_id, conn=self._connection())

    def find_inventory_items(self, shop_id, *, inventory_ids=None, fingerprints=None, order_refs=None):
        return item_reads.find_inventory_items(
            shop_id=shop_id,
            inventory_ids=inventory_ids,
            fingerprints=fingerprints,
            order_refs=order_refs,
            conn=self._connection(),
        )

    def freeze_listing(
        self,
        item_id,
        *,
        shop_id,
        product_id,
        fingerprint,
        delivery_ciphertext,
        binding=None,
        historical=False
    ):
        return inventory.freeze_listing(
            item_id=item_id,
            shop_id=shop_id,
            product_id=product_id,
            fingerprint=fingerprint,
            delivery_ciphertext=delivery_ciphertext,
            binding=binding,
            historical=historical,
            conn=self._connection(),
        )

    def get_item(self, item_id, *, private=False, for_update=False):
        return item_reads.get_item(
            item_id=item_id,
            private=private,
            for_update=for_update,
            conn=self._connection(),
        )

    def get_items(self, item_ids, *, private=False):
        return item_reads.get_items(item_ids=item_ids, private=private, conn=self._connection())

    def get_product(self, product_id):
        return sales_products.get_product(product_id=product_id, conn=self._connection())

    def get_shop(self, shop_id):
        return shops.get_shop(shop_id=shop_id, conn=self._connection())

    def get_source(self, source_id):
        return sources.get_source(source_id=source_id, conn=self._connection())

    def has_source_items(self, source_id):
        return sources.has_source_items(source_id=source_id, conn=self._connection())

    def patch_item(self, item_id, changes, *, event=''):
        return item_mutations.patch_item(
            item_id=item_id,
            changes=changes,
            event=event,
            conn=self._connection(),
        )

    def patch_shop(self, shop_id, changes):
        return shops.patch_shop(shop_id=shop_id, changes=changes, conn=self._connection())

    def reconcile_inventory_target(
        self,
        item_id,
        *,
        expected_product_id,
        expected_inventory_id,
        expected_fingerprint,
        product_id,
        external_inventory_id,
        binding
    ):
        return inventory.reconcile_inventory_target(
            item_id=item_id,
            expected_product_id=expected_product_id,
            expected_inventory_id=expected_inventory_id,
            expected_fingerprint=expected_fingerprint,
            product_id=product_id,
            external_inventory_id=external_inventory_id,
            binding=binding,
            conn=self._connection(),
        )

    def release_item(self, item_id, *, archived):
        return item_mutations.release_item(item_id=item_id, archived=archived, conn=self._connection())

    def replace_products(self, shop_id, products):
        return sales_products.replace_products(shop_id=shop_id, products=products, conn=self._connection())

    def request_run_cancel(self, run_id, *, reason='用户手动停止', expected_status=None):
        return operations.request_run_cancel(
            run_id=run_id,
            reason=reason,
            expected_status=expected_status,
            conn=self._connection(),
        )

    def retry_runtime_task(
        self,
        task_id,
        *,
        trigger='manual_retry',
        data=None,
        expected_previous_run_id=None
    ):
        return operations.retry_runtime_task(
            task_id=task_id,
            trigger=trigger,
            data=data,
            expected_previous_run_id=expected_previous_run_id,
            conn=self._connection(),
        )

    def save_shop(self, data):
        return shops.save_shop(data=data, conn=self._connection())

    def save_source(self, data):
        return sources.save_source(data=data, conn=self._connection())


@contextmanager
def sales_scope():
    with records.transaction() as connection:
        work = SalesWork(connection)
        try:
            yield work
        finally:
            work._close()
