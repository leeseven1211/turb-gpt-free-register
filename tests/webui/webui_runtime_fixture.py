# -*- coding: utf-8 -*-
from unittest.mock import patch


from core.accounts import operation_handlers
from webui import runtime


class WebUIRuntimeFixture:
    def setUp(self):
        runtime._runtime_started = False
        runtime._runtime_started_at = None
        operation_handlers._RUNTIME_HANDLERS_REGISTERED = False
        usage_worker = patch("core.email.email_butler.usage_reports.start_worker")
        self.usage_worker = usage_worker.start()
        self.addCleanup(usage_worker.stop)
        service_sync_worker = patch('core.email.email_butler.service_facts.start_worker')
        self.service_sync_worker = service_sync_worker.start()
        self.addCleanup(service_sync_worker.stop)
        butler_recovery = patch('core.email.email_butler.manual_import.reconcile_interrupted', return_value=1)
        self.butler_recovery = butler_recovery.start()
        self.addCleanup(butler_recovery.stop)
        registration_guard = patch("core.accounts.completion.active_registration_job", return_value=None, create=True)
        self.registration_guard = registration_guard.start()
        self.addCleanup(registration_guard.stop)
        dependency_write = patch.object(runtime.operation_task_store, "register_task_dependency")
        dependency_write.start()
        self.addCleanup(dependency_write.stop)
        permit_recovery = patch("core.operations.concurrency.recover_execution_permits", return_value={"released": 0, "alive": 0, "unverified": 0})
        permit_recovery.start()
        self.addCleanup(permit_recovery.stop)
        registration_dispatch = patch("core.registration.service.start_dispatcher")
        registration_dispatch.start()
        self.addCleanup(registration_dispatch.stop)

    def tearDown(self):
        runtime._runtime_started = False
        runtime._runtime_started_at = None
        # ``start_runtime`` owns the legacy settlement carrier even when the
        # rest of the periodic workers are patched in this unit suite.  Stop
        # that real carrier before the next native fixture starts; resetting
        # the flags alone leaves its thread alive across test methods.
        self.assertTrue(runtime._stop_legacy_settlement_if_idle(timeout=10))
        operation_handlers._RUNTIME_HANDLERS_REGISTERED = False
