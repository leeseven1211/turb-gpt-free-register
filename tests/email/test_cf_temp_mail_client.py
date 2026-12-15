# -*- coding: utf-8 -*-
import unittest
from unittest.mock import Mock, patch

from core.email.cloudflare import client as client


class CFTempMailClientTests(unittest.TestCase):
    def setUp(self):
        client._CONTEXT_CACHE.clear()

    @patch("core.email.cloudflare.client.time.sleep")
    @patch("core.email.cloudflare.client.requests.request")
    def test_fetch_latest_otp_reads_only_new_openai_email(self, request_mock, sleep):
        client._CONTEXT_CACHE["fresh@mail.example.com"] = client.CFTempMailAccount(
            email="fresh@mail.example.com",
            jwt="jwt-xyz",
            domain="mail.example.com",
        )

        inbox = Mock(status_code=200)
        inbox.json.return_value = {
            "results": [
                {
                    "id": "old",
                    "timestamp": 100,
                    "address": "fresh@mail.example.com",
                    "from": "noreply@openai.com",
                    "subject": "Code 111111",
                    "text": "Your code is 111111",
                },
                {
                    "id": "new",
                    "timestamp": 250,
                    "address": "fresh@mail.example.com",
                    "from": "noreply@openai.com",
                    "subject": "Code 654321",
                    "text": "Your code is 654321",
                },
            ]
        }
        request_mock.return_value = inbox

        with patch.object(client._email_cfg, "CLOUDFLARE_API_BASE", "https://mail.example.com", create=True), patch.object(
            client._email_cfg, "CLOUDFLARE_PATH_MESSAGES", "/api/mails", create=True
        ), patch.object(client._email_cfg, "CLOUDFLARE_AUTH_MODE", "none", create=True), patch.object(
            client._email_cfg, "CLOUDFLARE_API_KEY", "", create=True
        ), patch.object(client._email_cfg, "CLOUDFLARE_CUSTOM_AUTH", "", create=True):
            code = client.fetch_latest_otp(
                "fresh@mail.example.com",
                after_ts=200,
                max_wait=1,
                poll_interval=1,
                settle_seconds=0,
            )

        self.assertEqual(code, "654321")
        args, kwargs = request_mock.call_args
        self.assertEqual(args[0], "GET")
        self.assertTrue(args[1].endswith("/api/mails"))
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer jwt-xyz")

    def test_release_clears_context(self):
        client._CONTEXT_CACHE["a@b.com"] = client.CFTempMailAccount(email="a@b.com", jwt="t")
        client.release_account("a@b.com", status="used")
        self.assertIsNone(client.get_account_context("a@b.com"))

    @patch("core.email.cloudflare.client.requests.request")
    def test_list_messages_sends_limit_offset(self, request_mock):
        response = Mock(status_code=200)
        response.json.return_value = {"results": []}
        request_mock.return_value = response

        with patch.object(client._email_cfg, "CLOUDFLARE_API_BASE", "https://mail.example.com", create=True), patch.object(
            client._email_cfg, "CLOUDFLARE_PATH_MESSAGES", "/api/mails", create=True
        ), patch.object(client._email_cfg, "CLOUDFLARE_AUTH_MODE", "none", create=True), patch.object(
            client._email_cfg, "CLOUDFLARE_API_KEY", "", create=True
        ), patch.object(client._email_cfg, "CLOUDFLARE_CUSTOM_AUTH", "", create=True):
            client.list_messages("jwt-xyz")

        args, kwargs = request_mock.call_args
        self.assertEqual(args[0], "GET")
        self.assertTrue(args[1].endswith("/api/mails"))
        self.assertEqual(kwargs["params"]["limit"], 20)
        self.assertEqual(kwargs["params"]["offset"], 0)
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer jwt-xyz")


    def test_created_at_without_tz_is_utc(self):
        from datetime import datetime, timezone
        ts = client._message_timestamp({"created_at": "2026-07-19 12:57:38"})
        expected = datetime(2026, 7, 19, 12, 57, 38, tzinfo=timezone.utc).timestamp()
        self.assertAlmostEqual(ts, expected, places=0)

    def test_otp_from_cloudflare_raw_openai_mail(self):
        raw = (
            "From: ChatGPT <noreply@tm.openai.com>\r\n"
            "Subject: ChatGPT code\r\n"
            "Content-Type: text/html; charset=utf-8\r\n"
            "\r\n"
            "<html><body><p>Your code</p>\n449759\n</body></html>\r\n"
        )
        item = {
            "id": 77,
            "source": "bounces+x@em7877.tm.openai.com",
            "address": "user@beliefcode.online",
            "raw": raw,
            "created_at": "2026-07-19 12:57:38",
        }
        otp_item = client._otp_item(item)
        from core.email.otp import looks_like_openai_email, extract_otp
        self.assertTrue(looks_like_openai_email(otp_item))
        self.assertEqual(extract_otp(otp_item), "449759")

if __name__ == "__main__":
    unittest.main()
