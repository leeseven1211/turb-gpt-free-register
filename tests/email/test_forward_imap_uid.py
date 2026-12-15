"""转发 IMAP 收码使用稳定 UID，命中后立即结束。"""
import unittest
from datetime import datetime, timezone
from email.message import EmailMessage

from core.email import forward_imap as client


def message(uid, target="alias@icloud.com", code="012345"):
    item = EmailMessage()
    item["From"] = "OpenAI <noreply@openai.com>"
    item["To"] = target
    item["Subject"] = f"Your ChatGPT code is {code}"
    item.set_content(f"Your code is {code}")
    return (f'7 (UID {uid} INTERNALDATE "10-Oct-2026 12:00:00 +0000" BODY[] {{1}}'.encode(), item.as_bytes())


class UidMail:
    def __init__(self, ids, messages):
        self.ids = ids
        self.messages = messages
        self.fetches = []
        self.searches = []

    def noop(self):
        return "OK", []

    def uid(self, command, *args):
        if command == "search":
            self.searches.append(args)
            return "OK", [b" ".join(str(uid).encode() for uid in self.ids)]
        self.fetches.append(args)
        return "OK", [self.messages[int(args[0])]]


class ForwardImapUidTests(unittest.TestCase):
    def test_otp_keeps_progressive_early_exit_with_uid(self):
        mail = UidMail([10, 12, 11], {12: message(12)})
        sent = datetime(2026, 10, 10, 12, tzinfo=timezone.utc).timestamp()
        self.assertEqual(client._latest_forwarded_otp(mail, "alias@icloud.com", sent), "012345")
        self.assertEqual(len(mail.searches), 7)
        self.assertTrue(all("10-Oct-2026" in call[1] for call in mail.searches))
        self.assertEqual(mail.fetches, [(b"12", "(INTERNALDATE BODY.PEEK[])")])
