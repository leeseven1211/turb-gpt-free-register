"""成员操作阶段仅在实际认证、远端回执与本地写回边界闭合。"""
from unittest.mock import patch

from core.teams import execution_common
from core.operations import task_gateway
from core.operations.runtime import OperationCancelled
from core.storage.operations import store as operations
from core.teams.errors import TeamError
from tests.support_pg import PostgresTestCase
from tests.teams import test_member_leaves as leaves
from tests.teams import test_member_roles as roles


def _states(task, stage):
    return [event["event_type"].removeprefix("stage.") for event in operations.list_task_events(
        task["id"], run_id=task["last_run_id"], limit=1000,
    )["items"] if event.get("stage") == stage and event.get("event_type", "").startswith("stage.")]


class MemberLeavePhaseReportingTests(PostgresTestCase):
    setUp = leaves.TeamMemberLeaveTests.setUp
    tearDown = leaves.TeamMemberLeaveTests.tearDown
    bind = leaves.TeamMemberLeaveTests.bind
    run_task = leaves.TeamMemberLeaveTests.run_task
    ready = leaves.TeamMemberLeaveTests.ready
    child = leaves.TeamMemberLeaveTests.child
    team_members = leaves.TeamMemberLeaveTests.team_members
    submit = leaves.TeamMemberLeaveTests.submit
    drive = leaves.TeamMemberLeaveTests.drive

    def test_confirmed_leave_closes_each_entered_phase(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = leaves._LeaveRemote()
        self.assertEqual("success", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_leave")
        for stage in ("member_auth", "state_check", "member_leave", "persist"):
            self.assertEqual(["running", "success"], _states(child, stage), stage)
        self.assertEqual([self.accounts[1]], remote.calls)

    def test_unknown_leave_keeps_remote_phase_failed_and_does_not_enter_persist(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = leaves._LeaveRemote()
        remote.unknown.add(self.accounts[1])
        self.assertEqual("failed", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_leave")
        for stage in ("member_auth", "state_check"):
            self.assertEqual(["running", "success"], _states(child, stage), stage)
        self.assertEqual(["running", "failed"], _states(child, "member_leave"))
        self.assertEqual([], _states(child, "persist"))
        self.assertEqual("joined", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])

    def test_already_left_closes_read_check_and_records_unsent_leave_as_skipped(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = leaves._LeaveRemote()
        remote.already_left.add(self.accounts[1])
        self.assertEqual("success", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_leave")
        self.assertEqual(["running", "success"], _states(child, "member_auth"))
        self.assertEqual(["running", "success"], _states(child, "state_check"))
        self.assertEqual(["skipped"], _states(child, "member_leave"))
        self.assertEqual(["running", "success"], _states(child, "persist"))
        run = operations.get_run(child["last_run_id"])
        self.assertEqual("read", run["data"]["remote_intent"]["kind"])

    def test_invalid_leave_receipt_cannot_confirm_remote_leave(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = leaves._LeaveRemote()
        original = remote.leave_workspace

        def leave_workspace(*args, **kwargs):
            return {**original(*args, **kwargs), "verified": False}

        remote.leave_workspace = leave_workspace
        self.assertEqual("failed", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_leave")
        self.assertEqual(["running", "failed"], _states(child, "member_leave"))
        self.assertEqual([], _states(child, "persist"))
        self.assertEqual("joined", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])

    def test_local_writeback_failure_keeps_confirmed_leave_success(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = leaves._LeaveRemote()
        with patch.object(self.store, "apply_member_leave_receipt", side_effect=TeamError(
            "team_store_unavailable", "测试写回暂不可用", retryable=True,
        )):
            self.assertEqual("failed", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_leave")
        self.assertEqual(["running", "success"], _states(child, "member_leave"))
        self.assertEqual(["running", "failed"], _states(child, "persist"))
        self.assertEqual("joined", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])

    def test_reused_receipt_skips_current_remote_work_and_only_enters_persist(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        remote = leaves._LeaveRemote()
        self.assertEqual("success", self.drive(submitted, remote)["status"])
        repeated = self.submit(team, [members["user-1"]], key="phase-leave-repeat-request-0001")
        self.assertEqual("success", self.drive(repeated, remote)["status"])
        child = self.child(int(repeated["task_id"]), "team_member_leave")
        for stage in ("member_auth", "state_check", "member_leave"):
            self.assertEqual(["skipped"], _states(child, stage), stage)
        self.assertEqual(["running", "success"], _states(child, "persist"))
        self.assertEqual([self.accounts[1]], remote.calls)

    def test_new_diagnostic_write_failure_does_not_change_leave_business_result(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        original = task_gateway.OperationHandlerContext.report

        def report(context, **event):
            if event.get("stage") == "member_auth" and event.get("state") == "success":
                raise RuntimeError("测试新增诊断暂不可写")
            return original(context, **event)

        remote = leaves._LeaveRemote()
        with patch.object(task_gateway.OperationHandlerContext, "report", report):
            self.assertEqual("success", self.drive(submitted, remote)["status"])
        self.assertEqual([self.accounts[1]], remote.calls)
        self.assertEqual("left", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])

    def test_auth_phase_control_signal_stops_before_remote_leave(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        self.run_task("team_member_leave", int(submitted["run_id"]))
        child = self.child(int(submitted["task_id"]), "team_member_leave")
        original = task_gateway.OperationHandlerContext.report

        def report(context, **event):
            if event.get("stage") == "member_auth" and event.get("state") == "success":
                raise OperationCancelled("测试认证阶段收到取消")
            return original(context, **event)

        remote = leaves._LeaveRemote()
        with patch.object(execution_common, "remote_adapter", return_value=remote), patch.object(
            task_gateway.OperationHandlerContext, "report", report,
        ):
            self.assertEqual("cancelled", self.run_task("team_member_leave", child["last_run_id"])["status"])
        run = operations.get_run(child["last_run_id"])
        self.assertNotIn("remote_intent", run["data"])
        self.assertEqual("joined", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])

    def test_confirmed_remote_diagnostic_cancellation_keeps_leave_writeback(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["user-1"]])
        original = task_gateway.OperationHandlerContext.report
        interrupted = []

        def report(context, **event):
            if event.get("stage") == "persist" and event.get("state") == "running":
                interrupted.append(context.run_id)
                raise OperationCancelled("测试远端退出已确认后的新增诊断取消异常")
            return original(context, **event)

        remote = leaves._LeaveRemote()
        with patch.object(task_gateway.OperationHandlerContext, "report", report):
            self.assertEqual("success", self.drive(submitted, remote)["status"])
        self.assertEqual(1, len(interrupted))
        self.assertEqual([self.accounts[1]], remote.calls)
        self.assertEqual("left", self.store.get_member(team["id"], members["user-1"]["id"])["membership_state"])


class MemberRolePhaseReportingTests(PostgresTestCase):
    setUp = roles.TeamMemberRoleTests.setUp
    tearDown = roles.TeamMemberRoleTests.tearDown
    bind = roles.TeamMemberRoleTests.bind
    run_task = roles.TeamMemberRoleTests.run_task
    ready = roles.TeamMemberRoleTests.ready
    child = roles.TeamMemberRoleTests.child
    team_members = roles.TeamMemberRoleTests.team_members
    submit = roles.TeamMemberRoleTests.submit
    drive = roles.TeamMemberRoleTests.drive

    def test_verified_role_receipt_closes_remote_phases_before_local_persist(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["external-one"]])
        remote = roles._RoleRemote(members)
        self.assertEqual("success", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_roles")
        for stage in ("manager_verify", "state_check", "role_change", "persist"):
            self.assertEqual(["running", "success"], _states(child, stage), stage)
        self.assertEqual(["external-one"], remote.calls)

    def test_unconfirmed_role_does_not_promote_remote_phases_to_success(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["external-one"]])
        remote = roles._RoleRemote(members)
        original = remote.change_member_role

        def change_member_role(*args):
            return {**original(*args), "verified": False}

        remote.change_member_role = change_member_role
        self.assertEqual("failed", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_roles")
        for stage in ("manager_verify", "state_check"):
            self.assertEqual(["running"], _states(child, stage), stage)
        self.assertEqual(["running", "failed"], _states(child, "role_change"))
        self.assertEqual([], _states(child, "persist"))
        self.assertEqual("member", self.store.get_member(team["id"], members["external-one"]["id"])["role"])

    def test_local_role_writeback_failure_does_not_erase_confirmed_remote_phases(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["external-one"]])
        remote = roles._RoleRemote(members)
        with patch.object(self.store, "apply_member_role_receipt", side_effect=TeamError(
            "team_store_unavailable", "测试角色写回暂不可用", retryable=True,
        )):
            self.assertEqual("failed", self.drive(submitted, remote)["status"])
        child = self.child(int(submitted["task_id"]), "team_member_roles")
        for stage in ("manager_verify", "state_check", "role_change"):
            self.assertEqual(["running", "success"], _states(child, stage), stage)
        self.assertEqual(["running", "failed"], _states(child, "persist"))
        self.assertEqual(["external-one"], remote.calls)

    def test_new_role_diagnostic_failure_preserves_business_writeback(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["external-one"]])
        original = task_gateway.OperationHandlerContext.report

        def report(context, **event):
            if event.get("stage") == "persist" and event.get("state") == "running":
                raise RuntimeError("测试新增角色诊断暂不可写")
            return original(context, **event)

        remote = roles._RoleRemote(members)
        with patch.object(task_gateway.OperationHandlerContext, "report", report):
            self.assertEqual("success", self.drive(submitted, remote)["status"])
        self.assertEqual(["external-one"], remote.calls)
        self.assertEqual("admin", self.store.get_member(team["id"], members["external-one"]["id"])["role"])

    def test_confirmed_remote_diagnostic_cancellation_keeps_role_writeback(self):
        team, members = self.team_members()
        submitted = self.submit(team, [members["external-one"]])
        original = task_gateway.OperationHandlerContext.report
        interrupted = []

        def report(context, **event):
            if event.get("stage") == "persist" and event.get("state") == "running":
                interrupted.append(context.run_id)
                raise OperationCancelled("测试远端角色已确认后的新增诊断取消异常")
            return original(context, **event)

        remote = roles._RoleRemote(members)
        with patch.object(task_gateway.OperationHandlerContext, "report", report):
            self.assertEqual("success", self.drive(submitted, remote)["status"])
        self.assertEqual(1, len(interrupted))
        self.assertEqual(["external-one"], remote.calls)
        self.assertEqual("admin", self.store.get_member(team["id"], members["external-one"]["id"])["role"])
