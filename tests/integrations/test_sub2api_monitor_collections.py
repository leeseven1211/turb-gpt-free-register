"""巡检集合受理在真实隔离 PostgreSQL 中保存原修复身份。"""
import importlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch


from core.operations import task_gateway
from core.storage import sub2api
from tests.support_pg import PostgresTestCase
import unittest
from tests.storage_support import record_fixtures
from tests.storage_support import integration_record_reads
from tests.storage_support import sub2api_collection_concurrency
from tests.storage_support import integration_lifecycle, sub2api_monitor_state, integration_sql_observation
from tests.storage_support import integration_private_facts


from tests.integrations.sub2api_monitor_collections_admission_cases import Sub2ApiMonitorCollectionsAdmissionCases

class MonitorLoginMaterialTests(Sub2ApiMonitorCollectionsAdmissionCases, unittest.TestCase):
    pass


from tests.integrations.sub2api_monitor_collections_repair_cases import Sub2ApiMonitorCollectionsRepairCases
from tests.integrations.sub2api_monitor_collections_continuation_cases import Sub2ApiMonitorCollectionsContinuationCases

class Sub2ApiMonitorCollectionTests(Sub2ApiMonitorCollectionsRepairCases, Sub2ApiMonitorCollectionsContinuationCases, PostgresTestCase):
    def setUp(self):
        self.monitor = importlib.import_module("core.integrations.sub2api.monitor")
        sub2api.init()
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        self.ids, self.names, self.remote = [], [], []
        for index in range(20):
            address = f"monitor-bulk-{index}@example.test"
            account_id = record_fixtures.create_account( {
                "email": address, "email_source": "outlook", "codex_status": "success",
                "extra_json": {"account_password": "synthetic-login-password"},
            })
            name = f"codex-monitor-{index}.json"
            record_fixtures.create_codex_credential( {
                "filename": name, "email": address, "content": {
                    "email": address, "account_id": f"provider-account-{index}", "user_id": f"provider-member-{index}",
                    "access_token": "synthetic-at", "refresh_token": "synthetic-rt",
                },
            })
            self.ids.append(account_id)
            self.names.append(name)
            self.remote.append({"id": index + 1, "email": address, "error_message": "401 unauthorized",
                                "credentials": {"email": address, "chatgpt_account_id": f"provider-account-{index}",
                                                "chatgpt_user_id": f"provider-member-{index}"}})
        for context in (
            patch.object(task_gateway, "notify_dispatch"),
            patch.object(self.monitor.operation_service, "_dispatch"),
            patch.object(self.monitor.client, "configured_backend_identity", return_value="frozen-backend"),
            patch.object(self.monitor.client, "configured_monitor_group_ids", return_value=[3]),
            patch.object(self.monitor.client, "list_configured_error_accounts", side_effect=lambda **_: self.remote),
            patch.object(self.monitor.operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(self.monitor.operation_service, "_deployment_unavailable", return_value=None),
            patch.object(self.monitor.operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(self.monitor._cfg, "SUB2API_MONITOR_ENABLED", True),
            patch.object(self.monitor._cfg, "SUB2API_MONITOR_MAX_PER_CYCLE", 500),
        ):
            self.enterContext(context)

    def measured(self, callback):
        statements = []
        with integration_sql_observation.capture(statements):
            result = callback()
        return result, statements

    def seed_associated_target(self, index, remote_id, *, cancelled=True):
        account_id = self.ids[index]
        credential = integration_record_reads.find_codex_credential_by_filename( self.names[index])
        credential["content"]["account_id"] = f"provider-account-{index}"
        record_fixtures.update_codex_credential( credential["id"], {"content": credential["content"]})
        generation = sub2api.credential_generation(credential["content"])
        self.assertTrue(sub2api.confirm_sync(
            credential_id=credential["id"], backend="frozen-backend", generation=generation,
            remote_account_id=remote_id, count_upload=True,
        ))
        if cancelled:
            sub2api_monitor_state.mark_cancelled_associated_job(credential["id"], "frozen-backend", remote_id)
        sub2api.save_repair(
            "frozen-backend", account_id, stage="waiting_manual" if cancelled else "idle",
            source_generation=generation, remote_account_ids=[remote_id],
            last_code="sub2api_sync_cancelled" if cancelled else "sync_complete",
        )


    def concurrent_collection_flushes(self, *, backend="frozen-backend", status="queued", cancelled_run=False):

        intents = []
        for index in range(2):
            credential = integration_record_reads.find_codex_credential_by_filename( self.names[index])
            generation = sub2api.credential_generation(credential["content"])
            original = sub2api.queue(self.names[index], backend=backend,
                generation=generation, credential_id=credential["id"],
                account_id=self.ids[index], email=self.remote[index]["email"],
                remote_account_ids=[90 + index], trigger="sub2api_monitor")[0]
            task = None
            if cancelled_run:
                task = integration_private_facts.operations_store_create_runtime_task(task_type="sub2api_sync",
                    account_id=self.ids[index], email=self.remote[index]["email"])
            sub2api_collection_concurrency.set_original_job(original["id"], task, status, cancelled_run=cancelled_run)
            intents.append({
                "account_id": self.ids[index], "email": self.remote[index]["email"],
                "filename": self.names[index], "credential_id": credential["id"],
                "generation": generation, "remote_account_ids": [90 + index, 100 + index],
            })
        both_locked = Barrier(2)

        def flush(item):
            return sub2api_collection_concurrency.flush_concurrently(item, backend, both_locked)

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(flush, item) for item in intents]
            results = [future.result(timeout=12) for future in futures]
        self.assertTrue(all("error" not in result for result in results), results)
        rows = sub2api.list_jobs(backend=backend)
        self.assertEqual(4, len(rows))
        return rows
