"""旧协议 v2 内核的兼容导出；认证步骤只在无版本模块实现。"""
from core.kernels.protocol.local.steps.auth_requests import (
    PostJsonDependencies,
    _post_json,
    PasswordVerifyDependencies,
    _password_verify,
)
from core.kernels.protocol.local.steps.auth_mfa import (
    MfaIssueChallengeDependencies,
    _mfa_issue_challenge,
    MfaVerifyDependencies,
    _mfa_verify,
    TotpCodeDependencies,
    _totp_code,
    CompleteMfaDependencies,
    _complete_mfa,
)
from core.kernels.protocol.local.steps.auth_email import (
    CompleteEmailOtpDependencies,
    _complete_email_otp,
    StartEmailSessionDependencies,
    _start_email_session,
)
from core.kernels.protocol.local.steps.password_navigation import (
    OpenOfferedPasswordLoginDependencies,
    _open_offered_password_login,
)
