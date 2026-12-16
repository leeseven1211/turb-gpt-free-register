"""协议会话收尾；保留当前认证主因与任务控制信号。"""
from __future__ import annotations

from core.auth.protocol.auth_errors import _reraise_control


def close_session(session, *, recorder=None, result=None, primary_error=None, logger):
    """始终尝试关闭连接；已有认证异常优先于收尾产生的异常。"""
    pending = None
    if recorder is not None:
        try:
            succeeded = bool(result and result.get("ok"))
            recorder.finish_session(
                session, status="success" if succeeded else "failed",
                result_code="authenticated" if succeeded else (result or {}).get("error", "cancelled"),
            )
        except Exception as error:
            try:
                _reraise_control(error)
            except BaseException as control:
                pending = control
            logger.warning("[Protocol] 认证上下文收尾不可用")
    try:
        session.session.close()
    except Exception as error:
        try:
            _reraise_control(error)
        except BaseException as control:
            pending = pending or control
        logger.warning("[Protocol] 会话连接关闭未完成")
    if primary_error is None and pending is not None:
        raise pending
