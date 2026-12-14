"""Team 与批量协调任务的原因目录。"""

LEGACY_GROUPS = (
    ("authentication", "identified", "team_auth_token_revoked team_auth_context_invalid team_permission_denied team_member_remove_permission_denied"),
    ("authentication", "coarse", "team_auth_required"),
    ("transport", "coarse", "team_auth_network_failed team_remote_network_failed"),
    ("remote_service", "identified", """
        team_auth_response_invalid team_remote_response_invalid team_invite_rejected
        team_member_leave_rejected team_member_remove_rejected team_invitation_expired team_invitation_revoked
    """),
    ("remote_service", "coarse", "team_remote_http_failed"),
    ("resource", "identified", "team_account_busy team_member_leave_actor_unavailable team_workspace_not_visible team_member_remove_manager_unavailable"),
    ("resource", "coarse", "team_workspace_unavailable"),
    ("account_state", "identified", """
        team_already_bound team_member_leave_manager team_member_leave_last_owner
        team_member_leave_deactivated_owner team_member_leave_member_missing team_member_leave_unlinked
        team_role_change_last_owner team_role_change_manager_demotion team_role_change_member_missing
        team_role_change_owner_required team_workspace_deactivated
        team_member_remove_manager team_member_remove_last_owner team_member_remove_member_missing
    """),
    ("workflow", "identified", """
        account_identity_changed team_workspace_mismatch team_accept_unsupported team_invite_unsupported
        team_limit_required team_member_leave_active_workspace_required team_member_leave_ineligible
        team_member_leave_in_progress team_member_leave_invitation_active team_member_leave_join_pending
        team_member_leave_manager_changed team_member_leave_newer_evidence team_member_leave_target_changed
        team_role_change_manager_changed team_role_change_member_ineligible team_role_change_members_incomplete
        team_role_change_target_changed team_role_change_too_early
        team_member_remove_ineligible team_member_remove_members_incomplete team_member_remove_target_changed
        team_member_remove_manager_changed team_member_remove_newer_evidence
        team_member_remove_invitation_active team_member_remove_join_pending team_member_remove_in_progress
    """),
    ("workflow", "coarse", """
        team_child_failed team_execution_failed team_member_unconfirmed team_member_leave_unconfirmed
        team_role_change_unconfirmed team_workspace_access_unconfirmed team_workspace_status_check_failed
        team_workspace_status_unknown team_member_remove_unconfirmed
    """),
    ("diagnostics", "coarse", """
        team_accept_receipt_missing team_invite_receipt_missing team_member_leave_receipt_missing
        team_role_change_receipt_missing team_member_remove_receipt_missing
    """),
    ("local_runtime", "identified", "team_execution_lost team_save_failed"),
    ("local_runtime", "coarse", "team_outbox_store_failed team_store_unavailable"),
)

COMPONENTS = ()
OPERATIONS = (
    "team_probe", "team_sync", "team_reverify", "team_invite", "team_accept", "team_member_role",
    "team_member_leave", "team_member_leave_reconcile", "team_join", "team_join_request",
    "team_member_remove", "team_member_remove_reconcile",
    "bulk_mutation", "bulk_terminate",
)

REASON_DEFINITIONS = (
    ("team_snapshot_incomplete", "workflow", "团队同步快照不完整", "identified", None, ()),
    ("aggregate_item_failures", "workflow", "多个子项原因不同", "coarse", None, ()),
    ("bulk_result_missing", "diagnostics", "目标回执缺失", "identified", None, ()),
    ("bulk_handler_not_registered", "configuration", "批量处理器未注册", "identified", None, ()),
    ("bulk_chunk_failed", "local_runtime", "批量分块执行失败", "coarse", None, ()),
    ("bulk_handler_error", "local_runtime", "批量处理器执行异常", "coarse", None, ()),
    ("termination_rejected", "workflow", "终止请求未受理", "identified", None, ()),
    ("termination_failed", "local_runtime", "终止执行失败", "coarse", None, ()),
    ("diagnostic_revision_conflict", "diagnostics", "诊断依据已变化", "identified", None, ()),
    ("target_run_changed", "control", "目标执行已变化", "identified", None, ()),
    ("target_identity_changed", "control", "目标身份已变化", "identified", None, ()),
    ("completion_child_submission_rejected", "workflow", "补全子任务未受理", "identified", None, ()),
    ("target_not_running", "control", "目标不在运行中", "identified", None, ()),
    ("termination_unavailable", "control", "目标不支持终止", "identified", None, ()),
    ("task_not_found", "resource", "任务不存在", "identified", None, ()),
    ("team_not_found", "resource", "团队不存在", "identified", None, ()),
    ("account_not_found", "resource", "账号不存在", "identified", None, ()),
    ("invitation_not_found", "resource", "邀请不存在", "identified", None, ()),
    ("join_request_not_found", "resource", "加入请求不存在", "identified", None, ()),
    ("parameter_invalid", "configuration", "任务参数无效", "identified", None, ()),
    ("team_external_accept_forbidden", "workflow", "外部邀请需对方接受", "identified", None, ()),
    ("invalid_target", "configuration", "批量目标无效", "identified", None, ()),
)

REASON_ALIASES = {}
PROVIDER_ALIASES = {}
