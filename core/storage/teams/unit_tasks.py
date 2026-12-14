"""Team 受限领域能力；连接只供存储内部复用。"""


class TeamTasks:
    def attach_join_batch(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.attach_join_batch(self._db, *args, **kwargs)

    def create_runtime_batch(self, *args, **kwargs):
        from core.storage.operations import store as storage
        return storage.create_runtime_batch(*args, conn=self._db, **kwargs)

    def find_active_action(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.find_active_action(self._db, *args, **kwargs)

    def get_current_run_with_task_lock(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.get_current_run_with_task_lock(self._db, *args, **kwargs)

    def join_result_rows(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.join_result_rows(self._db, *args, **kwargs)

    def lock_finished_invitation_runs(self, *args, **kwargs):
        from core.storage.teams import execution_projection as storage
        return storage.lock_finished_invitation_runs(self._db, *args, **kwargs)

    def lock_interrupted_tasks(self, *args, **kwargs):
        from core.storage.teams import execution_projection as storage
        return storage.lock_interrupted_tasks(self._db, *args, **kwargs)

    def lock_join_invitation(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.lock_join_invitation(self._db, *args, **kwargs)

    def lock_parent_runs(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.lock_parent_runs(self._db, *args, **kwargs)

    def lock_task_batch(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.lock_task_batch(self._db, *args, **kwargs)

    def read_cancellation_family(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.read_cancellation_family(self._db, *args, **kwargs)

    def read_member_runs(self, *args, **kwargs):
        from core.storage.teams import member_actions as storage
        return storage.read_member_runs(self._db, *args, **kwargs)

    def request_run_cancel(self, *args, **kwargs):
        from core.storage.operations import store as storage
        return storage.request_run_cancel(*args, conn=self._db, **kwargs)

    def retry_runtime_task(self, *args, **kwargs):
        from core.storage.operations import store as storage
        return storage.retry_runtime_task(*args, conn=self._db, **kwargs)

    def settle_terminal_projections(self, *args, **kwargs):
        from core.storage.teams import execution_projection as storage
        return storage.settle_terminal_projections(self._db, *args, **kwargs)

    def write_sync_batch_items(self, *args, **kwargs):
        from core.storage.teams import execution_tasks as storage
        return storage.write_sync_batch_items(self._db, *args, **kwargs)
