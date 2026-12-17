"""把巡检已确认的凭据来源转换为既有精确重授权引用。"""
from collections.abc import Mapping

from core.codex.reauthorization_target import selected_credential_targets
from core.codex.workspace_policy import CodexWorkspaceError
from core.storage import codex


def selected_target(account, state, credentials=None):
    """历史账号级输入保持兼容；已有来源必须通过原凭据预检后固定目标。"""
    snapshot = state.get("source_credential")
    if snapshot is None:
        return None
    if not isinstance(snapshot, Mapping):
        raise CodexWorkspaceError("codex_workspace_unconfirmed", "巡检原凭据来源格式无效")
    credential_id = snapshot.get("credential_id")
    if type(credential_id) is not int or not 0 < credential_id <= 2**63 - 1:
        raise CodexWorkspaceError("codex_workspace_unconfirmed", "巡检原凭据来源缺少稳定编号")
    row = (next((row for row in credentials if row.get("id") == credential_id), None)
           if credentials is not None else codex.read_credential_target(credential_id))
    if not row or row.get("archived"):
        raise CodexWorkspaceError("codex_workspace_missing", "巡检原凭据已不存在或归档")
    filename = row.get("filename")
    references, _, conflicts = selected_credential_targets([(filename, account, row)])
    reference = references.get(filename)
    if isinstance(reference, CodexWorkspaceError):
        raise reference
    if conflicts or not isinstance(reference, dict):
        raise CodexWorkspaceError("codex_workspace_unconfirmed", "巡检原凭据身份无法确认")
    expected = {
        "email": str(snapshot.get("email") or "").strip().casefold(),
        "workspace_id": snapshot.get("account_id"), "user_id": snapshot.get("user_id"),
    }
    if any(not value or reference.get(key) != value for key, value in expected.items()):
        raise CodexWorkspaceError("codex_workspace_mismatch", "巡检原凭据的工作区或成员身份已变化")
    return reference
