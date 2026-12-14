from core.auth.browser.password_recovery import PasswordRecoverySession
from core.storage.accounts import password_recovery as recovery_store

"""协议改密沿用已配置的刷新驱动，不因局部变量缺失而失败。"""




class PasswordRecoverySessionContractTestsCases1:
    def test_confirm_returns_password_and_updates_checkpoint_state(self):
        session = PasswordRecoverySession(**self.owner)
        self.assertFalse(session.resume())
        candidate = session.prepare(lambda: "Candidate-pass-42")
        session.mark_started()
        confirmed_password = session.confirm("password_change_response")
        self.assertEqual(candidate, confirmed_password)
        self.assertEqual("confirmed", session.checkpoint.state)
        self.assertIsNone(recovery_store.resume_password_recovery(**self.owner))
