"""派生地址认证租约、重入、候选代次与过期执行隔离。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from contextvars import copy_context
from datetime import datetime, timedelta, timezone
import inspect
import os
import subprocess
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.auth import email_guard as guard
from core.storage.email import address_allocations as store
from tests.support_pg import PostgresTestCase


from tests.storage_support import ancillary_record_facts

from tests.auth.email_auth_guard_ordinaryemailauthguardtests_cases1 import OrdinaryEmailAuthGuardTestsCases1
from tests.auth.email_auth_guard_derivedemailauthguardtests_cases1 import DerivedEmailAuthGuardTestsCases1
from tests.auth.email_auth_guard_derivedemailauthguardtests_cases2 import DerivedEmailAuthGuardTestsCases2

class OrdinaryEmailAuthGuardTests(OrdinaryEmailAuthGuardTestsCases1, unittest.TestCase):


    pass


class DerivedEmailAuthGuardTests(DerivedEmailAuthGuardTestsCases1, DerivedEmailAuthGuardTestsCases2, PostgresTestCase):
    def setUp(self):
        ancillary_record_facts.initialize_records()
        parent_id = ancillary_record_facts.create_outlook_pool({
            "email": "mother@example.test", "status": "used",
            "client_id": "fixture-client", "refresh_token": "fixture-refresh",
        })
        profile = store.create_inbox_profile(
            inbox_key="fixture-mother", connector="outlook", credential_ref="parent:outlook:fixture",
            inbox_locator={"parent_id": parent_id},
        )
        store.configure_parent("outlook", parent_id, max_children=3, inbox_profile_id=profile["id"])
        self.binding = store.allocate_address(source="outlook", parent_id=parent_id, acquisition_id="fixture:first", owner_kind="fixture", owner_id="first")
        self.sibling = store.allocate_address(source="outlook", parent_id=parent_id, acquisition_id="fixture:second", owner_kind="fixture", owner_id="second")
        self.email = self.binding["address"]
        self.sibling_email = self.sibling["address"]
