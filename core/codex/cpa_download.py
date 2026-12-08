"""CPA 网页下载的脱敏网络计时与错误分类。"""

from enum import Enum
import logging
import socket
import ssl
import time

from core.network.wreq_transport import is_wreq_transport_error, synthetic_curl_code

logger = logging.getLogger(__name__)


class CpaTimingField(str, Enum):
    NAMELOOKUP_TIME = "namelookup_time"
    CONNECT_TIME = "connect_time"
    APPCONNECT_TIME = "appconnect_time"
    PRETRANSFER_TIME = "pretransfer_time"
    STARTTRANSFER_TIME = "starttransfer_time"
    TOTAL_TIME = "total_time"


CURL_INFOS = [
    CpaTimingField.NAMELOOKUP_TIME,
    CpaTimingField.CONNECT_TIME,
    CpaTimingField.APPCONNECT_TIME,
    CpaTimingField.PRETRANSFER_TIME,
    CpaTimingField.STARTTRANSFER_TIME,
    CpaTimingField.TOTAL_TIME,
]

PHASE_LABELS = {
    "auth_files": "读取文件列表",
    "auth_file_download": "下载凭证文件",
}

NETWORK_ERRORS_BY_CODE = {
    28: ("cpa_timeout", "CPA 请求超时"),
    6: ("cpa_dns_error", "CPA 地址解析失败"),
    5: ("cpa_proxy_error", "CPA 代理地址解析失败"),
    7: ("cpa_connect_error", "CPA 网络连接失败"),
    97: ("cpa_proxy_error", "CPA 代理连接失败"),
    55: ("cpa_send_error", "CPA 请求发送失败"),
    56: ("cpa_receive_error", "CPA 响应接收失败"),
    18: ("cpa_receive_error", "CPA 响应接收失败"),
    52: ("cpa_empty_response", "CPA 未返回响应"),
}


class CpaDownloadError(RuntimeError):
    def __init__(self, code: str, message: str, phase: str):
        super().__init__(f"{message}（{PHASE_LABELS[phase]}）")
        self.code = code


def _resolved_error_code(exc: BaseException) -> int | None:
    code = synthetic_curl_code(exc)
    if code is not None:
        return code
    if isinstance(exc, ssl.SSLCertVerificationError):
        return 60
    if isinstance(exc, ssl.SSLError):
        return 35
    if isinstance(exc, TimeoutError):
        return 28
    if isinstance(exc, socket.gaierror):
        return 6
    if isinstance(exc, ConnectionError):
        return 7
    try:
        from requests import exceptions as requests_errors
        if isinstance(exc, requests_errors.Timeout):
            return 28
        if isinstance(exc, requests_errors.SSLError):
            return 35
        if isinstance(exc, requests_errors.ProxyError):
            return 97
        if isinstance(exc, requests_errors.ConnectionError):
            return 7
        if isinstance(exc, requests_errors.ChunkedEncodingError):
            return 18
    except ImportError:
        pass
    return None


def _network_error(exc: BaseException, phase: str) -> tuple[CpaDownloadError, int]:
    code = _resolved_error_code(exc)
    if code == 60 or type(exc).__name__ == "CertificateVerifyError":
        return CpaDownloadError("cpa_tls_certificate_error", "CPA TLS 证书校验失败", phase), int(code or 60)
    if code == 35 or type(exc).__name__ == "SSLError":
        return CpaDownloadError("cpa_tls_error", "CPA TLS 连接失败", phase), int(code or 35)
    err_code, message = NETWORK_ERRORS_BY_CODE.get(
        code, ("cpa_transport_error", f"CPA 网络请求失败，错误码 {code if code is not None else '-'}")
    )
    return CpaDownloadError(err_code, message, phase), int(code or 0)


def error_payload(exc: CpaDownloadError) -> dict:
    return {"error": str(exc), "error_code": exc.code}


def _log_timing(start: float, phase: str, response, error: CpaDownloadError | None, curl_code: int):
    status = getattr(response, "status_code", 0)
    elapsed_ms = (time.perf_counter() - start) * 1000
    if error:
        log_level = logging.WARNING
    elif phase == "auth_files" or elapsed_ms >= 1000:
        log_level = logging.INFO
    else:
        log_level = logging.DEBUG
    if not logger.isEnabledFor(log_level):
        return

    infos = getattr(response, "infos", None) or {}
    dns, connect, tls, pretransfer, first_byte, total = [infos.get(field, 0.0) for field in CURL_INFOS]

    def ms(endpoint: float, predecessor: float = 0.0):
        return round(1000 * (endpoint - predecessor), 1) if endpoint > 0 and endpoint >= predecessor else "-"

    response_started = status > 0 and first_byte > 0
    logger.log(
        log_level,
        "CPA 下载网络阶段 phase=%s outcome=%s http_status=%s curl_code=%s "
        "dns_ms=%s connect_ms=%s tls_ms=%s response_wait_ms=%s body_ms=%s total_ms=%.1f",
        phase, error.code if error else "ok", status, curl_code, ms(dns), ms(connect, dns), ms(tls, connect),
        ms(first_byte, pretransfer) if response_started else "-", ms(total, first_byte) if response_started else "-",
        elapsed_ms,
    )


def send(session, method: str, url: str, *, phase: str, **kwargs):
    """只为 Web 下载入口记录传输阶段。"""
    if not phase:
        return session.request(method, url, **kwargs)
    started_at = time.perf_counter()
    try:
        response = session.request(method, url, **kwargs)
    except Exception as exc:
        if not (is_wreq_transport_error(exc) or _resolved_error_code(exc) is not None):
            raise
        error, code_num = _network_error(exc, phase)
        _log_timing(started_at, phase, getattr(exc, "response", None), error, code_num)
        raise error from exc
    if not 200 <= response.status_code < 300:
        error = CpaDownloadError("cpa_http_error", f"CPA 管理接口返回 HTTP {response.status_code}", phase)
        _log_timing(started_at, phase, response, error, 0)
        raise error
    _log_timing(started_at, phase, response, None, 0)
    return response
