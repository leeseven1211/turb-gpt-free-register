# -*- coding: utf-8 -*-
"""销售 PostgreSQL 仓储的隔离测试。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import patch

from core.storage import records
from tests.support_pg import PostgresTestCase
from tests.sales.test_sales_service import FakeSource

from core.sales import service, store
try:
    from core.sales.errors import SalesError
except ModuleNotFoundError:
    from core.sales.store import SalesError


class SalesStoreTests(PostgresTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        store.reset_ready()
        store.init()

    def setUp(self) -> None:
        super().setUp()
        store.reset_ready()
        store.init()
        store.save_source({"id": "oracle", "name": "Oracle", "kind": "remote"})

    def test_source_account_identity_allows_same_account_id_across_sources_and_is_idempotent(self):
        first = store.add_item(source_id="local", account_id=7, email="local@example.test")
        other = store.add_item(source_id="oracle", account_id=7, email="remote@example.test")

        self.assertNotEqual(first["id"], other["id"])
        same = store.add_item(source_id="local", account_id=7, email="local@example.test")
        self.assertEqual(first["id"], same["id"])
        self.assertEqual(2, store.list_items()["total"])

    def test_private_material_is_not_in_public_projection(self):
        item = store.add_item(
            source_id="local",
            account_id=8,
            email="private@example.test",
        )
        shop = store.save_shop({"name": "私有材料店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "private-goods", "name": "私有商品"}],
        )[0]
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="fingerprint-a",
            delivery_ciphertext="ciphertext-a",
        )

        public = store.get_item(item["id"])
        private = store.get_item(item["id"], private=True)
        self.assertNotIn("fingerprint", public)
        self.assertNotIn("delivery_ciphertext", public)
        self.assertEqual("fingerprint-a", private["fingerprint"])
        self.assertEqual("ciphertext-a", private["delivery_ciphertext"])

    def test_fingerprint_is_globally_unique_even_for_different_shops(self):
        first = store.add_item(source_id="local", account_id=9, email="a@example.test")
        second = store.add_item(source_id="oracle", account_id=9, email="b@example.test")
        shop = store.save_shop({"name": "冲突测试店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "conflict-goods", "name": "冲突商品"}],
        )[0]
        store.freeze_listing(
            first["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="same-material",
            delivery_ciphertext="ciphertext-a",
        )

        with self.assertRaises(SalesError) as raised:
            store.freeze_listing(
                second["id"],
                shop_id=shop["id"],
                product_id=product["id"],
                fingerprint="same-material",
                delivery_ciphertext="ciphertext-b",
            )
        self.assertEqual("listing_fingerprint_conflict", raised.exception.code)

    def test_shop_product_snapshot_and_external_inventory_are_scoped_to_shop(self):
        shop = store.save_shop({"name": "小铺", "external_shop_id": "merchant-1"})
        products = store.replace_products(
            shop["id"],
            [
                {
                    "external_product_id": "goods-1",
                    "goods_key": "key-1",
                    "name": "商品一",
                    "status": "active",
                    "price": 20,
                },
                {
                    "external_product_id": "goods-2",
                    "goods_key": "key-2",
                    "name": "商品二",
                    "price": Decimal("30.50"),
                },
            ],
        )
        self.assertEqual(2, len(products))
        self.assertEqual(2, len(store.list_products(shop["id"])))
        replacement = store.replace_products(
            shop["id"],
            [{"external_product_id": "goods-1", "goods_key": "key-1", "name": "商品一改名", "price": 20}],
        )
        self.assertEqual(2, len(replacement))
        statuses = {row["external_product_id"]: row["status"] for row in store.list_products(shop["id"])}
        self.assertEqual("unavailable", statuses["goods-2"])

        item = store.add_item(source_id="local", account_id=10, email="inventory@example.test")
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=products[0]["id"],
            fingerprint="inventory-material",
            delivery_ciphertext="ciphertext",
        )
        confirmed = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=products[0]["id"],
            external_inventory_id="inventory-1",
        )
        self.assertEqual("listed", confirmed["status"])
        self.assertEqual("inventory-1", confirmed["external_inventory_id"])
        self.assertEqual(20.0, store.get_item(item["id"])["product_price"])

    def test_bound_product_ids_uses_only_current_shop_item_bindings(self):
        shop = store.save_shop({"name": "受管商品店铺"})
        first, archived, unbound = store.replace_products(
            shop["id"],
            [
                {"external_product_id": "bound-goods", "name": "已绑定商品"},
                {"external_product_id": "archived-goods", "name": "来源已归档商品"},
                {"external_product_id": "unbound-goods", "name": "仅缓存目录商品"},
            ],
        )
        other_shop = store.save_shop({"name": "另一受管店铺"})
        other_product = store.replace_products(
            other_shop["id"],
            [{"external_product_id": "bound-goods", "name": "另一店铺商品"}],
        )[0]
        self.assertEqual(set(), store.bound_product_ids(shop["id"]))

        for account_id, source_id, target_shop, product in (
            (21, "local", shop, first),
            (22, "local", shop, first),
            (23, "oracle", shop, archived),
            (24, "local", other_shop, other_product),
        ):
            item = store.add_item(
                source_id=source_id, account_id=account_id,
                email=f"bound-{account_id}@example.test",
            )
            store.freeze_listing(
                item["id"], shop_id=target_shop["id"], product_id=product["id"],
                fingerprint=f"bound-material-{account_id}", delivery_ciphertext="ciphertext",
            )
            if product["id"] == archived["id"]:
                store.patch_item(item["id"], {"archived": True})

        item = store.add_item(source_id="local", account_id=25, email="unbound@example.test")
        store.patch_item(item["id"], {"shop_id": shop["id"]})
        with records.transaction() as conn:
            self.assertEqual(
                {first["id"], archived["id"]}, store.bound_product_ids(shop["id"], conn=conn),
            )
        self.assertEqual({other_product["id"]}, store.bound_product_ids(other_shop["id"]))
        self.assertNotIn(unbound["id"], store.bound_product_ids(shop["id"]))

    def test_delete_empty_shop_hard_deletes_products(self):
        shop = store.save_shop({"name": "空店铺"})
        product = store.replace_products(
            shop["id"], [{"external_product_id": "delete-goods", "name": "待删除商品"}],
        )[0]

        with patch.object(service, "executor_id", return_value="local"):
            result = service.delete_shop(shop["id"])

        self.assertEqual(
            {"shop_id": shop["id"], "deleted": True, "archived": False},
            result,
        )
        self.assertIsNone(store.get_shop(shop["id"]))
        self.assertIsNone(store.get_product(product["id"]))
        self.assertNotIn(shop["id"], [row["id"] for row in store.list_shops()])

    def test_delete_shop_with_history_archives_shop_and_preserves_sales_history(self):
        shop = store.save_shop({"name": "历史店铺"})
        product = store.replace_products(
            shop["id"], [{"external_product_id": "history-goods", "name": "历史商品", "price": 39.5}],
        )[0]
        item = store.add_item(source_id="local", account_id=501, email="history-delete@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="history-delete-material", delivery_ciphertext="ciphertext",
        )
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="history-delete-inventory", sold=True,
            order_ref="history-delete-order", order_amount=39.5,
            paid_at="2026-11-30T10:00:00+00:00",
        )

        with patch.object(service, "executor_id", return_value="local"):
            result = service.delete_shop(shop["id"])
            repeated = service.delete_shop(shop["id"])

        self.assertEqual(
            {"shop_id": shop["id"], "deleted": False, "archived": True},
            result,
        )
        self.assertEqual(result, repeated)
        archived_shop = store.get_shop(shop["id"])
        self.assertFalse(archived_shop["enabled"])
        self.assertIsNotNone(archived_shop["archived_at"])
        self.assertEqual([], [row["id"] for row in store.list_shops()])
        self.assertEqual(product["id"], store.get_product(product["id"])["id"])
        saved_item = store.get_item(item["id"])
        self.assertEqual(shop["id"], saved_item["shop_id"])
        self.assertEqual(product["id"], saved_item["product_id"])
        self.assertEqual(39.5, saved_item["order_amount"])
        self.assertEqual("history-delete-order", saved_item["order_ref"])

    def test_legacy_archive_recovery_is_cancelled_after_shop_archived(self):
        shop = store.save_shop({"name": "归档恢复店铺", "owner_id": "local"})
        product = store.replace_products(
            shop["id"], [{"external_product_id": "archive-recovery-goods", "name": "归档恢复商品"}],
        )[0]
        item = store.add_item(source_id="oracle", account_id=502, email="archive-recovery@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="archive-recovery-material", delivery_ciphertext="ciphertext",
        )
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="archive-recovery-inventory",
        )

        store.patch_item(item["id"], {"archive_pending": True}, event="legacy_pending")
        source = FakeSource({
            "id": 502, "email": "archive-recovery@example.test", "archived": False,
            "delivery_line": "archive-recovery@example.test----password----2FA",
        })
        with patch.object(service, "executor_id", return_value="local"), \
                patch.object(service, "account_source", return_value=source):
            service.delete_shop(shop["id"])
            result = service.process_archives()

        self.assertEqual(0, result["archived_count"])
        self.assertEqual(1, result["cancelled_count"])
        self.assertEqual([], source.archive_calls)
        self.assertFalse(store.get_item(item["id"])["archived"])
        self.assertFalse(store.get_item(item["id"])["archive_pending"])
        self.assertEqual("archive_cancelled", store.list_events(item["id"])[-1]["event"])

    def test_delete_shop_rejects_active_task_under_shop_lock(self):
        shop = store.save_shop({"name": "任务中的店铺", "owner_id": "local"})
        with patch.object(service, "executor_id", return_value="local"), \
                patch.object(service.task_gateway, "notify_dispatch"):
            service.submit_sync(shop["id"], request_key="delete-busy")
            with records.transaction() as conn, conn.cursor() as cur:
                cur.execute(
                    f"UPDATE {store._table('operation_runs')} SET status='stopping' "
                    "WHERE task_id=(SELECT id FROM "
                    f"{store._table('operation_tasks')} WHERE task_type=%s ORDER BY id DESC LIMIT 1)",
                    ("sales_sync",),
                )
            with self.assertRaises(SalesError) as raised:
                service.delete_shop(shop["id"])

        self.assertEqual("shop_delete_busy", raised.exception.code)
        self.assertEqual(409, raised.exception.status)
        self.assertIsNotNone(store.get_shop(shop["id"]))

    def test_freeze_sets_pending_and_confirmation_does_not_create_archive_intent(self):
        shop = store.save_shop({"name": "小铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "goods-1", "goods_key": "key-1", "name": "商品一"}],
        )[0]
        item = store.add_item(source_id="local", account_id=11, email="pending@example.test")
        frozen = store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="pending-material",
            delivery_ciphertext="ciphertext",
        )
        self.assertEqual("pending", frozen["sync_status"])
        self.assertEqual([], store.list_archive_pending())
        listed = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            external_inventory_id="inventory-pending",
        )
        self.assertFalse(listed["archive_pending"])
        self.assertEqual([], store.list_archive_pending())

    def test_confirm_sold_cannot_be_downgraded_by_old_snapshot(self):
        shop = store.save_shop({"name": "小铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "goods-1", "goods_key": "key-1", "name": "商品一"}],
        )[0]
        item = store.add_item(source_id="local", account_id=12, email="sold@example.test")
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="sold-material",
            delivery_ciphertext="ciphertext",
        )
        sold = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            external_inventory_id="inventory-sold",
            sold=True,
            order_ref="order-1",
            order_amount=20,
            paid_at="2026-11-27T10:00:00+00:00",
        )
        self.assertEqual("sold", sold["status"])
        old_snapshot = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            external_inventory_id="inventory-sold",
            sold=False,
        )
        self.assertEqual("sold", old_snapshot["status"])

    def test_two_sources_with_same_account_id_can_be_created_concurrently(self):
        def add(source_id: str):
            return store.add_item(
                source_id=source_id,
                account_id=99,
                email=f"{source_id}@example.test",
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(add, ("local", "oracle")))
        self.assertEqual(2, len({row["id"] for row in results}))
        self.assertEqual(
            {"local", "oracle"},
            {row["source_id"] for row in store.get_items([row["id"] for row in results])},
        )

    def test_pending_queries_are_owner_scoped_and_inventory_lookup_is_private(self):
        shop = store.save_shop({"name": "恢复店铺", "owner_id": "oracle"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "recover-goods", "name": "恢复商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=100, email="recover@example.test")
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="recover-material",
            delivery_ciphertext="recover-ciphertext",
        )
        self.assertEqual([], store.list_listing_pending(owner_id="local"))
        pending = store.list_listing_pending(owner_id="oracle")
        self.assertEqual([item["id"]], [row["id"] for row in pending])
        found = store.find_inventory_items(
            shop["id"],
            fingerprints=["recover-material"],
        )
        self.assertEqual("recover-ciphertext", found[0]["delivery_ciphertext"])
        self.assertEqual("recover-material", found[0]["fingerprint"])

    def test_status_counts_follow_non_status_filters(self):
        first = store.add_item(source_id="local", account_id=101, email="one@example.test")
        second = store.add_item(source_id="local", account_id=102, email="two@example.test")
        store.patch_item(first["id"], {"status": "listed"})
        result = store.list_items(source_id="local", status="listed")
        self.assertEqual(1, result["total"])
        self.assertEqual({"all": 2, "for_sale": 1, "listed": 1, "sold": 0}, result["counts"])

    def test_freeze_retry_preserves_original_target_and_delivery_material(self):
        shop = store.save_shop({"name": "重试店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "retry-goods", "name": "重试商品"}],
        )[0]
        other_shop = store.save_shop({"name": "另一店铺"})
        other_product = store.replace_products(
            other_shop["id"],
            [{"external_product_id": "other-goods", "name": "另一商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=103, email="retry@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="retry-original", delivery_ciphertext="cipher-original",
        )
        retried = store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="retry-original", delivery_ciphertext="cipher-new",
        )
        private = store.get_item(item["id"], private=True)
        self.assertEqual("retry-original", private["fingerprint"])
        self.assertEqual("cipher-original", private["delivery_ciphertext"])
        self.assertEqual("pending", retried["sync_status"])
        with self.assertRaises(SalesError) as raised:
            store.freeze_listing(
                item["id"], shop_id=other_shop["id"], product_id=other_product["id"],
                fingerprint="retry-original", delivery_ciphertext="cipher-original",
            )
        self.assertEqual("listing_target_immutable", raised.exception.code)

    def test_confirm_retry_preserves_external_and_order_facts(self):
        shop = store.save_shop({"name": "回读店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "readback-goods", "name": "回读商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=104, email="readback@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="readback-material", delivery_ciphertext="ciphertext",
        )
        first = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="inventory-readback", sold=True,
            order_ref="order-readback", order_amount=25, paid_at="2026-11-27T10:00:00+00:00",
        )
        second = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="", sold=False,
        )
        self.assertEqual("sold", second["status"])
        self.assertEqual(first["external_inventory_id"], second["external_inventory_id"])
        self.assertEqual("order-readback", second["order_ref"])
        self.assertEqual(25.0, second["order_amount"])
        self.assertEqual(first["paid_at"], second["paid_at"])
        searched = store.list_items(q="order-readback", status="sold")
        self.assertEqual([item["id"]], [row["id"] for row in searched["items"]])
        self.assertEqual({"all": 1, "for_sale": 0, "listed": 0, "sold": 1}, searched["counts"])
        with self.assertRaises(SalesError) as raised:
            store.confirm_inventory(
                item["id"], shop_id=shop["id"], product_id=product["id"],
                external_inventory_id="different-inventory", sold=False,
            )
        self.assertEqual("external_inventory_conflict", raised.exception.code)

    def test_duplicate_add_does_not_replace_frozen_account_snapshot(self):
        shop = store.save_shop({"name": "快照店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "snapshot-goods", "name": "快照商品"}],
        )[0]
        item = store.add_item(
            source_id="local", account_id=105, email="old@example.test",
            plan="old-plan", note="old-note",
        )
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="snapshot-material", delivery_ciphertext="ciphertext",
        )
        repeated = store.add_item(
            source_id="local", account_id=105, email="new@example.test",
            plan="new-plan", note="new-note",
        )
        self.assertEqual(item["id"], repeated["id"])
        self.assertEqual("old@example.test", repeated["email"])
        self.assertEqual("old-plan", repeated["plan"])
        self.assertEqual("old-note", repeated["note"])

    def test_patch_cannot_reassign_frozen_target_or_external_inventory(self):
        shop = store.save_shop({"name": "保护店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "protected-goods", "name": "保护商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=106, email="protected@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="protected-material", delivery_ciphertext="ciphertext",
        )
        with self.assertRaises(SalesError) as raised:
            store.patch_item(item["id"], {"shop_id": shop["id"] + 1})
        self.assertEqual("listing_target_immutable", raised.exception.code)
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="protected-inventory",
        )
        with self.assertRaises(SalesError) as raised:
            store.patch_item(item["id"], {"external_inventory_id": "other-inventory"})
        self.assertEqual("external_inventory_immutable", raised.exception.code)

    def test_archive_pending_owner_filter_uses_internal_owner_for_manual_items(self):
        item = store.add_item(source_id="local", account_id=107, email="manual-owner@example.test")
        store.patch_item(
            item["id"],
            {"status": "listed", "archive_pending": True, "archive_owner_id": "executor-a"},
            event="manual_status",
        )
        self.assertEqual([], store.list_archive_pending(owner_id="executor-b"))
        self.assertEqual([item["id"]], [row["id"] for row in store.list_archive_pending(owner_id="executor-a")])

    def test_freeze_persists_private_listing_binding_without_public_leak(self):
        shop = store.save_shop({"name": "绑定店铺", "external_shop_id": "external-shop"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "binding-goods", "goods_key": "binding-key", "name": "绑定商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=108, email="binding@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="binding-material", delivery_ciphertext="ciphertext",
            binding={
                "external_shop_id": "external-shop",
                "external_product_id": "binding-goods",
                "goods_key": "binding-key",
            },
        )
        public = store.get_item(item["id"])
        private = store.get_item(item["id"], private=True)
        self.assertNotIn("listing_binding", public)
        self.assertEqual(
            {
                "external_shop_id": "external-shop",
                "external_product_id": "binding-goods",
                "goods_key": "binding-key",
            },
            private["listing_binding"],
        )

    def test_historical_freeze_can_attach_manual_sold_without_changing_status_or_archive(self):
        shop = store.save_shop({"name": "历史店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "historical-goods", "name": "历史商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=109, email="historical@example.test")
        store.patch_item(item["id"], {"status": "sold", "archived": True}, event="manual_status")
        frozen = store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="historical-material", delivery_ciphertext="ciphertext",
            historical=True,
        )
        self.assertEqual("sold", frozen["status"])
        self.assertTrue(frozen["archived"])
        self.assertEqual("pending", frozen["sync_status"])

    def test_normal_freeze_rejects_manual_sold_without_historical_flag(self):
        shop = store.save_shop({"name": "普通店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "normal-goods", "name": "普通商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=110, email="normal@example.test")
        store.patch_item(item["id"], {"status": "sold"}, event="manual_status")
        with self.assertRaises(SalesError) as raised:
            store.freeze_listing(
                item["id"], shop_id=shop["id"], product_id=product["id"],
                fingerprint="normal-material", delivery_ciphertext="ciphertext",
            )
        self.assertEqual("sold_listing_immutable", raised.exception.code)

    def test_order_ref_cannot_change_and_first_order_facts_are_preserved(self):
        shop = store.save_shop({"name": "订单事实店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "order-goods", "name": "订单商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=111, email="order@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="order-material", delivery_ciphertext="ciphertext",
        )
        first = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="", sold=True, order_ref="order-first",
            order_amount=20, paid_at="2026-11-27T10:00:00+00:00",
        )
        second = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="", sold=True, order_ref="",
            order_amount=99, paid_at="2026-11-27T11:00:00+00:00",
        )
        self.assertEqual("order-first", second["order_ref"])
        self.assertEqual(first["order_amount"], second["order_amount"])
        self.assertEqual(first["paid_at"], second["paid_at"])
        with self.assertRaises(SalesError) as raised:
            store.confirm_inventory(
                item["id"], shop_id=shop["id"], product_id=product["id"],
                external_inventory_id="", sold=True, order_ref="order-other",
            )
        self.assertEqual("order_ref_conflict", raised.exception.code)

    def _reconcile_inventory_fixture(self, account_id=910):
        shop = store.save_shop({"name": f"库存归属校正店铺{account_id}", "external_shop_id": "merchant-reconcile"})
        old, target = store.replace_products(shop["id"], [
            {"external_product_id": "reconcile-old", "goods_key": "old-key", "name": "原商品", "price": 1},
            {"external_product_id": "reconcile-target", "goods_key": "target-key", "name": "目标商品", "price": 2},
        ])
        item = store.add_item(source_id="oracle", account_id=account_id, email=f"reconcile-{account_id}@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=old["id"],
            fingerprint=f"reconcile-material-{account_id}", delivery_ciphertext="保留交付密文",
            binding={"external_shop_id": "merchant-reconcile", "external_product_id": "reconcile-old", "goods_key": "old-key"},
        )
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=old["id"],
            external_inventory_id="inventory-old", archive=False,
        )
        return shop, store.get_item(item["id"], private=True), {
            "expected_product_id": old["id"], "expected_inventory_id": "inventory-old",
            "expected_fingerprint": f"reconcile-material-{account_id}",
            "product_id": target["id"], "external_inventory_id": "inventory-target",
            "binding": {"external_shop_id": "merchant-reconcile", "external_product_id": "reconcile-target", "goods_key": "target-key"},
        }

    def test_reconcile_inventory_preserves_account_material_and_non_target_state(self):
        _, item, request = self._reconcile_inventory_fixture()
        store.patch_item(item["id"], {
            "archived": True, "archive_pending": True, "archive_owner_id": "原归档归属",
            "channel": "原渠道", "price": 7, "note": "原备注",
            "error_code": "listing_fingerprint_conflict", "error_message": "原冲突",
        })
        before = store.get_item(item["id"], private=True)
        event_count = len(store.list_events(item["id"]))

        result = store.reconcile_inventory_target(item["id"], **request)

        after = store.get_item(item["id"], private=True)
        for field in before.keys() - {
            "product_id", "external_inventory_id", "listing_binding", "error_code", "error_message",
            "updated_at", "product_name", "product_price",
        }:
            self.assertEqual(before[field], after[field], field)
        self.assertEqual(request["product_id"], after["product_id"])
        self.assertEqual("inventory-target", after["external_inventory_id"])
        self.assertEqual(request["binding"], after["listing_binding"])
        self.assertEqual("", after["error_code"])
        self.assertEqual("", after["error_message"])
        self.assertNotIn("fingerprint", result)
        self.assertNotIn("delivery_ciphertext", result)
        events = store.list_events(item["id"])
        self.assertEqual(event_count + 1, len(events))
        self.assertEqual("inventory_target_reconciled", events[-1]["event"])
        self.assertEqual({
            "from_product_id": request["expected_product_id"], "from_external_inventory_id": "inventory-old",
            "to_product_id": request["product_id"], "to_external_inventory_id": "inventory-target",
        }, events[-1]["changes"])

    def test_reconcile_inventory_rejects_changed_expected_snapshot_without_writes(self):
        _, item, request = self._reconcile_inventory_fixture()
        before = store.get_item(item["id"], private=True)
        events = store.list_events(item["id"])
        for field, value in (
            ("expected_product_id", request["product_id"]),
            ("expected_inventory_id", "another-inventory"),
            ("expected_fingerprint", "another-material"),
        ):
            with self.subTest(field=field), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **{**request, field: value})
            self.assertEqual("listing_intent_changed", raised.exception.code)
            self.assertEqual(before, store.get_item(item["id"], private=True))
            self.assertEqual(events, store.list_events(item["id"]))

    def test_reconcile_inventory_requires_listed_idle_and_unreleased(self):
        for index, (status, sync_status, error_code) in enumerate((
            ("for_sale", "idle", "listing_intent_active"),
            ("listed", "pending", "listing_intent_active"),
            ("listed", "paused", "listing_intent_active"),
            ("sold", "idle", "sales_release_sold"),
            ("listed", "released", "sales_item_released"),
        )):
            _, item, request = self._reconcile_inventory_fixture(920 + index)
            store.patch_item(item["id"], {"status": status, "sync_status": sync_status})
            before = store.get_item(item["id"], private=True)
            events = store.list_events(item["id"])
            with self.subTest(status=status, sync_status=sync_status), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **request)
            self.assertEqual(error_code, raised.exception.code)
            self.assertEqual(before, store.get_item(item["id"], private=True))
            self.assertEqual(events, store.list_events(item["id"]))

    def test_reconcile_inventory_rejects_every_order_evidence_including_zero_amount(self):
        for index, evidence in enumerate((
            {"order_ref": "order-existing"}, {"order_amount": 0}, {"order_status": "paid"},
            {"paid_at": "2026-12-01T10:00:00+00:00"}, {"sold_at": "2026-12-01T10:00:00+00:00"},
        )):
            _, item, request = self._reconcile_inventory_fixture(930 + index)
            store.patch_item(item["id"], evidence)
            before = store.get_item(item["id"], private=True)
            with self.subTest(evidence=evidence), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **request)
            self.assertEqual("sales_release_sold", raised.exception.code)
            self.assertEqual(before, store.get_item(item["id"], private=True))

    def test_reconcile_inventory_rejects_foreign_shop_product(self):
        _, item, request = self._reconcile_inventory_fixture()
        other_shop = store.save_shop({"name": "其他店铺", "external_shop_id": "other-merchant"})
        other = store.replace_products(other_shop["id"], [
            {"external_product_id": "foreign-goods", "goods_key": "foreign-key", "name": "其他店铺商品"},
        ])[0]
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"], **{**request, "product_id": other["id"]})
        self.assertEqual("product_shop_mismatch", raised.exception.code)
        self.assertEqual(item, store.get_item(item["id"], private=True))

    def test_reconcile_inventory_validates_complete_current_shop_product_binding(self):
        _, item, request = self._reconcile_inventory_fixture()
        bindings = [None, {}, {**request["binding"], "extra": "value"}]
        bindings.extend({**request["binding"], field: "wrong"} for field in request["binding"])
        for binding in bindings:
            with self.subTest(binding=binding), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **{**request, "binding": binding})
            self.assertEqual("listing_target_changed", raised.exception.code)
            self.assertEqual(item, store.get_item(item["id"], private=True))

    def test_reconcile_inventory_rejects_inventory_already_bound_to_another_item(self):
        shop, item, request = self._reconcile_inventory_fixture()
        other = store.add_item(source_id="local", account_id=911, email="inventory-conflict@example.test")
        store.freeze_listing(
            other["id"], shop_id=shop["id"], product_id=request["product_id"],
            fingerprint="other-material", delivery_ciphertext="其他密文",
        )
        store.confirm_inventory(
            other["id"], shop_id=shop["id"], product_id=request["product_id"],
            external_inventory_id="inventory-target", archive=False,
        )
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"], **request)
        self.assertEqual("external_inventory_conflict", raised.exception.code)
        self.assertEqual(item, store.get_item(item["id"], private=True))

    def test_reconcile_inventory_retry_is_idempotent_but_still_checks_fingerprint(self):
        _, item, request = self._reconcile_inventory_fixture()
        first = store.reconcile_inventory_target(item["id"], **request)
        events = store.list_events(item["id"])
        second = store.reconcile_inventory_target(item["id"], **request)
        self.assertEqual(first, second)
        self.assertEqual(events, store.list_events(item["id"]))
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"], **{**request, "expected_fingerprint": "wrong"})
        self.assertEqual("listing_intent_changed", raised.exception.code)

    def test_reconcile_inventory_joins_caller_transaction_and_rolls_back_event(self):
        _, item, request = self._reconcile_inventory_fixture()
        events = store.list_events(item["id"])
        with self.assertRaisesRegex(RuntimeError, "回滚维护事务"):
            with records.transaction() as conn:
                result = store.reconcile_inventory_target(item["id"], **request, conn=conn)
                self.assertEqual(request["product_id"], result["product_id"])
                raise RuntimeError("回滚维护事务")
        self.assertEqual(item, store.get_item(item["id"], private=True))
        self.assertEqual(events, store.list_events(item["id"]))

    def test_reconcile_inventory_rejects_missing_item_and_empty_inventory_identifiers(self):
        _, item, request = self._reconcile_inventory_fixture()
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"] + 10000, **request)
        self.assertEqual("item_not_found", raised.exception.code)
        for field in ("expected_inventory_id", "expected_fingerprint", "external_inventory_id"):
            with self.subTest(field=field), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **{**request, field: ""})
            self.assertEqual("invalid_field", raised.exception.code)
