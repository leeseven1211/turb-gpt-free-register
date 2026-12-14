import threading
from unittest.mock import patch


from core import db
from core.registration import service
from core.storage import records, registration
from core.storage.operations import store as operation_store
from core.storage.registration import bulk_retry
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import other_records
from tests.storage_support import registration_retry_bulk_facts as db_facts
from tests.storage_support import registration_retry_bulk_observer11
from tests.registration.registration_retry_bulk_registrationretrybulktests_cases1 import RegistrationRetryBulkTestsCases1
from tests.registration.registration_retry_bulk_registrationretrybulktests_cases2 import RegistrationRetryBulkTestsCases2


class RegistrationRetryBulkTests(RegistrationRetryBulkTestsCases1, RegistrationRetryBulkTestsCases2, PostgresTestCase):
    def _root(self, address, batch, workers=3):
        job = db.create_job(
            "outlook",
            batch_id=batch,
            batch_index=2,
            batch_size=5,
            batch_workers=workers,
            data={
                "config_snapshot": {
                    "registration_driver": "protocol_oss_2",
                    "proxy_country": "JP",
                }
            },
        )
        db.update_job(job["id"], email=address, status="failed")
        self._finish(job)
        return job

    def _finish(self, job):
        registration.finish_run(registration.list_runs(job["attempt_id"])[0]["id"], status="failed")

    def _request(self, ids):
        client = create_app(auth_code="test-auth").test_client()
        with (
            patch.object(service, "start_dispatcher"),
            patch.object(service, "notify_dispatch"),
            patch.object(service, "configure_submission_workers"),
            patch.object(service, "registration_deployment_unavailable", return_value=None),
        ):
            response = client.post(
                "/api/jobs/retry-bulk",
                json={"job_ids": ids, "workers": 8, "debug_enabled": True},
                headers={"X-Auth-Code": "test-auth"},
            )
        assert response.status_code == 200
        return response.get_json()
