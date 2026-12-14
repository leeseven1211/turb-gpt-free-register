"""邮箱 Otp 用例；由原测试类组合以保持公开节点身份。"""
from concurrent.futures import ThreadPoolExecutor

from core.storage.email import address_allocations as allocations


from tests.storage_support import email_lifecycle

class EmailOtpRequestOtpCases:
    def test_complete_address_isolation_and_cross_process_style_contention(self):
        original = self.acquire()
        with self.assertRaises(allocations.OtpLeaseBusy):
            self.acquire("other-root")
        other = self.acquire("other-root", address="parent+ghijkl@icloud.test")
        self.assertNotEqual(original["id"], other["id"])
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(self.acquire, f"parallel-{number}", address="parallel@example.test") for number in range(2)]
        results, busy = [], 0
        for future in futures:
            try:
                results.append(future.result())
            except allocations.OtpLeaseBusy:
                busy += 1
        self.assertEqual((len(results), busy), (1, 1))


    def test_unknown_submission_survives_restart_and_reacquire_without_resend(self):
        original = self.acquire(challenge_id="original-session")
        credentials = self.credentials(original)
        allocations.update_otp_send(original["id"], send_state="request_unknown", **credentials)
        allocations.record_otp_candidate(original["id"], message_key="inbox:uidvalidity:123", evidence={"recipient_exact": True}, **credentials)
        allocations.record_otp_submission(original["id"], submission_state="result_unknown", **credentials)
        self.expire(original)
        email_lifecycle.reset_records()
        restored = self.acquire(challenge_id="original-session", new_generation=False)
        self.assertEqual(restored["id"], original["id"])
        self.assertGreater(restored["fence"], original["fence"])
        self.assertEqual(restored["candidate_message_key"], "inbox:uidvalidity:123")
        self.assertEqual(restored["submission_state"], "result_unknown")
        self.assertEqual(restored["send_generation"], 1)
        with self.assertRaises(allocations.StaleOtpFence):
            allocations.record_otp_submission(original["id"], submission_state="confirmed", **credentials)


    def test_resend_advances_generation_and_preserves_previous_facts(self):
        original = self.acquire(challenge_id="session-1")
        allocations.record_otp_candidate(original["id"], message_key="mail:one", **self.credentials(original))
        resent = self.acquire(challenge_id="session-2", execution_token=original["execution_token"])
        self.assertEqual(resent["send_generation"], 2)
        self.assertEqual(allocations.get_otp_request(original["id"])["state"], "superseded")
        self.assertEqual(allocations.get_otp_request(original["id"])["candidate_message_key"], "mail:one")
        self.assertIsNone(resent.get("candidate_message_key"))
        with self.assertRaises(allocations.StaleOtpFence):
            allocations.record_otp_candidate(original["id"], message_key="late", **self.credentials(original))


    def test_candidate_read_is_not_consumption_and_confirmation_releases_lease(self):
        request = self.acquire()
        credentials = self.credentials(request)
        offered = allocations.record_otp_candidate(request["id"], message_key="mail:one", **credentials)
        self.assertEqual(offered["submission_state"], "not_started")
        allocations.record_otp_submission(request["id"], submission_state="offered", **credentials)
        self.assertEqual(allocations.find_active_otp_request(self.address)["id"], request["id"])
        allocations.record_otp_submission(request["id"], submission_state="confirmed", **credentials)
        self.assertIsNone(allocations.find_active_otp_request(self.address))
        next_request = self.acquire("new-intent")
        self.assertGreater(next_request["fence"], request["fence"])


    def test_expired_owner_does_not_block_other_owner_or_accept_late_writes(self):
        original = self.acquire()
        self.expire(original)
        with self.assertRaises(allocations.StaleOtpFence):
            allocations.renew_otp_lease(original["id"], **self.credentials(original))
        replacement = self.acquire("replacement-owner")
        self.assertGreater(replacement["fence"], original["fence"])
        self.assertEqual(allocations.get_otp_request(original["id"])["state"], "superseded")


    def test_otp_facts_do_not_store_plain_code_or_mail_body(self):
        request = self.acquire()
        for evidence in ({"code": "123456"}, {"raw_message": "private message"}, {"nested": {"password": "private"}}):
            with self.assertRaises(ValueError):
                allocations.record_otp_candidate(request["id"], message_key="mail:one", evidence=evidence, **self.credentials(request))
