"""真实隔离旧 schema 验证设备迁移清单、事务和重跑语义。"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from cryptography.fernet import Fernet
from core.storage import postgres
from core.storage.migrations import session_device_profiles as sessions
from tests.storage_support import script_devices as fixture
from tests.support_pg import PostgresTestCase
from tools.migrations import backfill_account_device_profiles as tool
from tools.migrations import backfill_legacy_device_profiles as legacy
from tools.migrations import backfill_device_snapshot_evidence as evidence


class DeviceMigrationStorageTests(PostgresTestCase):
    def setUp(self):
        super().setUp()
        self.key = Fernet.generate_key().decode()
        self.config = tool.Config(postgres.database_url(), self.schema, self.key, 'synthetic')
        fixture.prepare(Fernet(self.key.encode()))

    def test_session_preview_apply_and_replay_preserve_identity(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            preview = tool.run(self.config, root/'manifest', root/'preview')
            self.assertEqual(preview['candidate_count'], 2)
            self.assertEqual(fixture.profiles(), [])
            applied = tool.run(self.config, root/'manifest', root/'applied', apply=True)
            self.assertEqual(applied['results'], {'inserted': 2})
            replay = tool.run(self.config, root/'manifest', root/'replay', apply=True)
            self.assertEqual(replay['results'], {'existing_device': 2})
            self.assertEqual(fixture.profiles(), [(1, 'session_backfill'), (2, 'session_backfill')])
            fixture.replace_email(1, 'changed@example.test')
            changed = tool.run(self.config, root/'manifest', root/'changed', apply=True)
            self.assertEqual(changed['results'], {'account_changed': 1, 'existing_device': 1})

    def test_mid_batch_failure_rolls_back_and_receipt_does_not_claim_success(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            tool.run(self.config, root/'manifest', root/'preview')
            apply_one = sessions._apply_one
            def fail_second(conn, config, candidate, cipher):
                if candidate['account_id'] == 2:
                    raise RuntimeError('synthetic failure')
                return apply_one(conn, config, candidate, cipher)
            with patch.object(sessions, '_apply_one', side_effect=fail_second):
                with self.assertRaisesRegex(tool.BackfillError, 'database_apply_failed'):
                    tool.run(self.config, root/'manifest', root/'failed', apply=True)
            self.assertEqual(fixture.profiles(), [])
            receipt = json.loads((root/'failed').read_text())
            self.assertFalse(receipt['completed'])
            self.assertEqual(receipt['items'], [])
            self.assertEqual(receipt['results'], {})

    def test_legacy_profile_and_partial_evidence_replay(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            legacy.run(self.config, root/'manifest', root/'preview')
            applied = legacy.run(self.config, root/'manifest', root/'applied', apply=True)
            self.assertEqual(applied['results'], {'inserted': 2})
            preview = evidence.run(self.config, root/'evidence-preview', batch_size=1)
            self.assertEqual(preview['results'], {'candidate': 2})
            self.assertEqual(fixture.snapshot_counts(), {})
            applied = evidence.run(self.config, root/'evidence-applied', apply=True, batch_size=1)
            self.assertEqual(applied['results'], {'inserted': 2})
            replay = evidence.run(self.config, root/'evidence-replay', apply=True, batch_size=1)
            self.assertEqual(replay['results'], {'existing': 2})
            self.assertEqual(fixture.snapshot_counts(), {'operation': 2})
