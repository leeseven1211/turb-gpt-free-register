"""CancellationTokenTests：durable_failure 场景，沿用原测试类收集与夹具。"""
from core.operations.runtime import CancellationToken, OperationCancelled


class CodexOperationSemanticsDurableFailureCases:
    def test_cancellation_is_cooperative_and_scoped_to_run(self):
        requested = {12: False}
        token = CancellationToken(12, "token-12", lambda run_id, _token: requested[run_id], poll_interval=0)
        token.checkpoint()
        requested[12] = True
        with self.assertRaises(OperationCancelled):
            token.checkpoint()
