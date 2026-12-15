"""换绑失败时使用真实隔离库校验执行权及邮箱占用，不发起业务请求。"""
from core.storage import accounts
from core.storage.operations import store as operation
from tests.accounts.test_email_change_commit_guard import EmailChangeGuardCase
from tests.storage_support import record_fixtures as records


class EmailChangeFailureGuardTests(EmailChangeGuardCase):
    def close_failure(self, owner, target=None, *, pending=False):
        return accounts.finish_account_email_change(
            self.account_id, ok=False, source="outlook", new_email=target,
            outcome="request_unknown" if pending else "failed", **owner,
        )

    def test_failure_before_target_only_clears_own_claim(self):
        owner = self.owner(self.first)
        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook", **owner))
        before = self.snapshot()
        self.assertFalse(self.close_failure({**owner, "verify_request_id": "stale"}))
        self.assertEqual(before, self.snapshot())
        self.assertTrue(self.close_failure(owner))
        self.assertFalse(self.close_failure(owner))
        self.assertFalse(records.snapshot_account(self.account_id).get("email_change_claim_op"))
        self.assertEqual(before[1:], self.snapshot()[1:])

    def test_unknown_order_without_target_remains_reserved(self):
        owner = self.owner(self.first)
        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook", **owner))
        self.assertTrue(self.close_failure(owner, pending=True))
        row = records.snapshot_account(self.account_id)
        self.assertEqual(row["email_change_status"], "request_unknown")
        self.assertTrue(row["email_change_pending_op"])
        self.assertFalse(self.close_failure(owner))
        self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook", **owner))

    def test_local_preparation_failure_cannot_clear_another_binding(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        self.assertFalse(self.close_failure(owner, self.first))
        self.assertTrue(self.close_failure(owner, self.second))
        row = records.snapshot_account(self.account_id)
        self.assertFalse(row.get("email_change_pending_op"))
        self.assertEqual(row["email"], self.first)
        self.assertNotIn("email_binding_version", row)

    def test_only_matching_begin_rejection_releases_pending_target(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        params = dict(**owner["execution_fence"], action="change_email.begin", request_id="first-begin")
        operation.record_remote_intent(**params, detail={"account_id": self.account_id})
        self.assertFalse(self.close_failure(owner, self.second))
        operation.record_remote_receipt(**params, outcome="rejected", detail={"response_observed": True})
        self.assertTrue(self.close_failure(owner, self.second))
        self.assertFalse(records.snapshot_account(self.account_id).get("email_change_pending_op"))

    def test_new_intent_cannot_use_old_rejection_or_lose_unknown_evidence(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        params = dict(**owner["execution_fence"], action="change_email.begin", request_id="initial")
        operation.record_remote_intent(**params, detail={"account_id": self.account_id})
        operation.record_remote_receipt(**params, outcome="rejected", detail={"response_observed": True})
        params["request_id"] = "later"
        operation.record_remote_intent(**params, detail={"account_id": self.account_id})
        self.assertFalse(self.close_failure(owner, self.second))
        operation.record_remote_receipt(**params, outcome="unknown", detail={"response_observed": False})
        self.assertFalse(self.close_failure(owner, self.second))
        self.assertTrue(self.close_failure(owner, self.second, pending=True))
        row = records.snapshot_account(self.account_id)
        self.assertTrue(row["email_change_pending_op"])
        self.assertEqual(row["email_change_status"], "request_unknown")
        self.assertEqual(row["email"], self.first)

    def test_legacy_unresolved_status_blocks_fresh_and_unowned_writes(self):
        owner = self.owner(self.first)
        for status in ("attention_required", "request_unknown"):
            with self.subTest(status=status):
                records.update_account(self.account_id, {"email_change_status": status})
                before = self.snapshot()
                self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook"))
                self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook", **owner))
                self.assertFalse(self.commit(self.second, {}))
                self.assertFalse(self.close_failure({}, self.second))
                self.assertEqual(before, self.snapshot())

    def test_not_dispatched_marker_cannot_authorize_confirmed_commit(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        params = dict(**owner["execution_fence"], action="change_email.verify", request_id=owner["verify_request_id"])
        operation.record_remote_intent(**params, detail={"account_id": self.account_id})
        operation.record_remote_receipt(**params, outcome="response_received", detail={
            "remote_result_confirmed": True, "mutation_submitted": False, "action_dispatched": False,
        })
        before = self.snapshot()
        self.assertFalse(self.commit(self.second, owner))
        self.assertFalse(self.close_failure(owner, self.second))
        self.assertEqual(before, self.snapshot())
