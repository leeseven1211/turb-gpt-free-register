"""Team 受限领域能力；连接只供存储内部复用。"""


class TeamReads:
    def account_refs(self, *args, **kwargs):
        from core.storage.teams import candidates as storage
        return storage.account_refs(*args, conn=self._db, **kwargs)

    def candidate_page(self, *args, **kwargs):
        from core.storage.teams import candidates as storage
        return storage.candidate_page(*args, conn=self._db, **kwargs)

    def find_candidate_accounts(self, *args, **kwargs):
        from core.storage.teams import candidates as storage
        return storage.find_candidate_accounts(*args, conn=self._db, **kwargs)

    def get_account_states(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.get_account_states(*args, conn=self._db, **kwargs)

    def get_capacity(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.get_capacity(*args, conn=self._db, **kwargs)

    def get_consuming_request(self, *args, **kwargs):
        from core.storage.teams import selection as storage
        return storage.get_consuming_request(self._db, *args, **kwargs)

    def get_fixed_accounts(self, *args, **kwargs):
        from core.storage.teams import selection as storage
        return storage.get_fixed_accounts(self._db, *args, **kwargs)

    def get_invitation(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.get_invitation(*args, conn=self._db, **kwargs)

    def get_join_request(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.get_join_request(*args, conn=self._db, **kwargs)

    def get_member(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.get_member(*args, conn=self._db, **kwargs)

    def get_probe(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.get_probe(*args, conn=self._db, **kwargs)

    def get_selection(self, *args, **kwargs):
        from core.storage.teams import selection as storage
        return storage.get_selection(self._db, *args, **kwargs)

    def get_team(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.get_team(*args, conn=self._db, **kwargs)

    def list_invitations(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.list_invitations(*args, conn=self._db, **kwargs)

    def list_join_items(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.list_join_items(*args, conn=self._db, **kwargs)

    def list_members(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.list_members(*args, conn=self._db, **kwargs)

    def list_teams(self, *args, **kwargs):
        from core.storage.teams import repository as storage
        return storage.list_teams(*args, conn=self._db, **kwargs)

    def preflight_accounts(self, *args, **kwargs):
        from core.storage.teams import selection as storage
        return storage.preflight_accounts(self._db, *args, **kwargs)

    def snapshot(self, *args, **kwargs):
        from core.storage.teams import preview as storage
        return storage.snapshot(*args, conn=self._db, **kwargs)
