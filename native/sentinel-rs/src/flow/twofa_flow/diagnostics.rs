//! 2FA 协议回执与诊断。只上报已确认的状态、允许的错误码和脱敏的说明。
use crate::flow::remote_error;
use serde::Serialize;
use serde_json::{json, Value as JsonValue};
use std::time::Instant;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum TwofaErrorKind {
    AuthRequired401,
    HttpError,
    TransportError,
    CheckpointFailed,
    ActivateRejected,
    ActivateUnknown,
    InvalidResponse,
}

#[derive(Clone, Serialize, PartialEq, Eq)]
pub struct TwofaOutcome {
    pub ok: bool,
    #[serde(skip_serializing)]
    pub secret: Option<String>,
    pub http_status: Option<u16>,
    pub error_kind: Option<TwofaErrorKind>,
    pub error_code: Option<String>,
    pub error_detail: Option<String>,
    pub error: Option<String>,
    pub enroll_attempts: u32,
    pub activate_attempts: u32,
    pub elapsed_ms: u64,
}

impl std::fmt::Debug for TwofaOutcome {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        self.to_protocol_event(true).fmt(f)
    }
}

impl TwofaOutcome {
    /// 生成可安全跨进程上报的诊断载荷（不含 `secret` 明文）。
    pub fn to_protocol_event(&self, enabled: bool) -> JsonValue {
        json!({
            "enabled": enabled,
            "ok": self.ok,
            "http_status": self.http_status,
            "error_kind": self.error_kind,
            "error_code": self.error_code,
            "error_detail": self.error_detail,
            "error": self.error,
            "enroll_attempts": self.enroll_attempts,
            "activate_attempts": self.activate_attempts,
            "elapsed_ms": self.elapsed_ms,
        })
    }
}

pub(super) struct Failure {
    pub(super) http_status: Option<u16>,
    pub(super) kind: TwofaErrorKind,
    pub(super) code: Option<String>,
    pub(super) detail: Option<String>,
    pub(super) message: String,
}

impl Failure {
    pub(super) fn response(op: &str, status: u16, body: &str, kind: TwofaErrorKind) -> Self {
        let (code, _) = extract_error_meta(body);
        let detail = remote_error::detail(body);
        let mut message = format!("MFA {op} HTTP {status}");
        match kind {
            TwofaErrorKind::ActivateUnknown if status == 408 => message.push_str("（请求超时）"),
            TwofaErrorKind::ActivateUnknown if (200..300).contains(&status) => {
                message.push_str("，缺少明确的激活成功回执");
            }
            TwofaErrorKind::ActivateRejected => message.push_str("，返回 success=false"),
            TwofaErrorKind::InvalidResponse => message.push_str("，响应字段缺失或格式无效"),
            _ => {}
        }
        if let Some(value) = &code {
            message.push_str(&format!(" code={value}"));
        }
        if let Some(text) = &detail {
            message.push_str(&format!("，远端说明={text}"));
        }
        Self {
            http_status: Some(status),
            kind,
            code,
            detail,
            message,
        }
    }

    pub(super) fn local(kind: TwofaErrorKind, message: &str) -> Self {
        Self {
            http_status: None,
            kind,
            code: None,
            detail: None,
            message: message.into(),
        }
    }
}

pub(super) fn finish_err(
    started: Instant,
    enroll_attempts: u32,
    activate_attempts: u32,
    fail: Failure,
) -> TwofaOutcome {
    TwofaOutcome {
        ok: false,
        secret: None,
        http_status: fail.http_status,
        error_kind: Some(fail.kind),
        error_code: fail.code,
        error_detail: fail.detail,
        error: Some(fail.message),
        enroll_attempts,
        activate_attempts,
        elapsed_ms: started.elapsed().as_millis() as u64,
    }
}

pub(super) fn extract_error_meta(body: &str) -> (Option<String>, bool) {
    let Ok(JsonValue::Object(root)) = serde_json::from_str::<JsonValue>(body) else {
        return (None, activation_400_is_retryable("", "", ""));
    };
    let err_value = root.get("error");
    let err_obj = err_value.and_then(JsonValue::as_object).unwrap_or(&root);
    let pick = |keys: &[&str]| {
        keys.iter()
            .find_map(|k| err_obj.get(*k).and_then(JsonValue::as_str))
            .map(str::trim)
            .unwrap_or("")
    };
    // 沿用原分类字段和优先级。额外展示的解释绝不参与 400 重试判定。
    let code = pick(&["code", "error_code"]);
    let safe_code = match code {
        "already_enabled"
        | "invalid_code"
        | "invalid_otp"
        | "otp_expired"
        | "session_expired"
        | "rate_limit_exceeded"
        | "too_many_requests"
        | "access_denied" => Some(code.to_owned()),
        _ => None,
    };
    let raw = if code.is_empty() {
        root.get("error").and_then(JsonValue::as_str).unwrap_or("")
    } else {
        code
    };
    let err_type = short_text(pick(&["type", "error_type"]), 64);
    let detail = short_text(pick(&["detail", "message", "error_description"]), 160);
    (
        safe_code,
        activation_400_is_retryable(&short_text(raw, 64), &err_type, &detail),
    )
}

pub fn activation_400_is_retryable(code: &str, error_type: &str, detail: &str) -> bool {
    let full = format!("{code} {error_type} {detail}").to_ascii_lowercase();
    for bad in [
        "invalid url",
        "route",
        "not found",
        "unsupported",
        "not supported",
        "already enabled",
        "already active",
        "duplicate factor",
        "unknown factor",
    ] {
        if full.contains(bad) {
            return false;
        }
    }
    if full.trim().is_empty() {
        return true;
    }
    let cd = format!("{code} {detail}").to_ascii_lowercase();
    [
        "code",
        "otp",
        "totp",
        "verification",
        "enrollment",
        "session",
        "expired",
        "stale",
    ]
    .iter()
    .any(|k| cd.contains(k))
}

fn short_text(text: &str, max_chars: usize) -> String {
    text.trim().chars().take(max_chars).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn display_fallback_does_not_change_activation_retry() {
        let body = r#"{"error":{"code":"access_denied"},"detail":"The code expired."}"#;
        assert!(!extract_error_meta(body).1);
        let failure = Failure::response("activate", 400, body, TwofaErrorKind::HttpError);
        assert_eq!(failure.detail.as_deref(), Some("The code expired."));
        assert!(failure
            .message
            .contains("HTTP 400 code=access_denied，远端说明=The code expired."));
        assert!(
            extract_error_meta(r#"{"error":{"code":"invalid_code"},"message":"already enabled"}"#)
                .1
        );
    }
}
