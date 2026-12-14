"""套餐辅助查询失败时保留已确认的认证事实，仅在本次执行内传递。"""
from __future__ import annotations


class AuthenticationResult(dict):
    """附带的认证摘要不参与 JSON、任务结果或 API 序列化。"""

    def __init__(self, result: dict, evidence: dict):
        super().__init__(result)
        self.credential_auth_evidence = dict(evidence)


def authentication_evidence(parsed: dict) -> dict | None:
    """HTTP 成功且响应提供实际账号身份时，才保留认证成功事实。"""
    account_id = str(parsed.get('response_account_id') or '').strip()
    if parsed.get('ok') is True and parsed.get('http_status') == 200 and account_id and account_id != 'default':
        return {'ok': True, 'http_status': 200}
    return None


def retain_authentication(result: dict, evidence: dict | None) -> dict:
    if result.get('http_status') == 401:
        return dict(result)
    return AuthenticationResult(result, evidence) if evidence else result
