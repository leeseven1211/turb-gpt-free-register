"""在线核验的内存证据及统一提交，私有引用不进入业务结果序列化。"""
from __future__ import annotations


class CredentialResult(dict):
    """保持既有字典契约，按请求顺序持有不参与序列化的凭据引用。"""

    def __init__(self, result: dict, reference, *, refresh: bool = False, evidence=None, observations=None):
        super().__init__(result)
        self.credential_reference = reference
        self.credential_refresh = refresh
        self.credential_observations = observations or [(reference, evidence if evidence is not None else result)]


def bind_result(result: dict, reference, *, refresh: bool = False, evidence=None, observations=None) -> CredentialResult:
    return CredentialResult(result, reference, refresh=refresh, evidence=evidence, observations=observations)


def capture_reference(account: dict, *, account_id: int, expected_token: str):
    """只有带凭据版本的账号快照才能提供本次请求的归属。"""
    if not isinstance(account, dict) or type(account.get("token_revision")) is not int:
        return None
    from core.storage.accounts import credentials
    from dataclasses import replace

    reference = (credentials.current_reference(account_id, expected_token=expected_token)
                 or credentials.current_reference(account_id))
    # 快照之后换代时仍携带原目标，让写回明确拒绝，而非降为无引用兼容写。
    return replace(reference, revision=account["token_revision"], expected_token=str(expected_token or "").strip()) if reference else None


def reference_matches(reference, account: dict) -> bool:
    return bool(
        reference is not None
        and reference.account_id == int(account.get("id") or 0)
        and reference.revision == int(account.get("token_revision") or 0)
        and reference.expected_token == str(account.get("access_token") or "").strip()
        and reference.observation_id >= int(account.get("token_last_observation_id") or 0)
    )


def outcome_for_result(result: dict, *, refresh: bool = False) -> str:
    """刷新认证失败和网络失败都不足以否定此前保存的 AT。"""
    evidence = getattr(result, "credential_auth_evidence", None)
    if isinstance(evidence, dict):
        result = evidence
    if result.get("ok") is True:
        return "verified"
    category = str(result.get("error_category") or "").strip().lower()
    if not refresh and result.get("http_status") == 401 and category not in {"network", "proxy", "timeout"}:
        return "rejected"
    return "inconclusive"


def record_result(result: dict, *, source: str, account_id: int | None = None, conn=None) -> bool:
    """顺序提交实际请求的证据；较新不确定观察保留结论但阻止更旧结果迟到。"""
    from core.storage import records
    from core.storage.accounts import credentials

    if conn is None:
        with records.transaction() as own:
            return record_result(result, source=source, account_id=account_id, conn=own)
    reference = getattr(result, "credential_reference", None)
    if reference is None:
        return True
    observations = getattr(result, "credential_observations", [(reference, result)])
    target_id = int(account_id) if account_id is not None else reference.account_id
    if any(ref is not None and ref.account_id != target_id for ref, _ in observations):
        return False
    accepted = False
    last_reference = reference
    for reference, evidence in observations:
        if reference is None:
            continue
        last_reference = reference
        accepted = credentials.record_verification(
            reference, outcome=outcome_for_result(evidence, refresh=getattr(result, "credential_refresh", False)),
            http_status=evidence.get("http_status"),
            cause_code="token_http_401" if evidence.get("http_status") == 401 else None,
            source=source, conn=conn,
        )
    return bool(accepted and credentials.sync_metadata(last_reference.account_id, last_reference.expected_token, conn=conn))


def request_result(call, reference, *, observations=()):
    """请求抛异常时仍保留该次不确定观察，异常身份及原有取消语义不变。"""
    try:
        return call()
    except Exception as error:
        error.credential_reference = reference
        error.credential_observations = [*observations, (reference, {"ok": False, "error_category": "network"})]
        raise


def bind_exception(result: dict, error: BaseException):
    return bind_result(result, getattr(error, "credential_reference", None),
                       observations=getattr(error, "credential_observations", None))


def bind_fence(result: dict, fence):
    """只在内存绑定原 Run 围栏，账号写回先锁 Run 再锁账号。"""
    if isinstance(result, CredentialResult) and isinstance(fence, dict):
        result.credential_execution_fence = dict(fence)
    return result


def fence_result(result: dict, account_id: int, *, conn) -> None:
    fence = getattr(result, "credential_execution_fence", None)
    if not isinstance(fence, dict):
        return
    from core.storage.operations import store
    from core.operations.task_gateway import OperationLeaseLost

    try:
        with conn.cursor() as cur:
            run = store.fence_execution(cur, **fence)
        if int(run.get("account_id") or 0) != int(account_id):
            raise PermissionError("账号与执行不匹配")
    except (PermissionError, LookupError) as exc:
        raise OperationLeaseLost("当前执行或账号租约已失效，凭据结果未写入") from exc
