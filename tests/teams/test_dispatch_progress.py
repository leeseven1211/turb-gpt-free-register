"""两个新工作区通过同一调度器完成加入，远端响应由内存夹具提供。"""
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cryptography.fernet import Fernet
from psycopg.errors import LockNotAvailable

from core.teams import execution_common
from core.operations import run_log, settlement, task_gateway
from core.operations.runtime import OperationAccountDeactivated
from core.runtime import process
from core.runtime.composition import ComponentHooks, RuntimeController
from core.runtime.context import RuntimeContext
from core.runtime.manifest import COMPONENTS
from core.storage import records
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as team_tests
from tests.storage_support import other_records


class _Workspaces:
    def __init__(self, emails):
        self.emails = emails
        self.invitations = {}
        self.members = {}

    def snapshot(self, manager_account_id, workspace_id):
        members = [{"email": self.emails[manager_account_id], "role": "owner"}]
        if workspace_id in self.members:
            members.append({"email": self.emails[self.members[workspace_id]], "role": "member"})
        invitations = []
        if workspace_id in self.invitations and workspace_id not in self.members:
            invitations.append(self.invitations[workspace_id])
        return {"workspace": {"id": workspace_id}, "members": members, "invitations": invitations,
                "members_complete": True, "invitations_complete": True, "purchased_seats": 2}

    def invite(self, manager_account_id, workspace_id, email):
        assert workspace_id == f"workspace-{manager_account_id}" and workspace_id not in self.invitations
        receipt = {"workspace_id": workspace_id, "email": email, "invitation_state": "pending",
                   "remote_invitation_id": f"invite-{workspace_id}"}
        self.invitations[workspace_id] = receipt
        return receipt

    def accept(self, account_id, workspace_id, invitation):
        assert self.invitations[workspace_id]["email"] == self.emails[account_id]
        assert workspace_id not in self.members
        self.members[workspace_id] = account_id
        return {"workspace_id": workspace_id, "invitation_state": "accepted"}

    def verify_member(self, account_id, workspace_id):
        return {"workspace_id": workspace_id, "joined": self.members.get(workspace_id) == account_id,
                "member": {"remote_user_id": f"user-{account_id}", "role": "member"},
                "auth_context": {"workspace_id": workspace_id, "account_id": account_id,
                                 "email": self.emails[account_id]}}


