# -*- coding: utf-8 -*-
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from core.codex import oauth
from core.codex import workspace_policy


def _jwt(payload):
    encode = lambda value: base64.urlsafe_b64encode(
        json.dumps(value, separators=(",", ":")).encode("utf-8")
    ).decode("ascii").rstrip("=")
    return f"{encode({'alg': 'none'})}.{encode(payload)}.signature"


class CodexWorkspacePolicyTests(TestCase):
    def test_workspace_scope_is_reentrant_and_none_inherits_current_target(self):
        target = {
            "kind": "team",
            "workspace_id": "workspace-team",
            "team_id": "17",
            "name": "测试团队",
        }

        self.assertIsNone(workspace_policy.current_workspace_target())
        with workspace_policy.workspace_target_scope(target):
            self.assertEqual(target, workspace_policy.current_workspace_target())
            with workspace_policy.workspace_target_scope(None):
                self.assertEqual(target, workspace_policy.current_workspace_target())
            self.assertEqual(target, workspace_policy.current_workspace_target())
        self.assertIsNone(workspace_policy.current_workspace_target())

    def test_workspace_scoped_preserves_wrapped_and_provides_target_to_entry(self):
        target = {"kind": "personal", "workspace_id": "personal-1"}

        @workspace_policy.workspace_scoped
        def entry(*, workspace_target=None):
            return workspace_target, workspace_policy.current_workspace_target()

        self.assertEqual("entry", entry.__wrapped__.__name__)
        result = entry(workspace_target=target)
        self.assertEqual((target, target), result)

    def test_validate_credential_requires_exact_team_account_id(self):
        target = {
            "kind": "team",
            "workspace_id": "workspace-team",
            "team_id": "17",
            "name": "测试团队",
        }
        storage = {
            "type": "codex",
            "email": "member@example.test",
            "account_id": "workspace-team",
            "id_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "workspace-team",
                },
            }),
        }
        with workspace_policy.workspace_target_scope(target):
            self.assertTrue(
                workspace_policy.validate_codex_credential(
                    storage, "member@example.test"
                )
            )

    def test_validate_credential_rejects_team_account_id_mismatch(self):
        target = {
            "kind": "team",
            "workspace_id": "workspace-team",
            "team_id": "17",
            "name": "测试团队",
        }
        storage = {
            "type": "codex",
            "email": "member@example.test",
            "account_id": "personal-account",
            "id_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "personal-account",
                },
            }),
        }
        with workspace_policy.workspace_target_scope(target):
            with self.assertRaises(workspace_policy.CodexWorkspaceError) as caught:
                workspace_policy.validate_codex_credential(
                    storage, "member@example.test"
                )
        self.assertEqual("codex_workspace_mismatch", caught.exception.code)

    def test_validate_credential_rejects_conflicting_id_and_access_tokens(self):
        target = {
            "kind": "team",
            "workspace_id": "workspace-team",
            "team_id": "17",
            "name": "测试团队",
        }
        storage = {
            "type": "codex",
            "email": "member@example.test",
            "account_id": "workspace-team",
            "id_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "workspace-team",
                },
            }),
            "access_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "personal-account",
                },
            }),
        }
        with workspace_policy.workspace_target_scope(target):
            with self.assertRaises(workspace_policy.CodexWorkspaceError) as caught:
                workspace_policy.validate_codex_credential(
                    storage, "member@example.test"
                )
        self.assertEqual("codex_workspace_mismatch", caught.exception.code)

    def test_validate_credential_uses_access_token_when_id_token_has_no_account_id(self):
        target = {
            "kind": "team",
            "workspace_id": "workspace-team",
            "team_id": "17",
            "name": "测试团队",
        }
        storage = {
            "type": "codex",
            "email": "member@example.test",
            "account_id": "workspace-team",
            "id_token": _jwt({"email": "member@example.test"}),
            "access_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "workspace-team",
                },
            }),
        }
        with workspace_policy.workspace_target_scope(target):
            self.assertTrue(
                workspace_policy.validate_codex_credential(
                    storage, "member@example.test"
                )
            )

    def test_unknown_personal_target_requires_a_confirmed_personal_candidate(self):
        target = {"kind": "personal", "workspace_id": ""}
        storage = {
            "type": "codex",
            "email": "member@example.test",
            "account_id": "personal-account",
            "id_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "personal-account",
                },
            }),
        }
        with workspace_policy.workspace_target_scope(target):
            with self.assertRaises(workspace_policy.CodexWorkspaceError) as caught:
                workspace_policy.validate_codex_credential(
                    storage, "member@example.test"
                )
        self.assertEqual("codex_workspace_unconfirmed", caught.exception.code)

    def test_unknown_personal_target_accepts_only_confirmed_personal_candidate(self):
        target = {"kind": "personal", "workspace_id": ""}
        storage = {
            "type": "codex",
            "email": "member@example.test",
            "account_id": "personal-account",
            "id_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "personal-account",
                },
            }),
        }
        with workspace_policy.workspace_target_scope(target):
            workspace_policy.confirm_workspace_candidate(
                "personal-account", structure="personal"
            )
            self.assertTrue(
                workspace_policy.validate_codex_credential(
                    storage, "member@example.test"
                )
            )

    def test_save_codex_credential_rejects_before_database_write(self):
        target = {
            "kind": "team",
            "workspace_id": "workspace-team",
            "team_id": "17",
            "name": "测试团队",
        }
        storage = {
            "type": "codex",
            "email": "member@example.test",
            "account_id": "wrong-workspace",
            "id_token": _jwt({
                "email": "member@example.test",
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": "wrong-workspace",
                },
            }),
        }
        with TemporaryDirectory() as directory, patch.object(
            oauth, "_PROJECT_ROOT", Path(directory)
        ), patch.object(
            oauth, "_cfg", SimpleNamespace(CODEX_OUTPUT_DIRNAME="accounts")
        ), patch(
            "core.db.save_codex_credential_record"
        ) as save:
            with workspace_policy.workspace_target_scope(target):
                with self.assertRaises(workspace_policy.CodexWorkspaceError):
                    oauth.save_codex_credential(
                        storage, "member@example.test", "free"
                    )
        save.assert_not_called()


