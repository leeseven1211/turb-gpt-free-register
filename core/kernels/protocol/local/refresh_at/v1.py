# -*- coding: utf-8 -*-
"""兼容旧导入的无版本协议步骤门面。

完整 v1 登录刷新状态机已退役；共用步骤只在 ``steps`` 中实现一份。
"""
from core.kernels.protocol.local.steps.login_bootstrap import (
    ClearOptionalBootstrapCircuitDependencies,
    NetworkPreflightWithRetryDependencies,
    SessionIdentityPayloadDependencies,
    WarmAuthenticatedSessionDependencies,
    WarmProtocolLoginContextDependencies,
    _clear_optional_bootstrap_circuit,
    _network_preflight_with_retry,
    _session_identity_payload,
    _warm_authenticated_session,
    _warm_protocol_login_context,
)
from core.kernels.protocol.local.steps.login_otp import (
    ValidateWithRetryDependencies,
    _validate_with_retry,
)

__all__ = [
    "ClearOptionalBootstrapCircuitDependencies",
    "NetworkPreflightWithRetryDependencies",
    "SessionIdentityPayloadDependencies",
    "ValidateWithRetryDependencies",
    "WarmAuthenticatedSessionDependencies",
    "WarmProtocolLoginContextDependencies",
    "_clear_optional_bootstrap_circuit",
    "_network_preflight_with_retry",
    "_session_identity_payload",
    "_validate_with_retry",
    "_warm_authenticated_session",
    "_warm_protocol_login_context",
]
