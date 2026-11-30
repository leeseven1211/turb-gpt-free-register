# -*- coding: utf-8 -*-
"""Team 加入父任务的固定子任务进度读模型回归。"""
from __future__ import annotations

import json

from unittest.mock import patch

from core import account_task_store, operation_task_store
from core.storage import postgres as postgres_store
from tests.support_pg import PostgresTestCase


class TeamChildProgressTests(PostgresTestCase):
    def setUp(self):
        self._legacy_schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self._legacy_ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        self._legacy_schema_patch.start()
        self._legacy_ready_patch.start()
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()

    def tearDown(self):
        self._legacy_ready_patch.stop()
        self._legacy_schema_patch.stop()

    def _set_parent_refs(self, parent_run_id, *, invite, accept=None):
        refs = {
            "team_id": 41,
            "invitation_id": 51,
            "intent_fence": 7,
            "invite_task_id": int(invite["id"]),
            "invite_run_id": int(invite["run"]["id"]),
        }
        if accept:
            refs.update(
                accept_task_id=int(accept["id"]),
                accept_run_id=int(accept["run"]["id"]),
            )
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET data=%s::jsonb WHERE id=%s",
                (json.dumps(refs), int(parent_run_id)),
            )

    def _parent(self):
        return operation_task_store.create_runtime_task(
            task_type="team_join",
            account_id=None,
            email="team-parent@example.test",
            trigger="test",
            team_id=41,
            data={"team_id": 41, "invitation_id": 51, "intent_fence": 7},
        )

    def _child(self, parent, task_type):
        return operation_task_store.create_runtime_task(
            task_type=task_type,
            account_id=None,
            email="team-child@example.test",
            trigger="test",
            team_id=41,
            parent_task_id=int(parent["id"]),
            data={
                "team_id": 41,
                "invitation_id": 51,
                "intent_fence": 7,
                "parent_run_id": int(parent["run"]["id"]),
            },
        )

    def test_parent_progress_contains_exact_invite_and_accept_child_runs(self):
        parent = self._parent()
        invite = self._child(parent, "team_invite")
        accept = self._child(parent, "team_accept")
        self._set_parent_refs(parent["run"]["id"], invite=invite, accept=accept)
        operation_task_store.append_runtime_event(
            int(invite["run"]["id"]), stage="invite", state="running", message="正在发送邀请"
        )
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET status='running', progress_stage='invite' WHERE id=%s",
                (int(invite["run"]["id"]),),
            )
        operation_task_store.finish_run(
            int(accept["run"]["id"]), status="failed", error="目标账号登录失败"
        )

        progress = operation_task_store.get_run_progress(
            int(parent["id"]), int(parent["run"]["id"])
        )

        children = progress["outcome"]["child_tasks"]
        self.assertEqual(
            {"team_invite", "team_accept"},
            {item["task_type"] for item in children},
        )
        invite_view = next(item for item in children if item["task_type"] == "team_invite")
        accept_view = next(item for item in children if item["task_type"] == "team_accept")
        self.assertTrue(invite_view["available"])
        self.assertEqual("running", invite_view["status"])
        self.assertEqual("invite", invite_view["current_stage"])
        self.assertEqual("failed", accept_view["status"])
        self.assertTrue(accept_view["error_info"])
        self.assertEqual(
            {
                "task_id",
                "run_id",
                "task_type",
                "status",
                "current_stage",
                "current_stage_label",
                "duration_ms",
                "started_at",
                "completed_at",
                "error_message",
                "error_info",
                "available",
            },
            set(invite_view) | set(accept_view),
        )

    def test_missing_or_misbound_child_is_narrow_unavailable_placeholder(self):
        parent = self._parent()
        invite = self._child(parent, "team_invite")
        self._set_parent_refs(parent["run"]["id"], invite=invite, accept=None)
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET data=jsonb_set(data, '{parent_run_id}', '999999'::jsonb) WHERE id=%s",
                (int(invite["run"]["id"]),),
            )

        progress = operation_task_store.get_run_progress(
            int(parent["id"]), int(parent["run"]["id"])
        )

        children = progress["outcome"]["child_tasks"]
        self.assertEqual(1, len(children))
        self.assertEqual("team_invite", children[0]["task_type"])
        self.assertFalse(children[0]["available"])
        self.assertEqual(
            {"task_id", "run_id", "task_type", "available"},
            set(children[0]),
        )

    def test_selected_historic_parent_run_reads_its_own_child_refs(self):
        parent = self._parent()
        first_invite = self._child(parent, "team_invite")
        self._set_parent_refs(parent["run"]["id"], invite=first_invite)
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_tasks')} "
                "SET data=jsonb_set(data, '{parent_run_id}', '999999'::jsonb) WHERE id=%s",
                (int(first_invite["id"]),),
            )
        operation_task_store.finish_run(int(parent["run"]["id"]), status="failed")
        second = operation_task_store.retry_runtime_task(int(parent["id"]))
        second_invite = self._child(
            {"id": parent["id"], "run": second},
            "team_invite",
        )
        self._set_parent_refs(second["id"], invite=second_invite)

        historic = operation_task_store.get_run_progress(
            int(parent["id"]), int(parent["run"]["id"])
        )
        current = operation_task_store.get_run_progress(
            int(parent["id"]), int(second["id"])
        )

        historic_child = historic["outcome"]["child_tasks"][0]
        current_child = current["outcome"]["child_tasks"][0]
        self.assertEqual(int(first_invite["run"]["id"]), historic_child["run_id"])
        self.assertTrue(historic_child["available"])
        self.assertEqual(int(second_invite["run"]["id"]), current_child["run_id"])
        self.assertTrue(current_child["available"])

    def test_revision_changes_when_selected_child_status_changes(self):
        parent = self._parent()
        invite = self._child(parent, "team_invite")
        self._set_parent_refs(parent["run"]["id"], invite=invite)

        queued = operation_task_store.get_run_progress(
            int(parent["id"]), int(parent["run"]["id"])
        )
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET status='running', progress_stage='invite' WHERE id=%s",
                (int(invite["run"]["id"]),),
            )
        running = operation_task_store.get_run_progress(
            int(parent["id"]), int(parent["run"]["id"])
        )

        self.assertNotEqual(queued["revision"], running["revision"])
        self.assertEqual(
            "running",
            next(
                item
                for item in running["outcome"]["child_tasks"]
                if item["task_type"] == "team_invite"
            )["status"],
        )

    def test_run_only_reference_keeps_unavailable_child_slot(self):
        parent = self._parent()
        invite = self._child(parent, "team_invite")
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET data=jsonb_set(data, '{invite_run_id}', to_jsonb(%s::bigint)) "
                "WHERE id=%s",
                (int(invite["run"]["id"]), int(parent["run"]["id"])),
            )

        progress = operation_task_store.get_run_progress(
            int(parent["id"]), int(parent["run"]["id"])
        )

        self.assertEqual(
            [{
                "task_id": None,
                "run_id": int(invite["run"]["id"]),
                "task_type": "team_invite",
                "available": False,
            }],
            progress["outcome"]["child_tasks"],
        )