class CodexWorkspaceKernelPolicyTests(TestCase):
    def test_protocol_selects_exact_target_workspace_instead_of_first_item(self):
        kernel = __import__(
            "core.kernels.protocol.local.codex_oauth",
            fromlist=["_get_workspace_id"],
        )
        session = SimpleNamespace(
            session=SimpleNamespace(cookies=SimpleNamespace(jar=[], get=lambda _: None)),
            _codex_auth_session_payload={
                "workspaces": [
                    {"id": "team-first"},
                    {"id": "team-target"},
                ]
            },
        )
        context = oauth._protocol_execution_context()
        context = context.__class__(
            **{
                **context.__dict__,
                "current_workspace_target": lambda: {
                    "kind": "team",
                    "workspace_id": "team-target",
                    "team_id": "17",
                    "name": "目标团队",
                },
                "current_workspace_id": lambda _session: kernel._current_workspace_id(
                    context, _session
                ),
            }
        )
        with patch.object(context.clock, "monotonic", side_effect=[0.0, 0.0]):
            self.assertEqual("team-target", kernel._get_workspace_id(context, session))

    def test_protocol_unknown_personal_ignores_team_and_selects_personal_structure(self):
        kernel = __import__(
            "core.kernels.protocol.local.codex_oauth",
            fromlist=["_get_workspace_id"],
        )
        session = SimpleNamespace(
            session=SimpleNamespace(cookies=SimpleNamespace(jar=[], get=lambda _: None)),
            _codex_auth_session_payload={
                "workspaces": [
                    {"id": "known-team"},
                    {"id": "personal-candidate"},
                ],
            },
            _codex_personal_workspace_candidates=["personal-candidate"],
        )
        context = oauth._protocol_execution_context()
        context = context.__class__(
            **{
                **context.__dict__,
                "current_workspace_target": lambda: {
                    "kind": "personal",
                    "workspace_id": "",
                },
                "current_workspace_id": lambda _session: kernel._current_workspace_id(
                    context, _session
                ),
            }
        )
        with patch.object(context.clock, "monotonic", side_effect=[0.0, 0.0]):
            self.assertEqual(
                "personal-candidate", kernel._get_workspace_id(context, session)
            )

    def test_protocol_consent_payload_can_confirm_exact_target_workspace(self):
        session = SimpleNamespace(
            get_auth_navigate_headers=lambda **_: {},
            get=lambda *_args, **_kwargs: SimpleNamespace(
                url="https://auth.openai.com/sign-in-with-chatgpt/codex/consent",
                status_code=200,
                headers={},
                json=lambda: {
                    "page": {"type": "consent"},
                    "workspaces": [{"id": "team-target"}, {"id": "other-team"}],
                },
            ),
            session=SimpleNamespace(
                cookies=SimpleNamespace(jar=[], get=lambda _: None)
            ),
        )
        target = {
            "kind": "team",
            "workspace_id": "team-target",
            "team_id": "17",
            "name": "目标团队",
        }
        with workspace_policy.workspace_target_scope(target):
            self.assertEqual(
                ("workspace", "team-target"),
                oauth._follow_login_continue_step(
                    session, "/authorize/continue", "state"
                ),
            )