class TeamDispatchProgressTests(PostgresTestCase):
    setUp = team_tests.TeamExecutionTests.setUp
    tearDown = team_tests.TeamExecutionTests.tearDown

    def test_accept_execution_fence_allows_snapshot_invitation_account_fk_check(self):
        team = team_tests.TeamExecutionTests.bind(self)
        member = self.accounts[1]
        email = "execution-1@example.test"
        request = self.store.create_join_request(
            team["id"], targets=[{"account_id": member, "email_snapshot": email}],
        )
        item = self.store.accept_join_item(team["id"], request["id"], 0)
        self.assertEqual("accepted", item["acceptance_status"])
        created = operations.create_runtime_task(
            source_system=self.execution.SOURCE_SYSTEM, task_type="team_accept",
            account_id=member, email=email,
        )
        run_id = created["run"]["id"]
        execution_id = "fixture-accept"
        self.assertEqual("running", operations.claim_run(
            run_id, execution_id=execution_id, worker_pid=os.getpid(),
        )["status"])
        lease_token = operations.acquire_account_lease(account_id=member, run_id=run_id)
        self.assertTrue(lease_token)
        self.addCleanup(operations.release_account_lease, run_id, lease_token)
        context = SimpleNamespace(account_id=member, execution_fence={
            "run_id": run_id, "execution_id": execution_id, "lease_token": lease_token,
        })

        with self.store.transaction() as accept_transaction:
            self.execution._validate_gateway_fence(context, accept_transaction)
            # 单次修改远端 ID 不触发对未变化的账号外键重新取锁。
            with self.store.transaction() as first_observation, first_observation.cursor() as cur:
                cur.execute("SET LOCAL lock_timeout = '1s'")
                cur.execute(
                    f"UPDATE {self.store.table('team_invitations')} SET remote_invitation_id=%s WHERE id=%s",
                    ("initial-remote-invite", item["invitation_id"]),
                )
            # 真实快照会先清理缺项计数，再更新同一邀请的事实。
            with self.store.transaction() as sync_transaction, sync_transaction.cursor() as cur:
                cur.execute("SET LOCAL lock_timeout = '1s'")
                self.store.apply_sync_snapshot(
                    team["id"], workspace_id=team["workspace_id"],
                    manager_account_id=team["manager_account_id"], manager_revision=team["manager_revision"],
                    invitations=[{"email": email, "remote_invitation_id": "observed-remote-invite"}],
                    invitations_complete=True, conn=sync_transaction,
                )
            account_table = records._qualified(records.ACCOUNTS)
            for statement, params in (
                (f"UPDATE {account_table} SET data=data || %s::jsonb WHERE id=%s",
                 ('{"account_status":"deactivated"}', member)),
                (f"DELETE FROM {account_table} WHERE id=%s", (member,)),
            ):
                with self.assertRaises(LockNotAvailable), self.store.transaction() as change:
                    with change.cursor() as cur:
                        cur.execute("SET LOCAL lock_timeout = '250ms'")
                        cur.execute(statement, params)
        saved = self.store.get_invitation(team["id"], item["invitation_id"])
        self.assertEqual("observed-remote-invite", saved["remote_invitation_id"])
        self.assertEqual("pending", saved["invitation_state"])
        self.assertTrue(other_records.update_account( member, {"account_status": "deactivated"}))
        with self.assertRaises(OperationAccountDeactivated), self.store.transaction() as later:
            self.execution._validate_gateway_fence(context, later)

    def test_two_teams_confirm_members_through_shared_dispatch(self):
        logs = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", logs))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", logs / "tasks"))
        self.enterContext(patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}))
        context = RuntimeContext("worker")
        hooks = {spec.name: ComponentHooks(lambda ctx: None, lambda ctx, budget: True) for spec in COMPONENTS}
        runtime = RuntimeController(context, hooks, owner=Mock(**{"close.return_value": True}))
        runtime.start()
        self.addCleanup(runtime.stop)
        self.enterContext(patch.object(process, "_RUNTIME", runtime))
        self.assertTrue(settlement.start_runtime(admission=context.admission))

        emails = {account: f"execution-{index}@example.test" for index, account in enumerate(self.accounts)}
        remote = _Workspaces(emails)
        self.enterContext(patch.object(execution_common, "remote_adapter", return_value=remote))
        requests = []
        self.execution.ensure_outbox_drain()
        for manager, member in (self.accounts[:2], self.accounts[2:]):
            workspace = f"workspace-{manager}"
            probe = self.store.create_probe(manager_account_id=manager)
            probe = self.store.update_probe(probe["id"], status="success", stage="complete", workspaces=[{
                "workspace_id": workspace, "workspace_type": "team", "role": "owner", "can_manage": True,
                "capabilities": {"read_members": True, "read_invitations": True, "invite_members": True},
                "purchased_seats": 2,
            }])
            team = self.store.bind_team(manager_account_id=manager, workspace_id=workspace,
                                        probe_id=probe["id"], probe_revision=probe["revision"],
                                        planned_member_limit=2)["team"]
            request = self.store.create_join_request(
                team["id"], targets=[{"account_id": member, "email_snapshot": emails[member]}],
                task_factory=self.execution.enqueue_operation,
            )
            requests.append((team, member, request))

        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            task_gateway.dispatch_registered_once()
            statuses = [operations.get_run(request["run_id"])["status"] for _, _, request in requests]
            if statuses == ["success", "success"]:
                break
            time.sleep(.05)
        self.assertEqual(["success", "success"], statuses)
        for team, member, request in requests:
            item, = self.store.list_join_items(team["id"], request["id"])["items"]
            invitation = self.store.get_invitation(team["id"], item["invitation_id"])
            self.assertEqual("joined", invitation["membership_state"])
            self.assertTrue(invitation["local_saved"])
            self.assertEqual(member, remote.members[team["workspace_id"]])
