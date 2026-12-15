"""结构复用只在专属 schema 内比较，保留正常回归的逐例初始化。"""
import json

from tests.storage_support.fixture_trial import isolated_trial, TrialFailure
from tests.support_pg import PostgresTestCase


class FixtureTrialTests(PostgresTestCase):
    def setUp(self):
        self.trial = self.enterContext(isolated_trial(self.schema))

    def check_clean_cycle(self, reuse, label):
        result = self.trial.cycle(reuse=reuse, label=label)
        self.assertEqual(result.initial_rows, 0)
        self.assertFalse(result.collection_visible)
        self.assertFalse(result.progress_visible)
        self.assertFalse(result.export_visible)
        self.assertEqual(result.first_id, 1)
        self.assertEqual(result.final_rows, 2)
        self.assertEqual(result.updated_note, label)
        self.assertTrue(result.export_removed)
        self.assertGreaterEqual(result.cleanup_ms, 0)
        self.assertGreaterEqual(result.init_ms, 0)
        print("fixture_trial", json.dumps({
            "reuse": reuse, "cleanup_ms": result.cleanup_ms, "init_ms": result.init_ms,
            "total_ms": result.total_ms,
        }, sort_keys=True))

    def test_normal_and_reverse_order(self):
        for reuse, label in [(False, "甲"), (True, "乙"), (True, "甲"), (False, "乙")]:
            with self.subTest(reuse=reuse, label=label):
                self.check_clean_cycle(reuse, label)

    def test_exception_then_retry_clears_residue(self):
        with self.assertRaises(TrialFailure):
            self.trial.fail_after_write()
        self.assertEqual(self.trial.residue(), (2, True, True, False))
        self.check_clean_cycle(True, "重跑")
        self.assertEqual(self.trial.next_observation(), 1)

    def test_live_writer_blocks_next_cycle_until_joined(self):
        with self.trial.background_writer():
            for reuse in (True, False):
                with self.assertRaisesRegex(RuntimeError, "写入"):
                    self.trial.cycle(reuse=reuse, label="禁止启动")
        self.assertEqual(self.trial.residue()[0], 1)
        self.check_clean_cycle(True, "后台结束")

    def test_refuses_changed_migration_marker(self):
        self.trial.invalidate_marker()
        with self.assertRaisesRegex(RuntimeError, "迁移"):
            self.trial.cycle(reuse=True, label="拒绝复用")
        self.check_clean_cycle(False, "重新初始化")
