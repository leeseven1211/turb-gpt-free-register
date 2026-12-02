"""Team 删除的接口、持久清理与任务互斥回归。"""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from threading import Event
from unittest.mock import patch

from flask import Flask

from core.storage import postgres, records
from core.storage.operations import store as operations
from core.storage.teams import repository
from core.teams import execution, service
from core.teams.errors import TeamError
from tests.support_pg import PostgresTestCase
from tests.teams.test_http_routes import _assert_response_contract
from webui.routes.teams import create_teams_blueprint


class TeamDeleteTests(PostgresTestCase):
    def setUp(self):
        from core import account_task_store
        schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        schema_patch.start()
        ready_patch.start()
        self.addCleanup(schema_patch.stop)
        self.addCleanup(ready_patch.stop)
        account_task_store.init()
        operations.reset_ready()
        operations.init()
        repository.init()
        self.accounts = self.seed(records.ACCOUNTS, [
            {"email": f"team-delete-{index}@example.test"} for index in range(3)
        ])
        app = Flask(__name__)
        app.register_blueprint(create_teams_blueprint(None))
        self.client = app.test_client()

    def bind(self, index=0, workspace="workspace-delete"):
        probe = repository.create_probe(manager_account_id=self.accounts[index])
        probe = repository.update_probe(probe["id"], status="success", workspaces=[{
            "workspace_id": workspace, "workspace_type": "team", "name": "删除测试",
            "role": "owner", "can_manage": True,
        }])
        bound = repository.bind_team(
            manager_account_id=self.accounts[index], workspace_id=workspace,
            probe_id=probe["id"], probe_revision=probe["revision"], planned_member_limit=3,
        )
        self.assertTrue(repository.get_probe(probe["id"]))
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {postgres.qualified('team_outbox')} SET status='completed' WHERE id=%s",
                         (bound["outbox"]["id"],))
        return bound["team"]

    def delete(self, team, *, revision=None, key="team-delete-request-0001"):
        return self.client.delete(f"/api/teams/{team['id']}",
                                  json={"expected_revision": team["revision"] if revision is None else revision},
                                  headers={"Idempotency-Key": key})

    def create_task(self, team, *, kind="team_sync", batch_id=None):
        return operations.create_runtime_task(
            task_type=kind, account_id=None, email="", team_id=team["id"],
            source_system="team_management", batch_id=batch_id,
            data={"team_id": team["id"], "workspace_id": team["workspace_id"]},
        )

    def test_delete_cleans_local_relations_and_preserves_accounts_and_operation_history(self):
        team = self.bind()
        other = self.bind(index=1, workspace="other-workspace")
        batch = operations.create_runtime_batch(batch_type="team_sync", title="批量同步测试", requested_count=1)
        task = self.create_task(team, batch_id=batch["id"])
        run_id = task["run"]["id"]
        operations.append_runtime_event(run_id, stage="queued", message="历史事件")
        operations.request_run_cancel(run_id)
        table = postgres.qualified
        with postgres.connect() as conn:
            invitation_id = conn.execute(
                f"INSERT INTO {table('team_invitations')} (team_id,target_key,account_id,active) "
                "VALUES (%s,'account:member',%s,FALSE) RETURNING id", (team["id"], self.accounts[2]),
            ).fetchone()[0]
            conn.execute(f"INSERT INTO {table('team_account_ownership')} (account_id,team_id,kind,invitation_id) "
                         "VALUES (%s,%s,'invitation',%s)", (self.accounts[2], team["id"], invitation_id))
            conn.execute(f"INSERT INTO {table('team_members')} (team_id,identity_key,account_id) "
                         "VALUES (%s,'account:member',%s)", (team["id"], self.accounts[2]))
            request_id = conn.execute(
                f"INSERT INTO {table('team_join_requests')} (team_id,status,requested_count,unique_count) "
                "VALUES (%s,'cancelled',1,1) RETURNING id", (team["id"],),
            ).fetchone()[0]
            conn.execute(f"INSERT INTO {table('team_join_request_items')} (request_id,ordinal,invitation_id) "
                         "VALUES (%s,0,%s)", (request_id, invitation_id))
            conn.execute(f"INSERT INTO {table('team_execution_receipts')} "
                         "(team_id,invitation_id,request_key,workspace_id,manager_account_id,"
                         "manager_revision,execution_fence,kind) VALUES (%s,%s,'delete-test',%s,%s,1,1,'member_verify')",
                         (team["id"], invitation_id, team["workspace_id"], self.accounts[0]))
        repository.put_auth_context(team["id"], self.accounts[0], workspace_id=team["workspace_id"],
                                    identity_ref="test", encrypted_context="test")
        history = operations.get_task(task["id"])
        self.assertTrue(history["events"])
        response = self.delete(team)
        self.assertEqual(200, response.status_code)
        self.assertEqual({"team_id": str(team["id"]), "deleted": True}, response.get_json()["data"])
        _assert_response_contract(response, "delete", f"/api/teams/{team['id']}")
        self.assertIsNone(repository.get_team(team["id"]))
        self.assertIsNotNone(repository.get_team(other["id"]))
        self.assertEqual(history, operations.get_task(task["id"]))
        for account_id in self.accounts:
            self.assertIsNotNone(records.get_row(records.ACCOUNTS, account_id))
        with postgres.connect() as conn:
            for name, column, identity in (
                ("team_members", "team_id", team["id"]),
                ("team_invitations", "team_id", team["id"]),
                ("team_join_requests", "team_id", team["id"]),
                ("team_join_request_items", "request_id", request_id),
                ("team_account_ownership", "team_id", team["id"]),
                ("team_auth_contexts", "team_id", team["id"]),
                ("team_execution_receipts", "team_id", team["id"]),
                ("team_outbox", "aggregate_id", team["id"]),
            ):
                with self.subTest(table=name):
                    self.assertEqual(0, conn.execute(
                        f"SELECT count(*) FROM {table(name)} WHERE {column}=%s", (identity,),
                    ).fetchone()[0])
            self.assertEqual(1, conn.execute(f"SELECT count(*) FROM {table('team_outbox')} WHERE aggregate_id=%s",
                                             (other["id"],)).fetchone()[0])
            self.assertEqual(1, conn.execute(f"SELECT count(*) FROM {table('operation_batch_items')} WHERE batch_id=%s",
                                             (batch["id"],)).fetchone()[0])
            self.assertEqual(2, conn.execute(f"SELECT count(*) FROM {table('team_binding_probes')}").fetchone()[0])

    def test_delete_replays_once_and_allows_rebinding_same_workspace(self):
        team = self.bind()
        first = self.delete(team)
        self.assertEqual(200, first.status_code)
        replacement = self.bind()
        self.assertNotEqual(team["id"], replacement["id"])
        self.assertEqual(first.get_json()["data"], self.delete(team).get_json()["data"])
        conflict = self.delete(team, revision=team["revision"] + 1)
        self.assertEqual(409, conflict.status_code)
        self.assertEqual("idempotency_conflict", conflict.get_json()["error"]["code"])
        missing = self.delete(team, key="team-delete-request-0002")
        self.assertEqual(404, missing.status_code)
        self.assertEqual("team_not_found", missing.get_json()["error"]["code"])
        self.assertIsNotNone(repository.get_team(replacement["id"]))

    def test_delete_requires_current_revision(self):
        team = self.bind()
        response = self.delete(team, revision=team["revision"] + 1)
        self.assertEqual(409, response.status_code)
        self.assertEqual("revision_conflict", response.get_json()["error"]["code"])
        self.assertEqual({"revision": team["revision"]}, response.get_json()["error"]["details"])
        self.assertIsNotNone(repository.get_team(team["id"]))

    def test_delete_rejects_unsupported_payload_and_requires_idempotency_key(self):
        team = self.bind()
        path = f"/api/teams/{team['id']}"
        for payload, code in (({}, "parameter_invalid"), ({"expected_revision": True}, "parameter_invalid"),
                              ({"expected_revision": 1, "force": True}, "field_not_supported")):
            response = self.client.delete(path, json=payload, headers={"Idempotency-Key": "team-delete-validation-1"})
            self.assertEqual(422, response.status_code)
            self.assertEqual(code, response.get_json()["error"]["code"])
            _assert_response_contract(response, "delete", path)
        response = self.client.delete(path, json={"expected_revision": 1})
        self.assertEqual(422, response.status_code)
        self.assertEqual("idempotency_key_required", response.get_json()["error"]["code"])
        self.assertIsNotNone(repository.get_team(team["id"]))

    def assert_active_delete_conflict(self, team):
        response = self.delete(team)
        self.assertEqual(409, response.status_code)
        self.assertEqual("team_active_tasks", response.get_json()["error"]["code"])
        _assert_response_contract(response, "delete", f"/api/teams/{team['id']}")
        self.assertIsNotNone(repository.get_team(team["id"]))

    def test_delete_waits_for_active_native_task(self):
        team = self.bind()
        task = self.create_task(team)
        self.assert_active_delete_conflict(team)
        operations.request_run_cancel(task["run"]["id"])
        self.assertEqual(200, self.delete(team).status_code)

    def test_delete_waits_for_unfinished_join_request(self):
        team = self.bind()
        repository.create_join_request(team["id"], targets=[{"account_id": self.accounts[1]}])
        self.assert_active_delete_conflict(team)

    def test_delete_waits_for_active_outbox_delivery(self):
        team = self.bind()
        repository.enqueue_outbox("team_sync", "team", team["id"], {"team_id": team["id"]}, dedupe_key="test")
        self.assert_active_delete_conflict(team)
        claimed, = repository.claim_outbox(kinds=["team_sync"])
        self.assert_active_delete_conflict(team)
        self.assertTrue(repository.complete_outbox(claimed["id"], claimed["lease_token"]))
        self.assertEqual(200, self.delete(team).status_code)

    def test_recovery_does_not_restart_interrupted_tasks_for_deleted_team(self):
        team = self.bind()
        task = self.create_task(team)
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='interrupted' WHERE id=%s",
                         (task["id"],))
            conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='interrupted' WHERE id=%s",
                         (task["run"]["id"],))
        history = operations.get_task(task["id"])
        self.assertEqual(200, self.delete(team).status_code)
        execution.reconcile_execution_projections(recover=True)
        self.assertEqual(history, operations.get_task(task["id"]))

    def test_projection_cleanup_holds_team_lock_before_updating_invitation(self):
        team = self.bind()
        task = self.create_task(team)
        operations.request_run_cancel(task["run"]["id"])
        with postgres.connect() as conn:
            conn.execute(f"INSERT INTO {postgres.qualified('team_invitations')} "
                         "(team_id,target_key,execution_status,last_run_id) VALUES (%s,'projection','queued',%s)",
                         (team["id"], task["run"]["id"]))
        started, release = Event(), Event()
        update = repository.update_invitation

        def delayed_update(*args, **kwargs):
            started.set()
            self.assertTrue(release.wait(timeout=10))
            return update(*args, **kwargs)

        with patch.object(repository, "update_invitation", side_effect=delayed_update):
            with ThreadPoolExecutor(max_workers=2) as executor:
                cleanup = executor.submit(execution.reconcile_execution_projections)
                self.assertTrue(started.wait(timeout=10))
                deleting = executor.submit(repository.delete_team, team["id"], expected_revision=team["revision"])
                try:
                    with self.assertRaises(TimeoutError):
                        deleting.result(timeout=0.2)
                finally:
                    release.set()
                self.assertEqual(1, cleanup.result(timeout=10))
                deleting.result(timeout=10)
        self.assertIsNone(repository.get_team(team["id"]))

    def test_delete_serializes_with_task_center_retry_before_reusing_history(self):
        for kind in ("team_sync", "team_reverify", "team_member_roles", "team_member_leave"):
            with self.subTest(task_type=kind):
                team = self.bind()
                task = self.create_task(team, kind=kind)
                operations.request_run_cancel(task["run"]["id"])
                history = operations.get_task(task["id"])
                started = Event()

                def retry():
                    started.set()
                    return execution.retry_task(history, request_key=f"team-delete-retry-{kind}")

                with ThreadPoolExecutor(max_workers=1) as executor:
                    with repository.transaction() as conn:
                        repository.get_team(team["id"], for_update=True, conn=conn)
                        pending = executor.submit(retry)
                        self.assertTrue(started.wait(timeout=5))
                        with self.assertRaises(TimeoutError):
                            pending.result(timeout=0.2)
                        repository.delete_team(team["id"], expected_revision=team["revision"], conn=conn)
                    with self.assertRaises(TeamError) as caught:
                        pending.result(timeout=5)
                self.assertEqual("team_not_found", caught.exception.code)
                self.assertEqual(404, caught.exception.status)
                self.assertEqual(history, operations.get_task(task["id"]))
