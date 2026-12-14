# -*- coding: utf-8 -*-
"""RegistrationAttempt/Run/Checkpoint storage contract tests."""

from __future__ import annotations

import json
import unittest

from core import db
from core.storage.operations import store as operation
from core.storage import registration
from core.auth.browser.browser_submission import (
    BrowserSubmissionReceipt,
    record_browser_submission_fact,
    unresolved_submission_ids,
)
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_storage_dbfacts1
from tests.registration.registration_storage_registrationfactstests_cases1 import RegistrationFactsTestsCases1
from tests.registration.registration_storage_registrationfactstests_cases2 import RegistrationFactsTestsCases2
from tests.registration.registration_storage_registrationfactstests_cases3 import RegistrationFactsTestsCases3


class RegistrationFactsTests(
    RegistrationFactsTestsCases1, RegistrationFactsTestsCases2, RegistrationFactsTestsCases3, PostgresTestCase
):
    def setUp(self):
        registration.reset_ready()
        registration.init()

    def _job(self, email: str = "attempt@example.test") -> int:
        return team_registration_records.create_registration_job(
            {
                "job_uuid": f"job-{email}",
                "email": email,
                "status": "pending",
                "job_type": "registration",
            }
        )


if __name__ == "__main__":
    unittest.main()
