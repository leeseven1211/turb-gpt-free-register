"""Sub2API 远端删除与手动恢复的隔离存储回归。"""



from core.storage import sub2api as store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import sub2api_job_state
from tests.storage_support import integration_private_facts


from tests.integrations.sub2api_associations_disconnection_cases import Sub2ApiAssociationsDisconnectionCases
from tests.integrations.sub2api_associations_recovery_cases import Sub2ApiAssociationsRecoveryCases

class Sub2ApiAssociationTests(Sub2ApiAssociationsDisconnectionCases, Sub2ApiAssociationsRecoveryCases, PostgresTestCase):
    def setUp(self):
        self.backend = "fixture-backend"
        self.email = "association@example.test"
        self.filename = "codex-association.json"
        self.account_id = record_fixtures.create_account( {"email": self.email})
        self.content = {"email": self.email, "account_id": "fixture-openai", "user_id": "fixture-member",
                        "access_token": "fixture"}
        self.credential_id = record_fixtures.create_codex_credential(

            {"email": self.email, "filename": self.filename, "content": self.content},
        )
        self.generation = store.credential_generation(self.content)

    def _queue(self, targets=None, *, backend=None, trigger="sub2api_monitor", generation=None):
        rows = store.queue(
            self.filename, backend=backend or self.backend, email=self.email, account_id=self.account_id,
            credential_id=self.credential_id, generation=generation or self.generation,
            remote_account_ids=targets, trigger=trigger,
        )
        # 本组验证已有绑定的断联/恢复；未核验指定目标的拒绝由 workspace 回归覆盖。
        for row in rows:
            if row["remote_account_id"] and not row.get("credential_scope"):
                scope = {"email": self.email, "account_id": self.content["account_id"],
                         "user_id": self.content["user_id"]}
                self._set_job(row, values={"credential_scope": scope})
                row["credential_scope"] = scope
        return rows

    def _confirm(self, target, *, backend=None):
        return store.confirm_sync(
            credential_id=self.credential_id, backend=backend or self.backend,
            generation=self.generation, remote_account_id=target, count_upload=True,
        )

    def _disconnect(self, target=318, **kwargs):
        return integration_private_facts.sub2api_disconnect_target(
            self.credential_id, self.backend, target, generation=self.generation, **kwargs,
        )

    def _policy(self, backend=None):
        return integration_private_facts.sub2api_association_policy(self.credential_id, backend or self.backend)

    def _set_job(self, job, *, values):
        sub2api_job_state.set_job_fields(job["id"], values, encode_json=True)
