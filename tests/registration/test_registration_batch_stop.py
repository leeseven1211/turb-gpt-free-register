from threading import Event
import threading
import json
from unittest.mock import patch


from core import db
from core.registration import service
from core.storage.registration import bulk_submission
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_batch_stop_dbfacts1
from tests.registration.registration_batch_stop_registrationbatchstoptests_cases1 import (
    RegistrationBatchStopTestsCases1,
)
from tests.registration.registration_batch_stop_registrationbatchstoptests_cases2 import (
    RegistrationBatchStopTestsCases2,
)


class RegistrationBatchStopTests(RegistrationBatchStopTestsCases1, RegistrationBatchStopTestsCases2, PostgresTestCase):
    def _batch(self, batch_id, count=1):
        return bulk_submission.create_jobs(
            count=count,
            email_source="outlook",
            batch_id=batch_id,
            workers=2,
            config_snapshot={"registration_driver": "protocol_oss_2"},
            debug_enabled=False,
        )
