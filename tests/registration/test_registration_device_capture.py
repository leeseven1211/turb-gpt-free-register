"""Additive capture must not change protocol registration outcomes or requests."""
from tests.storage_support import account_record_access

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
import os
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cryptography.fernet import Fernet
import pytest

from core.accounts.device_capture import CaptureCollector
from core.kernels.protocol.protocol_oss_2.upstream import http_client_wreq
from core.kernels.protocol.protocol_oss_2.upstream.auth_flow import AuthFlow
from core.registration.protocol_oss_2 import lifecycle
from tests.registration.test_protocol_oss_2 import registration_run_context, run_flow, upstream
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_device_capture_dbfacts1
from tests.registration.registration_device_capture_nativeregistrationprofilestoragetests_cases1 import (
    NativeRegistrationProfileStorageTestsCases1,
)
from tests.registration.registration_capture_cases1 import (
    test_registration_keeps_original_upstream_profile_before_local_merge,
    test_failed_registration_retains_device_capture_before_flow_is_closed,
    test_account_created_before_otp_failure_keeps_capture_account_binding,
    test_capture_initialization_failure_does_not_change_registration,
    test_resume_capture_does_not_invent_an_original_registration_environment,
    test_signup_that_logs_into_existing_account_keeps_only_operation_capture,
    test_confirmed_new_registration_keeps_origin_after_identity_recovery,
    test_wreq_observes_dispatch_once_and_observer_errors_do_not_retry,
    test_lifecycle_saves_capture_for_account_even_when_postprocessing_fails,
    test_rust_registration_projects_native_snapshot_into_profile_store,
)
from tests.registration.registration_capture_cases2 import (
    test_native_registration_profile_rejects_unusable_or_untrusted_capture,
    test_native_profile_uses_actual_vm_dimensions_without_claiming_unobserved_timezone,
    test_native_profile_rejects_conflicting_vm_user_agent,
    test_lifecycle_saves_failed_registration_capture_with_checkpoint_account,
    test_cancelled_native_registration_preserves_exception_capture_before_close,
    test_malformed_kernel_result_does_not_let_capture_cleanup_replace_failure,
    test_pending_driver_attribution_uses_live_execution_driver_not_snapshot,
    test_pending_driver_attribution_failure_keeps_original_registration_result,
)


@pytest.fixture(autouse=True)
def no_native_wreq_dependency(monkeypatch):
    monkeypatch.setattr(http_client_wreq, "_HAS_WREQ", True)
    if http_client_wreq.wreq is None:
        monkeypatch.setattr(
            http_client_wreq,
            "wreq",
            SimpleNamespace(
                redirect=SimpleNamespace(Policy=SimpleNamespace(limited=lambda _: None, none=lambda: None)),
            ),
        )


class NativeRegistrationProfileStorageTests(NativeRegistrationProfileStorageTestsCases1, PostgresTestCase):
    def setUp(self):
        from core.storage import records
        from core.storage.accounts import device_profiles

        self.store = device_profiles
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        account_record_access.initialize_record_schema()
        self.email = "native-profile@example.test"
        self.account_id = team_registration_records.create_account({"email": self.email})
        self.store.init()
