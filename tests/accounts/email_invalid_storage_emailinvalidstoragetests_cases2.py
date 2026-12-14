from __future__ import annotations
import threading
from unittest.mock import patch
from core import db
from tests.storage_support import account_record_hooks

"""邮箱失效独立事实、关联范围与事务竞态回归。"""



class EmailInvalidStorageTestsCases2:
    def test_group_commit_precedes_confirmed_change_to_invalid_target(self):
        parent_id = self.pool()
        self.allocation(parent_id)
        account_id = self.account("old@example.test", email_source="outlook")
        paused, resume, changed = threading.Event(), threading.Event(), threading.Event()
        failures = []
        original = account_record_hooks.original_patch()

        def pause_pool(spec, *args, **kwargs):
            if account_record_hooks.is_icloud_table(spec) and threading.current_thread().name == "换绑标记线程":
                paused.set()
                if not resume.wait(8):
                    raise RuntimeError("等待测试放行超时")
            return original(spec, *args, **kwargs)

        def mark():
            try:
                self.command(invalid=True, icloud_account_id="old-subaccount-4")
            except BaseException as exc:
                failures.append(exc)

        def change():
            try:
                db.finish_account_email_change(account_id, ok=True, new_email="parent+child@example.test",
                                               source="icloud_hide", access_token="synthetic-new")
                changed.set()
            except BaseException as exc:
                failures.append(exc)

        with patch.object(account_record_hooks.patch_target(), "patch_row", side_effect=pause_pool):
            marker = threading.Thread(target=mark, name="换绑标记线程", daemon=True)
            writer = threading.Thread(target=change, daemon=True)
            marker.start()
            try:
                self.assertTrue(paused.wait(8))
                writer.start()
                self.assertFalse(changed.wait(0.15), "打标事务提交前换绑绕过了共享锁")
            finally:
                resume.set()
                marker.join(10)
                if writer.ident is not None:
                    writer.join(10)
        self.assertFalse(marker.is_alive())
        self.assertFalse(writer.is_alive())
        self.assertEqual(failures, [])
        self.assertEqual(db.get_account(account_id)["email"], "parent+child@example.test")
        self.assertTrue(db.get_account(account_id)["email_invalid"])

    def test_group_commit_precedes_new_account_writeback(self):
        self.pool()
        paused, resume, inserted = threading.Event(), threading.Event(), threading.Event()
        failures = []
        original = account_record_hooks.original_patch()

        def pause_pool(spec, *args, **kwargs):
            if account_record_hooks.is_icloud_table(spec) and threading.current_thread().name == "标记线程":
                paused.set()
                if not resume.wait(8):
                    raise RuntimeError("等待测试放行超时")
            return original(spec, *args, **kwargs)

        def mark():
            try:
                self.command(invalid=True, icloud_account_id="old-subaccount-4")
            except BaseException as exc:
                failures.append(exc)

        def register():
            try:
                db.insert_account(email="parent@example.test", access_token="synthetic-new", email_source="icloud_hide")
                inserted.set()
            except BaseException as exc:
                failures.append(exc)

        with patch.object(account_record_hooks.patch_target(), "patch_row", side_effect=pause_pool):
            marker = threading.Thread(target=mark, name="标记线程", daemon=True)
            writer = threading.Thread(target=register, daemon=True)
            marker.start()
            try:
                self.assertTrue(paused.wait(8))
                writer.start()
                self.assertFalse(inserted.wait(0.15), "打标事务提交前写回绕过了共享锁")
            finally:
                resume.set()
                marker.join(10)
                if writer.ident is not None:
                    writer.join(10)
        self.assertFalse(marker.is_alive())
        self.assertFalse(writer.is_alive())
        self.assertEqual(failures, [])
        self.assertTrue(db.get_account_by_email("parent@example.test")["email_invalid"])
