//! 解析 2FA 响应，保留明确的失败原因，避免在错误中包含密钥或原始响应。

use anyhow::{bail, Context, Result};
use serde::Deserialize;

#[derive(Debug, Clone, Default, Deserialize, PartialEq, Eq)]
pub struct Factor {
    #[serde(default)]
    pub id: String,
}

#[derive(Debug, Clone, Default, Deserialize, PartialEq, Eq)]
pub struct EnrollResponse {
    #[serde(default)]
    pub secret: String,
    #[serde(default)]
    pub session_id: String,
    #[serde(default)]
    pub factor: Option<Factor>,
}

impl EnrollResponse {
    pub fn factor_id(&self) -> &str {
        self.factor.as_ref().map(|f| f.id.as_str()).unwrap_or("")
    }
}

/// `GET mfa_info` 响应。
#[derive(Debug, Clone, Default, Deserialize, PartialEq, Eq)]
pub struct MfaInfoResponse {
    #[serde(default)]
    pub mfa_enabled: bool,
    #[serde(default)]
    pub factors: Option<MfaFactors>,
}

#[derive(Debug, Clone, Default, Deserialize, PartialEq, Eq)]
pub struct MfaFactors {
    #[serde(default)]
    pub totp: Option<Factor>,
}

/// 解析 enroll 响应；`secret`/`session_id` 缺一即报错（与 Python 一致）。
pub fn parse_enroll(body: &str) -> Result<EnrollResponse> {
    let parsed: EnrollResponse =
        serde_json::from_str(body).context("mfa/enroll 响应不是合法 JSON")?;
    if parsed.secret.trim().is_empty() || parsed.session_id.trim().is_empty() {
        bail!("mfa/enroll 响应缺 secret/session_id");
    }
    Ok(parsed)
}

/// 解析 `mfa_info` 响应。
pub fn parse_mfa_info(body: &str) -> Result<MfaInfoResponse> {
    serde_json::from_str(body).context("mfa_info 响应不是合法 JSON")
}

/// 已经绑过 TOTP 就不要再 enroll（secret 取不回来）。
pub fn already_enrolled(info: &MfaInfoResponse) -> bool {
    info.mfa_enabled
        && info
            .factors
            .as_ref()
            .and_then(|f| f.totp.as_ref())
            .is_some()
}

/// 区分明确拒绝与不完整的激活回执，缺失布尔字段时无法断定激活结果。
pub fn parse_activate_success(body: &str) -> Result<bool> {
    let value: serde_json::Value =
        serde_json::from_str(body).context("activate_enrollment 响应不是合法 JSON")?;
    value
        .get("success")
        .and_then(|v| v.as_bool())
        .context("激活响应缺少布尔 success")
}
