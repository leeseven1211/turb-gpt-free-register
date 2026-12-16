"""账号会话提交后的来源变化不得被预检跳过。"""
from core import db, operation_task_store
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import account_projection_observations as observations
from tests.storage_support.operations_registration_facts import registration_chain_task_id


class AccountSessionSourceFenceTests(OperationStoreFixture):
    def test_latest_account_deactivation_before_preflight_is_projected(self):
        account_id, job_id = self._seed_pending_registration()
        assert db.update_account_session('pending@example.com', 'first-isolated-session')
        task_id = registration_chain_task_id(job_id)
        assert operation_task_store.get_task(task_id)['target_status'] == 'account_available'
        with observations.change_account_before_session_projection(account_id):
            assert db.update_account_session('pending@example.com', 'second-isolated-session')
        actual = operation_task_store.get_task(task_id)['target_status']
        assert actual == 'deactivated', actual
