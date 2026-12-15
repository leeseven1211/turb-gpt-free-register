from __future__ import annotations

import tempfile
import unittest
import logging
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from flask import Flask

from core import account_task_store
from core.operations import run_log as task_run_log
from core.operations import task_gateway
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from webui import runtime
from tests.storage_support import account_record_access
from tests.accounts.email_change_service_emailchangeprotocolcontracttests_cases1 import EmailChangeProtocolContractTestsCases1
from tests.accounts.email_change_service_emailchangeloggingtests_cases1 import EmailChangeLoggingTestsCases1
from tests.accounts.email_change_service_emailchangeloggingtests_cases2 import EmailChangeLoggingTestsCases2
from tests.accounts.email_change_service_emailchangecloseouttests_cases1 import EmailChangeCloseoutTestsCases1
from tests.accounts.email_change_service_emailchangeeligibilitytests_cases1 import EmailChangeEligibilityTestsCases1
from tests.accounts.email_change_service_emailchangeeligibilitytests_cases2 import EmailChangeEligibilityTestsCases2
from tests.accounts.email_change_service_emailchangeeligibilitytests_cases3 import EmailChangeEligibilityTestsCases3
from tests.accounts.email_change_service_emailchangestoragetests_cases1 import EmailChangeStorageTestsCases1
from tests.accounts.email_change_service_emailchangedurableoperationtests_cases1 import EmailChangeDurableOperationTestsCases1
from tests.accounts.email_change_service_emailchangeprojectiontests_cases1 import EmailChangeProjectionTestsCases1
from tests.accounts.email_change_service_emailchangeroutetests_cases1 import EmailChangeRouteTestsCases1
from tests.accounts.email_change_samples import _Response as _Response




class EmailChangeProtocolContractTests(EmailChangeProtocolContractTestsCases1, unittest.TestCase):
    pass









class EmailChangeLoggingTests(EmailChangeLoggingTestsCases1, EmailChangeLoggingTestsCases2, unittest.TestCase):
    def setUp(self):
        # These unit scenarios use fresh ordinary mailboxes; allocation recovery
        # belongs to the database-backed email guard tests.
        allocation = patch("core.email.derivation.store.find_allocation", return_value=None)
        allocation.start()
        self.addCleanup(allocation.stop)
        for target, value in (
            ("core.operation_task_store.register_resource", {"id": 901, "resource_uuid": "fixture-route-resource"}),
            ("core.operation_task_store.release_resource", True),
        ):
            resource = patch(target, return_value=value)
            resource.start()
            self.addCleanup(resource.stop)

    class _GuardContext:
        account_id = 7
        run_id = 29
        execution_fence = {"run_id": 29, "execution_id": "fixture", "lease_token": "test"}
        task_id = 30
        email = "old@example.test"
        run = {"data": {"email_source": "outlook", "remail_acquisition_id": "change:30"}, "trigger": "test"}
        config_snapshot = {"email_change_enabled": True}

        def __init__(self):
            self.events = []

        def report(self, **event):
            self.events.append(event)

        @contextmanager
        def lease(self, *, resource_family, scope_kind="step"):
            yield None

        def register_cleanup(self, cleanup, *, key, blocking=True):
            self.cleanup = cleanup

        def add_settlement_obligation(self, *args, **kwargs):
            self.obligation = (args, kwargs)

        def checkpoint(self):
            return None

        def remote_request_started(self, *args, **kwargs):
            return None

        def remote_request_receipt(self, *args, **kwargs):
            return None

    def _guard_context(self):
        return self._GuardContext()

    def _source_account(self):
        return {
            "email": "old@example.test",
            "email_source": "outlook",
            "access_token": "old-at",
        }

















class EmailChangeCloseoutTests(EmailChangeCloseoutTestsCases1, unittest.TestCase):
    def setUp(self):
        for target, value in (
            ("core.operation_task_store.register_resource", {"id": 901, "resource_uuid": "fixture-route-resource"}),
            ("core.operation_task_store.release_resource", True),
        ):
            resource = patch(target, return_value=value)
            resource.start()
            self.addCleanup(resource.stop)





class EmailChangeEligibilityTests(EmailChangeEligibilityTestsCases1, EmailChangeEligibilityTestsCases2, EmailChangeEligibilityTestsCases3, unittest.TestCase):
    pass





















class EmailChangeStorageTests(EmailChangeStorageTestsCases1, PostgresTestCase):
    def setUp(self):
        self.account_task_schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.account_task_ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        self.account_task_schema_patch.start()
        self.account_task_ready_patch.start()
        account_record_access.reset_record_schema_cache()
        operation.reset_ready()
        account_record_access.initialize_record_schema()
        operation.init()
        self.account_id = account_record_access.create_account({
                "email": "old@example.test",
                "email_source": "outlook",
                "access_token": "old-at",
                "original_email_line": "old@example.test----mail-pass----client----refresh",
                "extra_json": '{"account_password":"keep-me","email_change_marker":"old"}',
            })

    def tearDown(self):
        self.account_task_ready_patch.stop()
        self.account_task_schema_patch.stop()






class EmailChangeDurableOperationTests(EmailChangeDurableOperationTestsCases1, PostgresTestCase):
    def setUp(self):
        self.log_dir = tempfile.TemporaryDirectory()
        self.log_patch = patch.object(task_run_log, "_LOG_ROOT", Path(self.log_dir.name))
        self.log_patch.start()
        self.account_task_schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.account_task_ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        self.account_task_schema_patch.start()
        self.account_task_ready_patch.start()
        account_record_access.reset_record_schema_cache()
        operation.reset_ready()
        account_record_access.initialize_record_schema()
        operation.init()
        self.account_id = account_record_access.create_account({
                "email": "queue@example.test",
                "access_token": "at",
                "created_at": (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat(),
            })

    def tearDown(self):
        task_gateway.unregister_operation_handler("email_change")
        self.account_task_ready_patch.stop()
        self.account_task_schema_patch.stop()
        self.log_patch.stop()
        self.log_dir.cleanup()





class EmailChangeProjectionTests(EmailChangeProjectionTestsCases1, unittest.TestCase):
    pass


class EmailChangeRouteTests(EmailChangeRouteTestsCases1, unittest.TestCase):
    def setUp(self):
        from webui.routes.accounts import create_accounts_blueprint

        self.app = Flask("email-change-routes")
        self.app.register_blueprint(
            create_accounts_blueprint(
                runtime.WebUIContext(self.app, logging.getLogger("email-change-routes")),
            )
        )
