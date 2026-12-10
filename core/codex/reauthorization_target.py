"""凭证列表补跑固定原凭证身份，在账号租约内复核授权目标。"""
from __future__ import annotations

from core.codex.credential_identity import CredentialIdentity, parse_credential_identity
from core.codex.workspace_policy import CodexWorkspaceError
from core.storage import records


TARGET_KEY = "selected_credential_target"
CONFLICT = ("codex_workspace_ambiguous", "同一账号选中了不同的 Codex 工作区或成员，请分开补跑")


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _credential_identity(row: dict, expected_email: str) -> CredentialIdentity:
    content = row.get("content")
    if not isinstance(content, dict):
        raise CodexWorkspaceError("codex_workspace_unconfirmed", "原 Codex 凭证缺少可校验的内容")
    row_email = _text(row.get("email")).casefold()
    try:
        identity = parse_credential_identity(content, fallback_email=row_email)
    except ValueError:
        raise CodexWorkspaceError("codex_workspace_mismatch", "原 Codex 凭证中的身份字段不一致") from None

    row_workspace = _text(row.get("account_id"))
    if (
        identity.email != _text(expected_email).casefold()
        or (row_email and row_email != identity.email)
        or (row_workspace and identity.workspace_id and row_workspace != identity.workspace_id)
    ):
        raise CodexWorkspaceError("codex_workspace_mismatch", "原 Codex 凭证的工作区或邮箱与已保存身份不一致")
    if not (identity.workspace_id and identity.email and identity.user_id):
        raise CodexWorkspaceError("codex_workspace_unconfirmed", "原 Codex 凭证缺少可确认的工作区或成员身份")
    return identity


def _workspace_kind(row: dict) -> str:
    from core.storage.codex.repository import _codex_is_shared_workspace

    return "team" if _codex_is_shared_workspace(row.get("plan") or "", row["content"]) else "personal"


def selected_credential_targets(selections):
    """预检所选文件，按账号发现冲突，保留每个文件自己的受理结果。"""
    references = {}
    identity_by_account = {}
    explicit_accounts = set()
    conflicts = set()
    for filename, account, row in selections:
        if account is None or row is None:
            continue
        account_id = account["id"]
        explicit_accounts.add(account_id)
        try:
            identity = _credential_identity(row, account.get("email"))
        except CodexWorkspaceError as exc:
            references[filename] = exc
            continue
        kind = _workspace_kind(row)
        target_identity = (identity, kind)
        if identity_by_account.setdefault(account_id, target_identity) != target_identity:
            conflicts.add(account_id)
        references[filename] = {
            "credential_id": row["id"],
            "workspace_id": identity.workspace_id,
            "kind": kind,
            "email": identity.email,
            "user_id": identity.user_id,
        }
    return references, explicit_accounts, conflicts


def resolve_reauthorization_target(data: dict, account: dict, email: str) -> dict:
    if TARGET_KEY not in data:
        from core.codex.workspace_target import resolve_workspace_target

        return resolve_workspace_target(account)

    selected = data[TARGET_KEY]
    if not isinstance(selected, dict):
        raise CodexWorkspaceError("codex_workspace_unconfirmed", "所选 Codex 凭证引用无效")
    credential_id = selected.get("credential_id")
    kind = selected.get("kind")
    expected = CredentialIdentity(
        _text(selected.get("email")).casefold(),
        _text(selected.get("workspace_id")),
        _text(selected.get("user_id")),
    )
    if (
        type(credential_id) is not int or not 0 < credential_id <= 2**63 - 1
        or kind not in ("team", "personal")
        or not (expected.email and expected.workspace_id and expected.user_id)
    ):
        raise CodexWorkspaceError("codex_workspace_unconfirmed", "所选 Codex 凭证引用缺少可确认的身份")
    if expected.email != _text(email).casefold() or expected.email != _text(account.get("email")).casefold():
        raise CodexWorkspaceError("codex_workspace_mismatch", "任务账号邮箱已变化，无法补跑所选 Codex 凭证")

    row = records.get_row(records.CODEX_CREDENTIALS, credential_id)
    if row is None:
        raise CodexWorkspaceError("codex_workspace_missing", "所选 Codex 凭证已不存在，请重新选择")
    if _credential_identity(row, expected.email) != expected or _workspace_kind(row) != kind:
        raise CodexWorkspaceError("codex_workspace_mismatch", "所选 Codex 凭证的工作区、类型或成员已变化，请重新选择")

    return {"kind": kind, "workspace_id": expected.workspace_id, "user_id": expected.user_id}
