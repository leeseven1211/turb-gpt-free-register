"""统一任务类型的业务步骤模板定义。"""
from __future__ import annotations

from .stage_catalog import (
    PASSWORD_COMPLETION_STAGES, PASSWORD_RESET_AUTH_STAGES, PASSWORD_RESET_SUB_STAGES, REGISTRATION_AUTH_STAGES,
)


def build_task_templates(step, flow, standard_step):
    """按规范顺序构建业务步骤与原始阶段映射。"""
    return {
        "registration": flow(
            standard_step("network"), standard_step("email"), standard_step("browser", depends_on=("network",)),
            standard_step("authenticate", *REGISTRATION_AUTH_STAGES, depends_on=("network", "email")),
            standard_step("profile", depends_on=("authenticate",)), standard_step("token", depends_on=("authenticate",)),
            standard_step("codex", "codex", "oauth", depends_on=("token",)),
            standard_step("set_twofa", "twofa", "twofa_result", depends_on=("token",)),
            standard_step("plan_check", depends_on=("token",)),
        ),
        "registration_resume": flow(
            standard_step("network"), step("email", "复用账号邮箱", "resource", "email"),
            standard_step("browser", depends_on=("network",)),
            standard_step("authenticate", *REGISTRATION_AUTH_STAGES, depends_on=("network", "email")),
            standard_step("profile", depends_on=("authenticate",)), standard_step("token", depends_on=("authenticate",)),
            standard_step("codex", "codex", "oauth", depends_on=("token",)),
            standard_step("set_twofa", "twofa", "twofa_result", depends_on=("token",)),
            standard_step("plan_check", depends_on=("token",)),
        ),
        "codex_retry": flow(
            standard_step("preflight"), standard_step("network", depends_on=("preflight",)),
            standard_step("browser", depends_on=("network",)), standard_step("auth_url", depends_on=("network",)),
            standard_step("authenticate", "login", "login_password", "login_mfa", "email_otp", "mfa_challenge", depends_on=("auth_url",)),
            standard_step("workspace", depends_on=("authenticate",)),
            standard_step("phone_verify", "phone_check", "phone_acquire", "phone_otp", depends_on=("authenticate",)),
            standard_step("consent", depends_on=("authenticate",)), standard_step("callback", depends_on=("authenticate",)),
            standard_step("credential", "credential_confirm", "credential_persist", depends_on=("callback",)),
            standard_step("sub2api_sync", depends_on=("credential",)),
        ),
        "twofa_retry": flow(
            standard_step("network"), standard_step("browser", depends_on=("network",)),
            standard_step("authenticate", "login", "login_password", "email_otp", "mfa_challenge", depends_on=("network",)),
            standard_step("set_twofa", "twofa", "twofa_result", depends_on=("authenticate",)),
            standard_step("plan_check", depends_on=("set_twofa",)),
        ),
        "account_setup_retry": flow(
            standard_step("network"), standard_step("plan_check", depends_on=("network",)), standard_step("browser", depends_on=("network",)),
            standard_step("authenticate", "login", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES, depends_on=("network",)),
            standard_step(
                "set_password",
                "login_password", "password_reset", "password_reset_otp", "password_checkpoint",
                *PASSWORD_RESET_SUB_STAGES, *PASSWORD_COMPLETION_STAGES,
                depends_on=("authenticate",),
            ),
            standard_step("set_twofa", "twofa", "twofa_result", depends_on=("authenticate",)),
        ),
        "password_setup": flow(
            standard_step("network"), standard_step("browser", depends_on=("network",)),
            standard_step("authenticate", "login", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES, depends_on=("network",)),
            standard_step(
                "set_password",
                "login_password", "password_reset", "password_reset_otp", "password_checkpoint",
                *PASSWORD_RESET_SUB_STAGES, *PASSWORD_COMPLETION_STAGES,
                depends_on=("authenticate",),
            ),
        ),
        "password_change": flow(
            standard_step("network"), standard_step("browser", depends_on=("network",)),
            standard_step("authenticate", "login", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES, depends_on=("network",)),
            standard_step(
                "set_password",
                "login_password", "password_reset", "password_reset_otp", "password_checkpoint",
                *PASSWORD_RESET_SUB_STAGES,
                depends_on=("network",),
            ),
            standard_step("password_completion", *PASSWORD_COMPLETION_STAGES, depends_on=("set_password",)),
        ),
        "password_reset_required": flow(
            standard_step("network"),
            standard_step("authenticate", "login_password", "email_otp", depends_on=("network",)),
            standard_step(
                "set_password",
                "password_reset", "password_reset_otp", "password_checkpoint",
                *PASSWORD_RESET_SUB_STAGES,
                depends_on=("authenticate",),
            ),
            standard_step("password_completion", *PASSWORD_COMPLETION_STAGES, depends_on=("set_password",)),
        ),
        "twofa_setup": flow(standard_step("network"), standard_step("set_twofa", "twofa", "twofa_result", depends_on=("network",))),
        "twofa_change": flow(
            standard_step("network"), standard_step("browser", depends_on=("network",)),
            standard_step("authenticate", "login", "email_otp", "mfa_challenge", depends_on=("network",)),
            standard_step("set_twofa", "twofa", "twofa_result", depends_on=("authenticate",)),
        ),
        "account_completion": flow(
            standard_step("plan"), standard_step("refresh_dispatch", "refresh_token", "dispatch"), standard_step("account_setup_dispatch", "account_setup"), standard_step("network"), standard_step("plan_check"), standard_step("browser"),
            standard_step("authenticate", "login", "login_password", "email_otp", "mfa_challenge", *PASSWORD_RESET_AUTH_STAGES),
            standard_step("set_password", "password_reset", "password_checkpoint", *PASSWORD_RESET_SUB_STAGES, *PASSWORD_COMPLETION_STAGES),
            standard_step("set_twofa", "twofa", "twofa_result"), standard_step("codex_dispatch", "codex", "oauth", "dispatch"),
        ),
        # 依赖只说明明确失败后哪些本地步骤无法进入，不强制按模板顺序运行。
        # 补全子任务分支各自独立调度，保持无依赖推断。
        "live_check": flow(standard_step("preflight"), standard_step("network", depends_on=("preflight",)), standard_step("access_token", depends_on=("network",))),
        "token_refresh": flow(
            standard_step("preflight"), standard_step("network", depends_on=("preflight",)),
            standard_step("authenticate", "browser", "page", "login", "login_password", "login_mfa", "email_otp",
               "mfa_challenge", depends_on=("network",)),
            standard_step("refresh_token", depends_on=("authenticate",)), standard_step("token", depends_on=("refresh_token",)),
        ),
        "codex_token_refresh": flow(standard_step("preflight"), standard_step("refresh_token", depends_on=("preflight",)), standard_step("credential", "credential_confirm", "credential_persist", depends_on=("refresh_token",))),
        "c2a_scan": flow(
            standard_step("preflight"), standard_step("c2a_scan", depends_on=("preflight",)), standard_step("c2a_repair", depends_on=("c2a_scan",)),
        ),
        "c2a_session_reimport": flow(
            standard_step("preflight"), standard_step("c2a_resolve", depends_on=("preflight",)),
            standard_step("c2a_authenticate", depends_on=("c2a_resolve",)),
            standard_step("c2a_platform_oauth", depends_on=("c2a_authenticate",)),
            standard_step("c2a_safety", depends_on=("c2a_platform_oauth",)),
            standard_step("c2a_update", depends_on=("c2a_safety",)),
        ),
        "sub2api_scan": flow(
            standard_step("preflight"), standard_step("sub2api_scan", depends_on=("preflight",)), standard_step("sub2api_repair", depends_on=("sub2api_scan",)),
        ),
        "sub2api_sync": flow(standard_step("preflight"), standard_step("sub2api_sync", depends_on=("preflight",))),
        "sub2api_manual_upload": flow(standard_step("preflight"), standard_step("sub2api_sync", depends_on=("preflight",))),
        "bulk_mutation": flow(standard_step("bulk_mutation")),
        "bulk_terminate": flow(standard_step("bulk_terminate")),
        "task_terminate_bulk": flow(standard_step("bulk_terminate")),
        "team_probe": flow(standard_step("manager_auth"), standard_step("workspace_discovery"), standard_step("permission_check")),
        "team_sync": flow(standard_step("manager_verify"), standard_step("state_check"), standard_step("persist")),
        "team_reverify": flow(standard_step("manager_verify"), standard_step("persist")),
        "team_join_request": flow(standard_step("state_check"), standard_step("dispatch")),
        "team_join": flow(
            standard_step("manager_verify"), standard_step("state_check"), standard_step("invite"), standard_step("member_auth"),
            standard_step("accept"), standard_step("member_verify"), standard_step("persist"),
        ),
        "team_invite": flow(standard_step("manager_verify"), standard_step("state_check"), standard_step("invite"), standard_step("persist")),
        "team_accept": flow(standard_step("member_auth"), standard_step("accept"), standard_step("member_verify"), standard_step("persist")),
        "team_member_roles": flow(standard_step("manager_verify"), standard_step("state_check"), standard_step("role_change"), standard_step("persist")),
        "team_member_leave": flow(standard_step("member_auth"), standard_step("state_check"), standard_step("member_leave"), standard_step("persist")),
        "team_member_remove": flow(standard_step("manager_verify"), standard_step("state_check"), standard_step("member_remove"), standard_step("persist")),
        "team_outbox_drain": flow(standard_step("dispatch")),
        "sentinel_maintenance_check": flow(standard_step("preflight"), standard_step("sentinel_check", depends_on=("preflight",))),
        "sales_sync": flow(
            standard_step("preflight"), standard_step("sales_sync", depends_on=("preflight",)),
            standard_step("sales_listing", depends_on=("preflight",)),
            standard_step("sales_archive", depends_on=("preflight",)),
        ),
        "plan_check": flow(
            standard_step("preflight"), standard_step("network", depends_on=("preflight",)),
            step("refresh_token", "刷新 AT", "account", "refresh_token", "authenticate", "login", "login_password",
                  "login_mfa", "email_otp", "mfa_challenge", "reauth", "token", "browser", "page", "nested_live_check",
                  depends_on=("preflight",)),
            standard_step("plan_check", depends_on=("network",)),
        ),
        "deactivation_mail": flow(standard_step("preflight"), standard_step("mailbox_scan", depends_on=("preflight",))),
        "email_change": flow(
            standard_step("email"), standard_step("network", depends_on=("email",)),
            standard_step("submit_email", "submit_email", "change_email", "change_email_begin", "change_email_verify", "writeback", depends_on=("network",)),
            standard_step("login_password", "login_password", "reauth", "recent_login", depends_on=("submit_email",)),
            standard_step("email_otp", "email_otp", "new_email_otp", depends_on=("submit_email",)),
        ),
    }
