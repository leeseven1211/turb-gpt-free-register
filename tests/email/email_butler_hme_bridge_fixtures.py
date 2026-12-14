"""邮箱测试共享的固定输入与远端替身。"""
import unittest
import os
import hashlib
from contextlib import contextmanager
from unittest.mock import patch
from config import email as cfg
from core.email.email_butler import client as butler
from core.email import derivation as email_derivation, provider as email_provider
from core.email import forward_imap as imap
from core.email.icloud_hide import client as hme
from core.storage import records as record_store
from core.storage.email import address_allocations as allocations
from tests.support_pg import PostgresTestCase

MAILBOX = "final@example.test"

PARENT = "alias@icloud.com"

def mailbox(address=PARENT):
    return {"id": "lease-test:" + address, "email": address, "lease_id": "lease-test",
        "provider": "icloud_hme", "mailbox_email": MAILBOX,
        "recipient_mode": "forwarded_exact_v1", "strict_family": True}

def answer(address=PARENT):
    return {"code": 200, "verification_code": "654321", "recipient_mode": "forwarded_exact_v1",
        "recipient_match": {"email": address, "mailbox_email": MAILBOX, "strict_family": True},
        "recipient_evidence": {"original_recipients": [address]}}
