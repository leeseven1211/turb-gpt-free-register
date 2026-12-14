"""单任务继续邮箱验证时的注册驱动选择边界。"""

from __future__ import annotations

import copy
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, patch

from core import db
from core.operations import task_gateway
from core.registration import service as registration_service
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import registration_retry_driver_dbfacts1
from tests.registration.registration_retry_driver_registrationlocalbulkcontroltests_cases1 import (
    RegistrationLocalBulkControlTestsCases1,
)
from tests.registration.registration_retry_driver_registrationretrydrivertests_cases1 import (
    RegistrationRetryDriverTestsCases1,
)
from tests.registration.registration_retry_driver_registrationretrydrivertests_cases2 import (
    RegistrationRetryDriverTestsCases2,
)


class RegistrationLocalBulkControlTests(RegistrationLocalBulkControlTestsCases1, PostgresTestCase):
    def setUp(self):
        self.client = create_app(auth_code="test-auth").test_client()
        self.headers = {"X-Auth-Code": "test-auth"}


class RegistrationRetryDriverTests(
    RegistrationRetryDriverTestsCases1, RegistrationRetryDriverTestsCases2, unittest.TestCase
):
    def _facts(self):
        source = {
            "id": 21,
            "root_job_id": 21,
            "attempt_id": 70,
            "account_id": 44,
            "status": "partial_success",
            "job_type": "registration",
            "email": "pending@example.test",
            "email_source": "icloud_hide",
            "config_snapshot": {
                "registration_driver": "protocol",
                "password_enabled": True,
                "twofa_enabled": True,
            },
            "batch_id": "original-batch",
            "batch_index": 3,
            "batch_size": 10,
            "batch_workers": 2,
        }
        account = {
            "id": 44,
            "email": "pending@example.test",
            "access_token": "",
            "extra_json": {
                "registration_checkpoint": "email_verification_pending",
                "account_password": "SavedPassword!123",
            },
        }
        attempt = {
            "id": 70,
            "root_job_id": 21,
            "email": "pending@example.test",
            "email_snapshot": "pending@example.test",
            "checkpoint": "otp_started",
            "target_status": "request_unknown",
            "remote_identity_state": "confirmed",
            "remote_account_state": "request_unknown",
            "account_id": None,
        }
        return source, account, attempt

    def _retry(
        self,
        source,
        account,
        attempt,
        *,
        action="registration_resume",
        child=None,
        debug_patch=None,
        executor=None,
        driver_choice="roxy",
        **kwargs,
    ):
        created = child is None
        child = child or {
            "id": 22,
            "status": "pending",
            "job_type": "registration_resume",
            "log_file": "/tmp/test-registration-retry.log",
        }
        executor = executor if executor is not None else Mock()

        def patch_child(ident, **changes):
            self.assertEqual(ident, child["id"])
            child.update(changes)
            return True

        debug_patch = debug_patch if debug_patch is not None else Mock(side_effect=patch_child)
        with ExitStack() as stack:
            stack.enter_context(
                patch.object(db, "get_job", side_effect=lambda ident: child if ident == child["id"] else source)
            )
            stack.enter_context(patch.object(db, "update_job", side_effect=patch_child))
            stack.enter_context(patch("core.registration.debug.patch_job", new=debug_patch))
            stack.enter_context(patch.object(registration_service, "_account_for_job", return_value=account))
            stack.enter_context(
                patch.object(
                    registration_service, "_enrich_account_registration_state", side_effect=lambda value: value
                )
            )
            stack.enter_context(
                patch.object(
                    registration_service,
                    "get_retry_info",
                    return_value={
                        "retryable": True,
                        "retry_action": action,
                    },
                )
            )
            stack.enter_context(
                patch.object(registration_service, "_read_linked_attempt_for_job", return_value=(attempt, False))
            )
            create_retry = stack.enter_context(patch.object(db, "create_retry_job", return_value=(child, created)))
            stack.enter_context(patch.object(registration_service, "_enqueue_job", new=executor))
            stack.enter_context(patch.object(registration_service.codex_retry_service, "reserve", return_value=True))
            stack.enter_context(patch.object(registration_service.codex_retry_service, "release"))
            stack.enter_context(patch.object(registration_service.account_task_store, "create_task", return_value=77))
            native = stack.enter_context(
                patch.object(
                    task_gateway,
                    "submit_durable_operation",
                    return_value={
                        "accepted": True,
                        "task_id": 81,
                        "run_id": 82,
                    },
                )
            )
            stack.enter_context(patch("core.operation_task_store.find_task_by_source", return_value=None))
            result = registration_service.retry_job(21, registration_driver=driver_choice, **kwargs)
            call = native.call_args if action == "twofa" else create_retry.call_args
        return result, call, executor


if __name__ == "__main__":
    unittest.main()
