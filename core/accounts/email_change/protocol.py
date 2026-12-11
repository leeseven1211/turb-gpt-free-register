"""邮箱换绑协议的请求准备、发送与响应分类。"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from core.accounts.email_change.protocol_response import EmailChangeResponse
from core.accounts.email_change.remote_errors import (
    LocalRequestPrepareError,
    RemoteRequestRejected,
    RemoteRequestUnknown,
)
from core.operations import task_gateway

if TYPE_CHECKING:
    from core.auth.protocol.session import BrowserSession


@dataclass(frozen=True, repr=False)
class _PreparedEmailChangePost:
    """仅在内存中保存已准备好的请求；默认 repr 不暴露授权头。"""

    path: str
    url: str
    headers: dict[str, str]
    data: str


class EmailChangeProtocol(EmailChangeResponse):
    """The public change_email begin/verify HTTP contract.

    These methods deliberately do not retry.  The caller records a durable
    intent immediately before each call and decides whether the response is a
    safe rejection or an unknown remote result.
    """

    _BASE_URL = "https://chatgpt.com"

    @staticmethod
    def _response_error_shape(response: Any) -> str:
        """对拒绝响应仅返回固定 JSON 结构标签。"""
        payload = EmailChangeProtocol._response_payload(response)
        if not isinstance(payload, dict):
            return ""
        for key in ("error", "errors", "detail"):
            value = payload.get(key)
            if isinstance(value, dict):
                return f"object.{key}_object"
            if isinstance(value, list):
                return f"object.{key}_list"
            if isinstance(value, str):
                return f"object.{key}_string"
        if any(key in payload for key in ("message", "msg", "code", "error_code")):
            return "object.standard_error_fields"
        return "object.unclassified"

    @staticmethod
    def _safe_error_code(value: Any) -> str:
        raw_code = str(value or "").strip()
        if not raw_code or len(raw_code) > 120:
            return ""
        if all(char.isalnum() or char in "._:-" for char in raw_code):
            return raw_code
        return EmailChangeProtocol._error_code_from_hints(
            EmailChangeProtocol._safe_error_hints(raw_code)
        )

    def _prepare_post(
        self, session: BrowserSession, path: str, access_token: str, payload: dict,
    ) -> _PreparedEmailChangePost:
        """在持久化远端 intent 前完成请求头、JWT 和 JSON 的本地准备。"""
        headers = dict(session.get_chatgpt_headers(referer="https://chatgpt.com/") or {})
        token = str(access_token or "").strip()
        headers.update({
            "authorization": f"Bearer {token}",
            "oai-device-id": str(getattr(session, "device_id", "") or ""),
            "oai-language": str(session.navigator_language() or "en-US"),
            "origin": "https://chatgpt.com",
            "content-type": "application/json",
        })
        # Modern ChatGPT account endpoints resolve the selected account from
        # the same JWT-derived header used by plan/quota requests.  Omitting it
        # can leave a freshly authenticated multi-account session without an
        # explicit account context and the edge responds with a bare 403.
        from core.accounts.plans.client import token_claims

        account_id = str(token_claims(token).get("account_id") or "").strip()
        if account_id:
            headers["chatgpt-account-id"] = account_id
        return _PreparedEmailChangePost(
            path=path,
            url=f"{self._BASE_URL}{path}",
            headers=headers,
            data=json.dumps(payload, separators=(",", ":")),
        )

    def _post(self, session: BrowserSession, prepared: _PreparedEmailChangePost) -> dict:
        """准备完成后仅发出一次请求并分类远端响应。"""
        path = prepared.path
        response = session.post(
            prepared.url,
            headers=prepared.headers,
            data=prepared.data,
        )
        status_code = int(getattr(response, "status_code", 0) or 0)
        if status_code != 200:
            error_code = self._response_error_code(response)
            response_meta = {
                **self._safe_response_metadata(response),
                "response_error_shape": self._response_error_shape(response),
                "response_error_hints": self._response_error_hints(response),
            }
            suffix = f" ({error_code})" if error_code else ""
            if status_code == 408 or status_code == 429 or status_code >= 500:
                raise RemoteRequestUnknown(
                    f"{path} 返回 {status_code}{suffix}，远端结果待确认",
                    http_status=status_code,
                    remote_error_code=error_code,
                    **response_meta,
                )
            raise RemoteRequestRejected(
                f"{path} 返回 {status_code}{suffix}",
                http_status=status_code,
                remote_error_code=error_code,
                **response_meta,
            )
        try:
            result = response.json()
        except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
            raise
        except Exception as exc:
            raise RemoteRequestUnknown(
                f"{path} 返回不是 JSON，远端结果待确认",
                http_status=status_code,
                remote_error_code="invalid_json",
            ) from exc
        if not isinstance(result, dict):
            raise RemoteRequestUnknown(
                f"{path} 返回格式异常，远端结果待确认",
                http_status=status_code,
                remote_error_code="invalid_response_shape",
            )
        if not result.get("success"):
            error_code = self._response_error_code(response) or "remote_rejected"
            raise RemoteRequestRejected(
                f"{path} 返回失败 ({error_code})",
                http_status=status_code,
                remote_error_code=error_code,
                response_error_shape=self._response_error_shape(response),
                response_error_hints=self._response_error_hints(response),
            )
        return result

    def prepare_begin(
        self, session: BrowserSession, access_token: str, new_email: str,
    ) -> _PreparedEmailChangePost:
        try:
            return self._prepare_post(
                session,
                "/backend-api/accounts/change_email/begin",
                access_token,
                {"email": str(new_email or "").strip()},
            )
        except Exception as exc:
            raise LocalRequestPrepareError("begin", type(exc).__name__) from exc

    def begin(
        self, session: BrowserSession, access_token: str, new_email: str,
        *, prepared: _PreparedEmailChangePost | None = None,
    ) -> dict:
        request = prepared if prepared is not None else self.prepare_begin(session, access_token, new_email)
        return self._post(session, request)

    def prepare_verify(
        self, session: BrowserSession, access_token: str, new_email: str, code: str,
    ) -> _PreparedEmailChangePost:
        try:
            return self._prepare_post(
                session,
                "/backend-api/accounts/change_email/verify",
                access_token,
                {"email": str(new_email or "").strip(), "code": str(code or "").strip()},
            )
        except Exception as exc:
            raise LocalRequestPrepareError("verify", type(exc).__name__) from exc

    def verify(
        self, session: BrowserSession, access_token: str, new_email: str, code: str,
        *, prepared: _PreparedEmailChangePost | None = None,
    ) -> dict:
        request = prepared if prepared is not None else self.prepare_verify(session, access_token, new_email, code)
        return self._post(session, request)
