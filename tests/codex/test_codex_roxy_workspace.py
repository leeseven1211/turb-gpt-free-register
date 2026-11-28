"""Roxy Codex OAuth 工作区选择回归测试。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.codex.roxy import oauth as roxy_oauth
from core.codex import workspace_policy
from core.kernels.browser.roxy import codex_oauth as browser_kernel


def _execution():
    return roxy_oauth._browser_execution_context()


class _PlaywrightScannerDriver:
    def __init__(self, page):
        self.page = page

    def execute_script(self, script, *args):
        assert not args
        return self.page.evaluate(
            """({script}) => {
                const value = new Function(script)();
                if (!value) return value;
                return {
                    page_visible: value.page_visible,
                    workspace_panel: value.workspace_panel,
                    workspace_ui: value.workspace_ui,
                    candidates: (value.candidates || []).map(candidate => ({
                        ...candidate,
                        element: candidate.element ? {
                            tagName: candidate.element.tagName,
                            id: candidate.element.id,
                        } : null,
                    })),
                };
            }""",
            {"script": script},
        )


def test_workspace_candidate_scan_uses_real_dom_semantics():
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as runtime:
        if not runtime.chromium.executable_path:
            pytest.skip("本机未安装隔离 Chromium 测试运行时")
        browser = runtime.chromium.launch(headless=True)
        page = browser.new_page()
        driver = _PlaywrightScannerDriver(page)
        fixtures = {
            "visible_radio_label": (
                '<h1>Choose a workspace</h1>'
                '<input id="p" type="radio" name="workspace" value="personal-id" checked>'
                '<label for="p">Personal</label>'
                '<input id="t" type="radio" name="workspace" value="team-id">'
                '<label for="t">Target team</label>'
            ),
            "hidden_radio_label": (
                '<h1>Choose a workspace</h1>'
                '<input hidden id="p" type="radio" name="workspace" value="personal-id" checked>'
                '<label for="p">Personal</label>'
                '<input hidden id="t" type="radio" name="workspace" value="team-id">'
                '<label for="t">Target team</label>'
            ),
            "wrapped_radio_label": (
                '<h1>Choose a workspace</h1>'
                '<label><input hidden type="radio" name="workspace" value="personal-id" checked>Personal</label>'
                '<label><input hidden type="radio" name="workspace" value="team-id">Target team</label>'
            ),
            "role_radio_button": (
                '<h1>Choose a workspace</h1>'
                '<button role="radio" data-workspace-id="personal-id" aria-checked="true">Personal</button>'
                '<button role="radio" data-workspace-id="team-id" aria-checked="false">Target team</button>'
            ),
            "container_role_radio_button": (
                '<h1>Choose a workspace</h1><div data-testid="workspace-selector">'
                '<button role="radio" data-workspace-id="personal-id" aria-checked="true">Personal</button>'
                '<button role="radio" data-workspace-id="team-id" aria-checked="false">Target team</button>'
                '</div>'
            ),
            "select_option": (
                '<h1>Choose a workspace</h1>'
                '<select name="workspace">'
                '<option value="personal-id" selected>Personal</option>'
                '<option value="team-id">Target team</option>'
                '</select>'
            ),
            "container_select_option": (
                '<h1>Choose a workspace</h1><div data-testid="workspace-selector">'
                '<select name="workspace">'
                '<option value="personal-id" selected>Personal</option>'
                '<option value="team-id">Target team</option>'
                '</select></div>'
            ),
        }
        try:
            for fixture, html in fixtures.items():
                page.set_content(html)
                scan = browser_kernel._workspace_candidate_scan(
                    SimpleNamespace(logger=Mock()),
                    driver,
                )
                assert scan["workspace_ui"], fixture
                candidates = scan["candidates"]
                personal = [item for item in candidates if item["explicit_personal"]]
                team = [
                    item for item in candidates
                    if not item["explicit_personal"] and item["workspace_id"] == "team-id"
                ]
                assert len(personal) == 1, (fixture, candidates)
                assert len(team) == 1, (fixture, candidates)
                assert personal[0]["workspace_id"] == "personal-id", (fixture, candidates)
        finally:
            browser.close()


def test_team_workspace_prefers_exact_id_over_same_name():
    first = SimpleNamespace(click=Mock())
    second = SimpleNamespace(click=Mock())
    driver = Mock()
    driver.execute_script.return_value = {
        "page_visible": True,
        "workspace_ui": True,
        "candidates": [
            {
                "element": first,
                "workspace_id": "other-id",
                "team_id": "2",
                "name": "Shared",
                "explicit_personal": False,
                "selected": False,
            },
            {
                "element": second,
                "workspace_id": "target-id",
                "team_id": "1",
                "name": "Shared",
                "explicit_personal": False,
                "selected": False,
            },
        ],
    }

    result = browser_kernel._select_workspace_target(
        _execution(),
        driver,
        {
            "kind": "team",
            "workspace_id": "target-id",
            "team_id": "1",
            "name": "Shared",
        },
    )

    assert result["status"] == "selected"
    assert result["matched_by"] == "workspace_id"
    assert second.click.called or driver.execute_script.call_count >= 2
    assert not first.click.called


def test_team_workspace_id_from_dom_name_value_is_exactly_matchable():
    candidate = SimpleNamespace(click=Mock())

    matched, matched_by = browser_kernel._workspace_target_match(
        {
            "kind": "team",
            "workspace_id": "dom-workspace-id",
            "team_id": "local-team-id",
            "name": "Team",
        },
        [
            {
                "element": candidate,
                "workspace_id": "dom-workspace-id",
                "candidate_id": "dom-workspace-id",
                "team_id": "",
                "name": "Team",
                "explicit_personal": False,
                "selected": False,
            }
        ],
    )

    assert matched["element"] is candidate
    assert matched_by == "workspace_id"


def test_team_workspace_exact_id_wins_over_personal_word_in_team_name():
    candidate = SimpleNamespace(click=Mock())

    matched, matched_by = browser_kernel._workspace_target_match(
        {
            "kind": "team",
            "workspace_id": "team-with-personal-word",
            "team_id": "team-id",
            "name": "Personal Team",
        },
        [
            {
                "element": candidate,
                "workspace_id": "team-with-personal-word",
                "candidate_id": "team-with-personal-word",
                "team_id": "team-id",
                "name": "Personal Team",
                "explicit_personal": True,
                "selected": False,
            }
        ],
    )

    assert matched["element"] is candidate
    assert matched_by == "workspace_id"


def test_hidden_radio_label_for_candidate_is_clicked_as_the_workspace_control():
    label = SimpleNamespace(click=Mock())
    driver = Mock()
    driver.execute_script.return_value = {
        "page_visible": True,
        "workspace_ui": True,
        "candidates": [
            {
                "element": label,
                "workspace_id": "label-workspace-id",
                "candidate_id": "label-workspace-id",
                "team_id": "",
                "name": "Label team",
                "explicit_personal": False,
                "selected": False,
            }
        ],
    }

    result = browser_kernel._select_workspace_target(
        _execution(),
        driver,
        {"kind": "team", "workspace_id": "label-workspace-id", "name": "Label team"},
    )

    assert result == {"status": "selected", "matched_by": "workspace_id"}
    driver.execute_script.assert_any_call("arguments[0].click();", label)


def test_workspace_select_option_uses_option_value_and_dispatches_change():
    select = SimpleNamespace(click=Mock())
    driver = Mock()
    driver.execute_script.return_value = {
        "page_visible": True,
        "workspace_ui": True,
        "candidates": [
            {
                "element": select,
                "workspace_id": "select-workspace-id",
                "candidate_id": "select-workspace-id",
                "option_value": "select-workspace-id",
                "team_id": "",
                "name": "Select team",
                "explicit_personal": False,
                "selected": False,
            }
        ],
    }

    result = browser_kernel._select_workspace_target(
        _execution(),
        driver,
        {"kind": "team", "workspace_id": "select-workspace-id", "name": "Select team"},
    )

    assert result == {"status": "selected", "matched_by": "workspace_id"}
    driver.execute_script.assert_any_call(
        "arguments[0].value=arguments[1];"
        "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
        select,
        "select-workspace-id",
    )


def test_personal_workspace_requires_explicit_personal_candidate():
    personal = SimpleNamespace(click=Mock())
    team = SimpleNamespace(click=Mock())
    driver = Mock()
    driver.execute_script.return_value = {
        "page_visible": True,
        "workspace_ui": True,
        "candidates": [
            {
                "element": team,
                "workspace_id": "team-id",
                "team_id": "1",
                "name": "Personal",
                "explicit_personal": False,
                "selected": False,
            },
            {
                "element": personal,
                "workspace_id": "",
                "team_id": "",
                "name": "Personal",
                "explicit_personal": True,
                "selected": False,
            },
        ],
    }

    result = browser_kernel._select_workspace_target(
        _execution(),
        driver,
        {"kind": "personal", "workspace_id": ""},
    )

    assert result["status"] == "selected"
    assert result["matched_by"] == "explicit_personal"
    assert personal.click.called or driver.execute_script.call_count >= 2
    assert not team.click.called


def test_personal_workspace_without_target_id_confirms_dom_candidate_id():
    personal = SimpleNamespace(click=Mock())
    driver = Mock()
    driver.execute_script.return_value = {
        "page_visible": True,
        "workspace_ui": True,
        "candidates": [
            {
                "element": personal,
                "workspace_id": "",
                "candidate_id": "personal-dom-id",
                "team_id": "",
                "name": "Personal",
                "explicit_personal": True,
                "selected": False,
            }
        ],
    }
    confirm = Mock()
    execution = SimpleNamespace(confirm_workspace_candidate=confirm, logger=Mock())

    result = browser_kernel._select_workspace_target(
        execution,
        driver,
        {"kind": "personal", "workspace_id": ""},
    )

    assert result == {"status": "selected", "matched_by": "explicit_personal"}
    confirm.assert_called_once_with("personal-dom-id", structure="personal")


def test_team_name_fallback_requires_a_unique_name_when_ids_are_hidden():
    candidate = SimpleNamespace(click=Mock())
    driver = Mock()
    driver.execute_script.return_value = {
        "page_visible": True,
        "workspace_ui": True,
        "candidates": [
            {
                "element": candidate,
                "workspace_id": "",
                "team_id": "",
                "name": "Shared",
                "explicit_personal": False,
                "selected": False,
            },
        ],
    }

    result = browser_kernel._select_workspace_target(
        _execution(),
        driver,
        {
            "kind": "team",
            "workspace_id": "hidden-id",
            "team_id": "1",
            "name": "Shared",
        },
    )

    assert result["status"] == "selected"
    assert result["matched_by"] == "name"


def test_workspace_target_missing_is_classified_without_clicking_any_candidate():
    candidate = SimpleNamespace(click=Mock())
    driver = Mock()
    driver.execute_script.return_value = {
        "page_visible": True,
        "workspace_ui": True,
        "candidates": [
            {
                "element": candidate,
                "workspace_id": "other-id",
                "team_id": "1",
                "name": "Other",
                "explicit_personal": False,
                "selected": False,
            },
        ],
    }

    result = browser_kernel._select_workspace_target(
        _execution(),
        driver,
        {
            "kind": "team",
            "workspace_id": "target-id",
            "team_id": "1",
            "name": "Target",
        },
    )

    assert result == {"status": "mismatch", "reason": "workspace_candidate_missing"}
    candidate.click.assert_not_called()


def test_workspace_target_missing_raises_classified_workspace_error_before_continue():
    class _Clock:
        value = 0.0

        def time(self):
            return self.value

    clock = _Clock()
    candidate = SimpleNamespace(click=Mock())
    driver = SimpleNamespace(
        current_url="https://auth.openai.com/sign-in-with-chatgpt/codex/consent",
        execute_script=Mock(return_value={
            "page_visible": True,
            "workspace_ui": True,
            "candidates": [
                {
                    "element": candidate,
                    "workspace_id": "other-workspace-id",
                    "team_id": "",
                    "name": "Other",
                    "explicit_personal": False,
                    "selected": False,
                }
            ],
        }),
    )
    execution = SimpleNamespace(
        clock=clock,
        load_callback_timeout=lambda: 1,
        check_cancelled=Mock(),
        extract_callback_url_from_any_window=Mock(return_value=""),
        has_strict_add_phone_form=Mock(return_value=False),
        is_phone_code_page=Mock(return_value=False),
        click_consent_retry_button=Mock(return_value=False),
        click_if_present=Mock(return_value=True),
        select_existing_account_if_present=Mock(return_value=False),
        cancellable_sleep=Mock(),
        wait_for_callback=Mock(return_value="callback"),
        workspace_error=workspace_policy.CodexWorkspaceError,
        logger=Mock(),
    )

    try:
        browser_kernel._finish_consent_workspace(
            execution,
            driver,
            workspace_target={
                "kind": "team",
                "workspace_id": "target-workspace-id",
                "name": "Target",
            },
        )
    except workspace_policy.CodexWorkspaceError as exc:
        assert exc.code == "codex_workspace_missing"
    else:
        raise AssertionError("应将工作区 mismatch 转换为 CodexWorkspaceError")
    execution.click_if_present.assert_not_called()


def test_workspace_page_not_ready_does_not_click_generic_continue():
    class _Clock:
        value = 0.0

        def time(self):
            return self.value

    clock = _Clock()
    driver = SimpleNamespace(
        current_url="https://auth.openai.com/auth/login",
        execute_script=Mock(return_value={
            "page_visible": True,
            "workspace_panel": False,
            "workspace_ui": False,
            "candidates": [],
        }),
    )
    try_again = Mock(return_value=False)
    generic_continue = Mock(return_value=True)
    execution = SimpleNamespace(
        clock=clock,
        load_callback_timeout=lambda: 1,
        check_cancelled=Mock(),
        extract_callback_url_from_any_window=Mock(return_value=""),
        has_strict_add_phone_form=Mock(return_value=False),
        is_phone_code_page=Mock(return_value=False),
        click_consent_retry_button=try_again,
        click_if_present=generic_continue,
        select_existing_account_if_present=Mock(return_value=False),
        cancellable_sleep=lambda seconds: setattr(clock, "value", clock.value + seconds),
        wait_for_callback=Mock(return_value="callback"),
        workspace_error=workspace_policy.CodexWorkspaceError,
        logger=Mock(),
    )

    with pytest.raises(workspace_policy.CodexWorkspaceError) as caught:
        browser_kernel._finish_consent_workspace(
            execution,
            driver,
            workspace_target={"kind": "team", "workspace_id": "target-id", "team_id": "1", "name": "Target"},
        )

    assert caught.value.code == "codex_workspace_missing"
    generic_continue.assert_not_called()


def test_explicit_codex_consent_without_workspace_controls_can_continue():
    class _Clock:
        value = 0.0

        def time(self):
            return self.value

    clock = _Clock()
    driver = SimpleNamespace(
        current_url="https://auth.openai.com/sign-in-with-chatgpt/codex/consent",
        execute_script=Mock(return_value={
            "page_visible": True,
            "workspace_panel": False,
            "workspace_ui": False,
            "candidates": [],
        }),
    )
    generic_continue = Mock(return_value=True)
    execution = SimpleNamespace(
        clock=clock,
        load_callback_timeout=lambda: 1,
        check_cancelled=Mock(),
        extract_callback_url_from_any_window=Mock(side_effect=["", "", "callback"]),
        has_strict_add_phone_form=Mock(return_value=False),
        is_phone_code_page=Mock(return_value=False),
        click_consent_retry_button=Mock(return_value=False),
        click_if_present=generic_continue,
        select_existing_account_if_present=Mock(return_value=False),
        cancellable_sleep=lambda seconds: setattr(clock, "value", clock.value + seconds),
        human_delay=Mock(),
        wait_for_callback=Mock(return_value="callback"),
        workspace_error=workspace_policy.CodexWorkspaceError,
        logger=Mock(),
    )

    result = browser_kernel._finish_consent_workspace(
        execution,
        driver,
        workspace_target={"kind": "team", "workspace_id": "target-id", "team_id": "1", "name": "Target"},
    )

    assert result == "callback"
    generic_continue.assert_called()


def test_workspace_panel_without_candidates_remains_not_ready():
    driver = SimpleNamespace(
        current_url="https://auth.openai.com/sign-in-with-chatgpt/codex/consent",
        execute_script=Mock(return_value={
            "page_visible": True,
            "workspace_panel": True,
            "workspace_ui": True,
            "candidates": [],
        }),
    )

    result = browser_kernel._select_workspace_target(
        SimpleNamespace(logger=Mock()),
        driver,
        {"kind": "team", "workspace_id": "target-id", "name": "Target"},
    )

    assert result == {"status": "not_ready"}


def test_workspace_target_is_passed_to_both_roxy_authorization_rounds():
    target = {
        "kind": "team",
        "workspace_id": "target-id",
        "team_id": "1",
        "name": "Shared",
    }
    calls = []
    scopes = []

    def run_once(**kwargs):
        calls.append(kwargs["workspace_target"])
        scopes.append(workspace_policy.current_workspace_target())
        return {
            "status": "failed",
            "message": "codex_workspace_missing: target not found",
            "cause_code": "codex_workspace_missing",
            "error_category": "auth",
        }

    with patch.object(roxy_oauth, "_run_roxy_codex_oauth_once", side_effect=run_once):
        result = roxy_oauth.run_roxy_codex_oauth(
            "fixture@example.test",
            workspace_target=target,
        )

    assert calls == [target, target]
    assert scopes == [target, target]
    assert result["status"] == "failed"


def test_roxy_does_not_retry_workspace_error_after_callback_submitted():
    target = {
        "kind": "team",
        "workspace_id": "target-id",
        "team_id": "1",
        "name": "Shared",
    }
    calls = []

    def run_once(**kwargs):
        calls.append(kwargs["workspace_target"])
        return {
            "status": "failed",
            "message": "codex_workspace_unconfirmed: credential save guard failed",
            "cause_code": "codex_workspace_unconfirmed",
            "error_category": "auth",
            "callback_submitted": True,
            "credential_confirmed": False,
        }

    with patch.object(roxy_oauth, "_run_roxy_codex_oauth_once", side_effect=run_once):
        result = roxy_oauth.run_roxy_codex_oauth(
            "fixture@example.test",
            workspace_target=target,
        )

    assert calls == [target]
    assert result["callback_submitted"] is True
    assert result["cause_code"] == "codex_workspace_unconfirmed"


def _run_roxy_remote_callback_save_guard_case(source: str):
    driver = Mock()
    opened = SimpleNamespace(profile_id="profile-1", raw={})
    data_saver = Mock()
    workspace_error = workspace_policy.CodexWorkspaceError(
        "codex_workspace_mismatch",
        "凭证归属不一致",
    )
    common = [
        patch("core.codex.roxy.oauth._detect_browser_kind", return_value="roxy"),
        patch.object(roxy_oauth, "_bind_password_submission_observer"),
        patch.object(roxy_oauth, "_fill_email_and_otp"),
        patch.object(roxy_oauth, "_do_phone_verification_if_present"),
        patch.object(
            roxy_oauth,
            "_finish_consent_workspace",
            return_value="http://localhost:1455/auth/callback?code=code-1&state=state-1",
        ),
        patch.object(roxy_oauth, "human_delay"),
        patch.object(roxy_oauth, "report_stage"),
        patch("core.browser.flow_policy.install_for_flow", return_value=data_saver),
        patch("core.browser.asset_policy.start_auth_asset_cache", return_value=None),
        patch("core.browser.asset_policy.stop_asset_cache"),
        patch("core.codex.oauth._extract_code", return_value="code-1"),
        patch("core.codex.oauth._remote_callback_result", side_effect=workspace_error),
    ]
    if source == "cpa":
        source_patches = [
            patch("core.codex.oauth._codex_auth_url_source", return_value="cpa"),
            patch(
                "core.codex.oauth._capture_cpa_credential_baseline",
                return_value={"captured": False},
            ),
            patch(
                "core.codex.oauth._request_cpa_authorize_url",
                return_value={
                    "state": "state-1",
                    "auth_url": "https://auth.example.test/cpa",
                },
            ),
            patch("core.codex.oauth._submit_cpa_callback", return_value={"message": "ok"}),
        ]
    else:
        source_patches = [
            patch("core.codex.oauth._codex_auth_url_source", return_value="sub2"),
            patch(
                "core.codex.oauth._request_sub2_authorize_url",
                return_value={
                    "state": "state-1",
                    "auth_url": "https://auth.example.test/sub2?redirect_uri=http://localhost:1455/auth/callback",
                    "session_id": "session-1",
                },
            ),
            patch("core.codex.oauth._submit_sub2_callback", return_value={"message": "ok"}),
        ]
    with patch.object(roxy_oauth._roxy_cfg, "ROXY_KEEP_BROWSER_OPEN", False):
        with patch.object(roxy_oauth, "_codex_open_headless", return_value=True):
            with ExitStack() as stack:
                for item in common + source_patches:
                    stack.enter_context(item)
                result = roxy_oauth._run_roxy_codex_oauth_once(
                    "account@example.test",
                    otp_provider=Mock(),
                    force=True,
                    existing_driver=driver,
                    existing_opened=opened,
                    reuse_existing_profile=True,
                    clear_existing_state=False,
                )
    return result


def test_roxy_cpa_save_guard_error_preserves_callback_submitted_fact():
    result = _run_roxy_remote_callback_save_guard_case("cpa")

    assert result["callback_submitted"] is True
    assert result["credential_confirmed"] is False


def test_roxy_sub2_save_guard_error_preserves_callback_submitted_fact():
    result = _run_roxy_remote_callback_save_guard_case("sub2")

    assert result["callback_submitted"] is True
    assert result["credential_confirmed"] is False
