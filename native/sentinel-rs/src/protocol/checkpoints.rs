//! 注册持久化确认及套餐查询的共享限速。
use super::{checkpoint_ack_timeout, emit, enabled, recv};
use anyhow::{bail, Context, Result};
use serde_json::{json, Value};

fn registration_checkpoint(kind: &str, email: &str) -> Result<()> {
    if !enabled() || std::env::var("SENTINEL_REGISTRATION_CHECKPOINTS").as_deref() != Ok("1") {
        return Ok(());
    }
    let challenge = uuid::Uuid::new_v4().to_string();
    emit(
        "checkpoint_prepare",
        json!({"kind": kind, "email": email, "challenge_id": challenge}),
    );
    let data = wait_for_checkpoint_ack(kind)?;
    validate_checkpoint_ack(&data, &challenge, kind)
}

/// 先由 Python 核验临时账号并持久化，确认后才允许执行可选后处理。
pub fn checkpoint_core(email: &str) -> Result<()> {
    registration_checkpoint("core", email)
}

/// 首查和条件复查均等待当前 worker 的共享限速许可。
pub fn wait_for_plan_slot() -> Result<()> {
    registration_checkpoint("plan_slot", "")
}

fn wait_for_checkpoint_ack(kind: &str) -> Result<Value> {
    let deadline = std::time::Instant::now() + checkpoint_ack_timeout();
    loop {
        let remaining = deadline.saturating_duration_since(std::time::Instant::now());
        if remaining.is_zero() {
            bail!("等待 checkpoint_ack 超时（{kind}）");
        }
        let ack = recv(remaining).context("等待 checkpoint_ack")?;
        match ack.get("type").and_then(Value::as_str) {
            Some("cancel" | "stop") => bail!("任务在 checkpoint_ack 前被取消（{kind}）"),
            Some("checkpoint_ack") => return Ok(ack.get("data").cloned().unwrap_or_default()),
            _ => {}
        }
    }
}

fn validate_checkpoint_ack(data: &Value, challenge: &str, kind: &str) -> Result<()> {
    if data.get("challenge_id").and_then(Value::as_str) != Some(challenge) {
        bail!("checkpoint_ack 的 challenge 不匹配（{kind}）");
    }
    if data.get("persisted").and_then(Value::as_bool) != Some(true) {
        match kind {
            "password" => bail!("本地未确认密码已落库，拒绝发送 user/register"),
            "totp" => bail!("本地未确认 TOTP 密钥已落库，拒绝发送 mfa activate"),
            other => bail!("本地未确认 {other} checkpoint 已落库"),
        }
    }
    Ok(())
}

/// 在发送 `user/register` 之前调用：Python 落库后回 ack，否则禁止继续。
pub fn checkpoint_password(email: &str, password: &str) -> Result<()> {
    if !enabled() {
        return Ok(());
    }
    let challenge = uuid::Uuid::new_v4().to_string();
    emit(
        "checkpoint_prepare",
        json!({"kind": "password", "email": email, "password": password, "challenge_id": challenge}),
    );
    let data = wait_for_checkpoint_ack("password")?;
    validate_checkpoint_ack(&data, &challenge, "password")
}

/// 在发送 `mfa/user/activate_enrollment` 之前调用：Python 暂存密钥后回 ack，否则禁止激活。
pub fn checkpoint_totp(email: &str, secret: &str) -> Result<()> {
    if !enabled() {
        return Ok(());
    }
    let challenge = uuid::Uuid::new_v4().to_string();
    emit(
        "checkpoint_prepare",
        json!({"kind": "totp", "email": email, "secret": secret, "challenge_id": challenge}),
    );
    let data = wait_for_checkpoint_ack("totp")?;
    validate_checkpoint_ack(&data, &challenge, "totp")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checkpoint_ack_validates_challenge_and_persisted_for_password_and_totp() {
        for kind in ["password", "totp", "core", "plan_slot"] {
            assert!(validate_checkpoint_ack(
                &json!({"challenge_id": "c1", "persisted": true}),
                "c1",
                kind
            )
            .is_ok());
            assert!(validate_checkpoint_ack(
                &json!({"challenge_id": "other", "persisted": true}),
                "c1",
                kind
            )
            .is_err());
            assert!(validate_checkpoint_ack(
                &json!({"challenge_id": "c1", "persisted": false}),
                "c1",
                kind
            )
            .is_err());
            assert!(validate_checkpoint_ack(&json!({"challenge_id": "c1"}), "c1", kind).is_err());
        }
    }
}
