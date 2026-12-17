//! 原生改密与设备探针的专用协议。
use super::{checkpoint_ack_timeout, emit, enabled, recv, wait_for, VERSION};
use anyhow::{bail, Result};
use serde_json::{json, Value};
use std::time::Duration;

/// Password reset has no filesystem or account-store access in the child.
pub fn handshake_password_reset() -> Result<Value> {
    if !enabled() {
        bail!("password-reset requires the private JSON Lines protocol");
    }
    emit(
        "ready",
        json!({
            "v": VERSION,
            "build": env!("CARGO_PKG_VERSION"),
            "capabilities": ["password_reset", "otp", "password_commit", "password_dispatch", "strict_replay"],
        }),
    );
    let start = wait_for("start", Duration::from_secs(60))?;
    Ok(start.get("data").cloned().unwrap_or_default())
}

pub fn handshake_device_probe() -> Result<Value> {
    if !enabled() {
        bail!("device-probe requires the private JSON Lines protocol");
    }
    emit(
        "ready",
        json!({"v": VERSION, "build": env!("CARGO_PKG_VERSION"), "capabilities": ["device_probe", "strict_replay"]}),
    );
    let start = wait_for("start", Duration::from_secs(60))?;
    Ok(start.get("data").cloned().unwrap_or_default())
}

fn validate_password_commit_response(data: &Value, request_id: &str) -> Result<String> {
    if data.get("request_id").and_then(Value::as_str) != Some(request_id)
        || data.get("persisted").and_then(Value::as_bool) != Some(true)
    {
        bail!("password candidate was not durably acknowledged");
    }
    let candidate = data
        .get("candidate")
        .and_then(Value::as_str)
        .unwrap_or_default();
    if candidate.is_empty() {
        bail!("password candidate is missing");
    }
    Ok(candidate.to_string())
}

fn validate_password_dispatch_response(data: &Value, request_id: &str) -> Result<()> {
    if data.get("request_id").and_then(Value::as_str) != Some(request_id)
        || data.get("allowed").and_then(Value::as_bool) != Some(true)
    {
        bail!("password dispatch was not fenced and acknowledged");
    }
    Ok(())
}

fn wait_for_password_ack(kind: &str) -> Result<Value> {
    let deadline = std::time::Instant::now() + checkpoint_ack_timeout();
    loop {
        let remaining = deadline.saturating_duration_since(std::time::Instant::now());
        if remaining.is_zero() {
            bail!("password checkpoint acknowledgement timed out");
        }
        let message = recv(remaining)?;
        match message.get("type").and_then(Value::as_str) {
            Some("cancel" | "stop") => bail!("password reset was cancelled before dispatch"),
            Some(received) if received == kind => {
                return Ok(message.get("data").cloned().unwrap_or_default());
            }
            _ => {}
        }
    }
}

/// The candidate is generated and committed only by the Python checkpoint owner.
pub fn request_password_commit(email: &str) -> Result<String> {
    if !enabled() {
        bail!("password candidate requires the private protocol");
    }
    let request_id = uuid::Uuid::new_v4().to_string();
    emit(
        "password_commit",
        json!({"request_id": request_id, "email": email}),
    );
    let response = wait_for_password_ack("password_commit_response")?;
    validate_password_commit_response(&response, &request_id)
}

/// Called after Sentinel and the final request are ready, immediately before send.
pub fn request_password_dispatch(email: &str) -> Result<()> {
    if !enabled() {
        bail!("password dispatch requires the private protocol");
    }
    let request_id = uuid::Uuid::new_v4().to_string();
    emit(
        "password_dispatch",
        json!({"request_id": request_id, "email": email}),
    );
    let response = wait_for_password_ack("password_dispatch_response")?;
    validate_password_dispatch_response(&response, &request_id)
}

#[cfg(test)]
mod password_reset_tests {
    use super::*;

    #[test]
    fn commit_response_requires_matching_request_and_durable_candidate() {
        let accepted =
            json!({"request_id": "r1", "persisted": true, "candidate": "saved-password"});
        assert_eq!(
            validate_password_commit_response(&accepted, "r1").unwrap(),
            "saved-password"
        );
        for rejected in [
            json!({"request_id": "other", "persisted": true, "candidate": "saved-password"}),
            json!({"request_id": "r1", "persisted": false, "candidate": "saved-password"}),
            json!({"request_id": "r1", "persisted": true, "candidate": ""}),
        ] {
            assert!(validate_password_commit_response(&rejected, "r1").is_err());
        }
    }

    #[test]
    fn dispatch_response_requires_matching_request_and_explicit_permission() {
        assert!(validate_password_dispatch_response(
            &json!({"request_id": "r2", "allowed": true}),
            "r2"
        )
        .is_ok());
        assert!(validate_password_dispatch_response(
            &json!({"request_id": "r2", "allowed": false}),
            "r2"
        )
        .is_err());
        assert!(validate_password_dispatch_response(
            &json!({"request_id": "other", "allowed": true}),
            "r2"
        )
        .is_err());
        assert!(validate_password_dispatch_response(&json!({"request_id": "r2"}), "r2").is_err());
    }
}
