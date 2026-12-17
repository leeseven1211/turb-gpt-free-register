//! `flow::twofa_flow` 离线 Mock HTTP 集成测试（不触网）。

use anyhow::bail;
use sentinel_rs::flow::twofa_flow::{setup_totp_with_base, TwofaErrorKind};
use serde_json::json;
use std::sync::{Arc, Mutex};

#[path = "support/registration_http.rs"]
mod registration_http;
use registration_http::{spawn_mock_server, RecordedRequest};

const TEST_SECRET: &str = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ";

#[path = "support/twofa_fixtures.rs"]
mod twofa_fixtures;
use twofa_fixtures::fixtures;

fn hval<'a>(req: &'a RecordedRequest, k: &str) -> Option<&'a str> {
    req.headers
        .iter()
        .find(|(n, _)| n == k)
        .map(|(_, v)| v.as_str())
}

#[tokio::test]
async fn twofa_success_runs_checkpoint_before_activate_with_chatgpt_headers() {
    let (client, builder, ctx, cfg) = fixtures();
    let events = Arc::new(Mutex::new(Vec::<&'static str>::new()));
    let ev_srv = Arc::clone(&events);
    let (base, server) = spawn_mock_server(move |req, _| {
        if req.target.ends_with("/accounts/mfa/enroll") {
            ev_srv.lock().unwrap().push("enroll");
            (
                200,
                json!({"secret": TEST_SECRET, "session_id": "mfa-sess-1"}).to_string(),
            )
        } else {
            ev_srv.lock().unwrap().push("activate");
            (200, r#"{"success":true}"#.into())
        }
    });
    let ev_cb = Arc::clone(&events);
    let out = setup_totp_with_base(&client, &builder, &ctx, "at-2fa", &base, &cfg, |secret| {
        assert_eq!(secret, TEST_SECRET);
        ev_cb.lock().unwrap().push("checkpoint");
        Ok(())
    })
    .await;
    let reqs = server.finish();

    assert!(out.ok);
    assert_eq!(out.secret.as_deref(), Some(TEST_SECRET));
    assert_eq!(
        *events.lock().unwrap(),
        vec!["enroll", "checkpoint", "activate"]
    );
    assert_eq!(reqs.len(), 2);
    assert_eq!(hval(&reqs[0], "oai-device-id"), Some("did-2fa-1"));
    assert_eq!(hval(&reqs[0], "oai-session-id"), Some(ctx.oai_session_id()));
    assert_eq!(hval(&reqs[0], "authorization"), Some("Bearer at-2fa"));
    let ev_json = out.to_protocol_event(true).to_string();
    assert!(!ev_json.contains(TEST_SECRET));
    assert!(!serde_json::to_string(&out).unwrap().contains(TEST_SECRET));
    assert!(!format!("{out:?}").contains(TEST_SECRET));
}

#[tokio::test]
async fn twofa_401_does_not_reauth_or_call_checkpoint() {
    let (client, builder, ctx, cfg) = fixtures();
    let (base, server) = spawn_mock_server(|_, _| (401, r#"{"detail":"reauth required"}"#.into()));
    let mut called = false;
    let out = setup_totp_with_base(&client, &builder, &ctx, "at-2fa", &base, &cfg, |_| {
        called = true;
        Ok(())
    })
    .await;
    let reqs = server.finish();
    assert!(!out.ok && !called);
    assert_eq!(out.enroll_attempts, 1);
    assert_eq!(out.activate_attempts, 0);
    assert_eq!(out.http_status, Some(401));
    assert_eq!(out.error_kind, Some(TwofaErrorKind::AuthRequired401));
    assert_eq!(
        out.to_protocol_event(true)["error_detail"],
        "reauth required"
    );
    assert!(out
        .error
        .unwrap()
        .contains("HTTP 401，远端说明=reauth required"));
    assert_eq!(reqs.len(), 1);
}

#[tokio::test]
async fn twofa_checkpoint_failure_blocks_activate() {
    let (client, builder, ctx, cfg) = fixtures();
    let (base, server) = spawn_mock_server(|_, _| {
        (
            200,
            json!({"secret": TEST_SECRET, "session_id": "mfa-sess-2"}).to_string(),
        )
    });
    let out = setup_totp_with_base(&client, &builder, &ctx, "at-2fa", &base, &cfg, |secret| {
        bail!("检查点异常包含私有字段 {secret}")
    })
    .await;
    let reqs = server.finish();
    assert!(!out.ok);
    assert_eq!(out.error_kind, Some(TwofaErrorKind::CheckpointFailed));
    assert!(!out
        .to_protocol_event(true)
        .to_string()
        .contains(TEST_SECRET));
    assert_eq!(out.activate_attempts, 0);
    assert_eq!(reqs.len(), 1);
}

#[tokio::test]
async fn twofa_activate_rejects_success_false() {
    let (client, builder, ctx, cfg) = fixtures();
    let (base, server) = spawn_mock_server(|req, _| {
        if req.target.ends_with("/enroll") {
            (
                200,
                json!({"secret": TEST_SECRET, "session_id": "s"}).to_string(),
            )
        } else {
            (
                200,
                r#"{"success":false,"error":{"message":"验证码已经失效。"}}"#.into(),
            )
        }
    });
    let out =
        setup_totp_with_base(&client, &builder, &ctx, "at-2fa", &base, &cfg, |_| Ok(())).await;
    server.finish();
    assert!(!out.ok);
    assert_eq!(out.error_kind, Some(TwofaErrorKind::ActivateRejected));
    assert_eq!(out.error_detail.as_deref(), Some("验证码已经失效。"));
    assert!(out
        .error
        .unwrap()
        .contains("HTTP 200，返回 success=false，远端说明=验证码已经失效。"));
}

#[tokio::test]
async fn twofa_activate_400_retries_only_stale_code_not_already_enabled() {
    let (client, builder, ctx, cfg) = fixtures();
    let (base_ok, s_ok) = spawn_mock_server(|req, idx| {
        if req.target.ends_with("/enroll") {
            (
                200,
                json!({"secret": TEST_SECRET, "session_id": "s"}).to_string(),
            )
        } else if idx == 2 {
            (
                400,
                r#"{"error":{"code":"invalid_code","message":"TOTP code stale"}}"#.into(),
            )
        } else {
            assert!(req.body.contains("factor_type"));
            (200, r#"{"success":true}"#.into())
        }
    });
    let out_ok = setup_totp_with_base(
        &client,
        &builder,
        &ctx,
        "at-2fa",
        &base_ok,
        &cfg,
        |_| Ok(()),
    )
    .await;
    let reqs_ok = s_ok.finish();
    assert!(out_ok.ok && out_ok.activate_attempts == 2 && reqs_ok.len() == 3);

    let (base_no, s_no) = spawn_mock_server(|req, _| {
        if req.target.ends_with("/enroll") {
            (
                200,
                json!({"secret": TEST_SECRET, "session_id": "s"}).to_string(),
            )
        } else {
            (
                400,
                r#"{"error":{"code":"already_enabled","message":"already enabled"}}"#.into(),
            )
        }
    });
    let out_no = setup_totp_with_base(
        &client,
        &builder,
        &ctx,
        "at-2fa",
        &base_no,
        &cfg,
        |_| Ok(()),
    )
    .await;
    let reqs_no = s_no.finish();
    assert!(!out_no.ok && out_no.activate_attempts == 1 && reqs_no.len() == 2);
    assert_eq!(out_no.error_code.as_deref(), Some("already_enabled"));
    assert_eq!(out_no.error_detail.as_deref(), Some("already enabled"));
}

#[tokio::test]
async fn twofa_enroll_never_reports_untrusted_error_fields() {
    let (client, builder, ctx, cfg) = fixtures();
    for payload in [
        json!({"error": format!("private {TEST_SECRET}")}),
        json!({"error": {"code": TEST_SECRET, "message": TEST_SECRET}}),
        json!({"error_code": TEST_SECRET}),
    ] {
        let (base, server) = spawn_mock_server(move |_, _| (403, payload.to_string()));
        let out =
            setup_totp_with_base(&client, &builder, &ctx, "at-2fa", &base, &cfg, |_| Ok(())).await;
        server.finish();
        assert_eq!(out.error_code, None);
        assert_eq!(out.error.as_deref(), Some("MFA enroll HTTP 403"));
        assert!(!out
            .to_protocol_event(true)
            .to_string()
            .contains(TEST_SECRET));
    }
}

#[tokio::test]
async fn twofa_activate_401_keeps_stage_without_private_detail() {
    let (client, builder, ctx, cfg) = fixtures();
    let (base, server) = spawn_mock_server(|_, n| {
        if n == 1 {
            (
                200,
                json!({"secret": TEST_SECRET, "session_id": "s"}).to_string(),
            )
        } else {
            (
                401,
                json!({"error": {"code": TEST_SECRET, "message": TEST_SECRET}}).to_string(),
            )
        }
    });
    let out =
        setup_totp_with_base(&client, &builder, &ctx, "at-2fa", &base, &cfg, |_| Ok(())).await;
    server.finish();
    assert_eq!(out.activate_attempts, 1);
    assert_eq!(out.error_code, None);
    assert_eq!(out.error.as_deref(), Some("MFA activate HTTP 401"));
    assert!(!out
        .to_protocol_event(true)
        .to_string()
        .contains(TEST_SECRET));
}

#[tokio::test]
async fn twofa_activate_unknown_does_not_submit_again_or_confirm_secret() {
    for (status, expected) in [
        (0, "MFA activate 传输失败"),
        (408, "MFA activate HTTP 408（请求超时）"),
        (502, "MFA activate HTTP 502"),
        (503, "MFA activate HTTP 503，远端说明=Service unavailable."),
        (200, "MFA activate HTTP 200，缺少明确的激活成功回执"),
        (204, "MFA activate HTTP 204，缺少明确的激活成功回执"),
    ] {
        let (client, builder, ctx, cfg) = fixtures();
        let (base, server) = spawn_mock_server(move |_, n| {
            if n == 1 {
                (
                    200,
                    json!({"secret": TEST_SECRET, "session_id": "s"}).to_string(),
                )
            } else if status == 503 {
                (
                    503,
                    r#"{"error":{"message":"Service unavailable."}}"#.into(),
                )
            } else {
                (status, json!({"error": TEST_SECRET}).to_string())
            }
        });
        let mut checkpoints = 0;
        let out = setup_totp_with_base(&client, &builder, &ctx, "at-2fa", &base, &cfg, |_| {
            checkpoints += 1;
            Ok(())
        })
        .await;
        let requests = server.finish();
        assert_eq!(checkpoints, 1);
        assert_eq!(requests.len(), 2);
        assert_eq!(out.activate_attempts, 1);
        assert!(!out.ok && out.secret.is_none());
        assert_eq!(out.http_status, (status != 0).then_some(status));
        let event = out.to_protocol_event(true);
        assert_eq!(event["error_kind"], "activate_unknown");
        assert_eq!(event["error"], expected);
        assert!(!event.to_string().contains(TEST_SECRET));
    }
}
