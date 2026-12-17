//! 注册主流程的登录后处理编排：session 上报 → 可选预热 → 可选查套餐 → 可选 2FA。

use crate::fingerprint::DeviceFingerprint;
use crate::flow::{auth, bootstrap, chatgpt, http, plan, session, twofa_flow};
use crate::protocol;
use serde_json::{json, Value as JsonValue};
use tracing::warn;

/// 在注册完成并拿到 `access_token` 后执行同会话后处理；任意可选步骤失败只记诊断并返回 `None`。
pub async fn run_registration_postprocess(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    chatgpt_ctx: &chatgpt::ChatgptContext,
    email: &str,
    handoff: &auth::OAuthHandoff,
    fp: Option<&DeviceFingerprint>,
    enable_2fa: bool,
) -> Option<String> {
    if !handoff.has_access_token() {
        if enable_2fa {
            warn!("2FA：未拿到 access_token（oauth 交换失败），跳过 enroll/activate");
        }
        return None;
    }

    let session_payload =
        session_payload_for_core(handoff.session_json.clone(), &handoff.access_token);
    let emit_session = || {
        let cookies = http.cookie_snapshot(session::TRUSTED_SESSION_HOSTS);
        protocol::emit_session(&session_payload, &cookies, builder.device_id());
    };
    emit_session();
    if protocol::checkpoint_core(email).is_err() {
        warn!("[postprocess] 核心账号落库未确认，跳过可选后处理");
        return None;
    }

    let secret = run_optional_steps(
        http,
        builder,
        chatgpt_ctx,
        email,
        &handoff.access_token,
        fp,
        enable_2fa,
    )
    .await;
    // 各步骤均可能更新或清除 Cookie，跳过或失败时同样回传最终快照。
    emit_session();
    secret
}

async fn run_optional_steps(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    chatgpt_ctx: &chatgpt::ChatgptContext,
    email: &str,
    access_token: &str,
    fp: Option<&DeviceFingerprint>,
    enable_2fa: bool,
) -> Option<String> {
    let boot_cfg = bootstrap::BootstrapConfig::from_env();
    if boot_cfg.enabled {
        protocol::progress("bootstrap", "running", Some("Rust 内核执行登录态预热"));
        let outcome = bootstrap::run_authenticated_bootstrap(
            http,
            builder,
            chatgpt_ctx,
            access_token,
            fp,
            &boot_cfg,
        )
        .await;
        let state = if outcome.ok { "success" } else { "failed" };
        let detail = outcome.error.clone();
        protocol::emit_bootstrap(json!(outcome));
        protocol::progress("bootstrap", state, detail.as_deref());
    }

    let plan_cfg = plan::PlanCheckConfig::from_env();
    if plan_cfg.enabled {
        protocol::progress("plan_check", "running", Some("Rust 内核查询账号套餐与额度"));
        let outcome = plan::run_registration_plan_check(
            http,
            builder,
            chatgpt_ctx,
            access_token,
            fp,
            &plan_cfg,
        )
        .await;
        let state = if outcome.ok { "success" } else { "failed" };
        let detail = outcome.error.clone();
        protocol::emit_plan_check(json!(outcome));
        protocol::progress("plan_check", state, detail.as_deref());
    }

    if !enable_2fa {
        protocol::emit_twofa(json!({ "enabled": false, "ok": true }));
        return None;
    }

    protocol::progress("twofa", "running", Some("Rust 内核设置 Authenticator 2FA"));
    let cfg = twofa_flow::TwofaSetupConfig::default();
    let outcome =
        twofa_flow::setup_totp(http, builder, chatgpt_ctx, access_token, &cfg, |secret| {
            protocol::checkpoint_totp(email, secret)
        })
        .await;
    let state = if outcome.ok { "success" } else { "failed" };
    let detail = outcome.error.clone();
    protocol::emit_twofa(outcome.to_protocol_event(true));
    protocol::progress("twofa", state, detail.as_deref());
    if !outcome.ok {
        warn!(
            "[postprocess] 2FA 未完成（已保留核心账号与 AT）：{}",
            outcome.error.as_deref().unwrap_or("未知错误")
        );
        return None;
    }
    outcome.secret
}

/// OAuth 交换成功但会话未提供 AT 时，只交付已取得的 AT。
pub fn empty_session_payload(access_token: &str) -> JsonValue {
    json!({ "accessToken": access_token })
}

/// 统一会话字段名。保留上游实际返回的 AT，交给核心检查点核对身份。
fn session_payload_for_core(payload: Option<JsonValue>, access_token: &str) -> JsonValue {
    let Some(JsonValue::Object(mut object)) = payload else {
        return empty_session_payload(access_token);
    };
    let token = |field| {
        object
            .get(field)
            .and_then(JsonValue::as_str)
            .filter(|s| !s.is_empty())
    };
    let canonical = token("accessToken");
    let legacy = token("access_token");
    if let (Some(left), Some(right)) = (canonical, legacy) {
        if left != right {
            // 不能用字段顺序在矛盾的会话身份中选边。
            return JsonValue::Null;
        }
    }
    let Some(supplied) = canonical.or(legacy) else {
        return empty_session_payload(access_token);
    };
    if canonical.is_none() {
        object.insert("accessToken".into(), JsonValue::String(supplied.to_owned()));
    }
    object.remove("access_token");
    JsonValue::Object(object)
}

#[cfg(test)]
mod tests {
    use super::session_payload_for_core;
    use serde_json::json;

    #[test]
    fn session_payload_fills_or_normalizes_only_missing_token() {
        assert_eq!(
            session_payload_for_core(None, "at-fallback"),
            json!({"accessToken": "at-fallback"})
        );
        assert_eq!(
            session_payload_for_core(
                Some(json!({"access_token": "at-snake", "user": {}})),
                "at-fallback"
            )["accessToken"],
            "at-snake"
        );
        assert_eq!(
            session_payload_for_core(Some(json!({"user": {"id": "unconfirmed"}})), "at-fallback"),
            json!({"accessToken": "at-fallback"})
        );
        assert_eq!(
            session_payload_for_core(Some(json!({"accessToken": "at-other"})), "at-fallback")
                ["accessToken"],
            "at-other"
        );
        assert!(session_payload_for_core(
            Some(json!({"accessToken": "at-fallback", "access_token": "at-other"})),
            "at-fallback"
        )
        .is_null());
    }
}
