"""Team 受限领域能力；连接只供存储内部复用。"""


class TeamWrites:
    def accept_join_item(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.accept_join_item(*args, conn=self._db, **kwargs)

    def apply_member_leave_receipt(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.apply_member_leave_receipt(*args, conn=self._db, **kwargs)

    def apply_member_remove_receipt(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.apply_member_remove_receipt(*args, conn=self._db, **kwargs)

    def apply_member_role_receipt(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.apply_member_role_receipt(*args, conn=self._db, **kwargs)

    def apply_sync_snapshot(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.apply_sync_snapshot(*args, conn=self._db, **kwargs)

    def bind_team(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.bind_team(*args, conn=self._db, **kwargs)

    def complete_outbox(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.complete_outbox(*args, conn=self._db, **kwargs)

    def create_join_request(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.create_join_request(*args, conn=self._db, **kwargs)

    def create_probe(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.create_probe(*args, conn=self._db, **kwargs)

    def create_retry_join_request(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.create_retry_join_request(*args, conn=self._db, **kwargs)

    def delete_team(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.delete_team(*args, conn=self._db, **kwargs)

    def enqueue_outbox(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.enqueue_outbox(*args, conn=self._db, **kwargs)

    def patch_team(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.patch_team(*args, conn=self._db, **kwargs)

    def prepare_external_invitation(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.prepare_external_invitation(*args, conn=self._db, **kwargs)

    def put_auth_context(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.put_auth_context(*args, conn=self._db, **kwargs)

    def request_receipt(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.request_receipt(*args, conn=self._db, **kwargs)

    def reserve_capacity(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.reserve_capacity(*args, conn=self._db, **kwargs)

    def save_execution_receipt(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.save_execution_receipt(*args, conn=self._db, **kwargs)

    def save_request_receipt(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.save_request_receipt(*args, conn=self._db, **kwargs)

    def signal_change(self, *args, **kwargs):
        from core.storage.teams import notifications as storage
        return storage.signal_change(self._db, *args, **kwargs)

    def start_invitation_execution(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.start_invitation_execution(*args, conn=self._db, **kwargs)

    def update_invitation(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.update_invitation(*args, conn=self._db, **kwargs)

    def update_join_request(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.update_join_request(*args, conn=self._db, **kwargs)

    def update_probe(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.update_probe(*args, conn=self._db, **kwargs)

    def update_team_observation(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.update_team_observation(*args, conn=self._db, **kwargs)

    def update_team_runtime(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.update_team_runtime(*args, conn=self._db, **kwargs)
