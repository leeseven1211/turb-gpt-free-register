//! `flow::plan` 离线 Mock HTTP 集成测试（不触网）。

use base64::Engine as _;
use sentinel_rs::fingerprint::DeviceFingerprint;
use sentinel_rs::flow::auth::AuthRequestBuilder;
use sentinel_rs::flow::chatgpt::ChatgptContext;
use sentinel_rs::flow::http::{Client, RetryPolicy};
use sentinel_rs::flow::plan::{run_registration_plan_check_with_base, PlanCheckConfig};
use serde_json::json;

#[path = "support/registration_http.rs"]
mod registration_http;
use registration_http::spawn_mock_server;

fn sample_token(acct_id: &str) -> String {
    let payload = json!({"https://api.openai.com/auth": {"chatgpt_account_id": acct_id}});
    let seg = base64::engine::general_purpose::URL_SAFE_NO_PAD.encode(payload.to_string());
    format!("h.{seg}.s")
}

fn env_fixtures() -> (
    Client,
    DeviceFingerprint,
    AuthRequestBuilder,
    ChatgptContext,
    String,
) {
    let fp = DeviceFingerprint::generate_for_country(Some("plan-seed"), Some("JP"));
    let client =
        Client::build_strict(&fp.user_agent, None, RetryPolicy::default(), &fp.emulation).unwrap();
    let builder =
        AuthRequestBuilder::new(&fp.user_agent, &fp.lang_full, "did-plan-1").with_fingerprint(&fp);
    let ctx = ChatgptContext::new();
    (client, fp, builder, ctx, sample_token("acct-plan-1"))
}

fn hvals<'a>(headers: &'a [(String, String)], key: &str) -> Vec<&'a str> {
    headers
        .iter()
        .filter(|(k, _)| k == key)
        .map(|(_, v)| v.as_str())
        .collect()
}

#[tokio::test]
async fn plan_disabled_sends_zero_requests() {
    let (client, fp, builder, ctx, at) = env_fixtures();
    let cfg = PlanCheckConfig::default();
    let out = run_registration_plan_check_with_base(
        &client,
        &builder,
        &ctx,
        &at,
        Some(&fp),
        &cfg,
        "http://127.0.0.1:9/backend-api",
    )
    .await;
    assert!(!out.enabled && out.ok && out.initial.is_none() && !out.recheck_triggered);
}

#[tokio::test]
async fn plan_check_sends_expected_headers_once_for_free_without_promo() {
    let (client, fp, builder, ctx, at) = env_fixtures();
    let (base, server) = spawn_mock_server(|req, _| {
        if req.target.contains("/accounts/check/") {
            (200, json!({"accounts": {"acct-plan-1": {"account": {"plan_type": "free"}, "entitlement": {"subscription_plan": "chatgptfreeplan"}, "eligible_promo_campaigns": {"plus": null}}}}).to_string())
        } else {
            (200, json!({"rate_limit": {"primary_window": {"limit_window_seconds": 18000, "used_percent": 5}}}).to_string())
        }
    });
    let cfg = PlanCheckConfig {
        enabled: true,
        timeout_secs: 5,
        max_attempts: 2,
        retry_delay_ms: 1,
        ..PlanCheckConfig::default()
    };
    let out =
        run_registration_plan_check_with_base(&client, &builder, &ctx, &at, Some(&fp), &cfg, &base)
            .await;
    let reqs = server.finish();

    assert!(out.ok && !out.recheck_triggered);
    assert!(out.initial.as_ref().unwrap().ok);
    assert!(out.recheck.is_none());

    let targets: Vec<&str> = reqs.iter().map(|r| r.target.as_str()).collect();
    assert_eq!(
        targets,
        vec![
            "/backend-api/accounts/check/v4-2023-04-27?timezone_offset_min=-540",
            "/backend-api/wham/usage",
        ]
    );
    assert_eq!(
        hvals(&reqs[0].headers, "chatgpt-account-id"),
        vec!["acct-plan-1"]
    );
    assert_eq!(
        hvals(&reqs[0].headers, "x-openai-target-path"),
        vec!["/backend-api/accounts/check/v4-2023-04-27"]
    );
    assert_eq!(hvals(&reqs[1].headers, "openai-beta"), vec!["codex-1"]);
    assert_eq!(hvals(&reqs[1].headers, "originator"), vec!["Codex Desktop"]);
    assert_eq!(hvals(&reqs[1].headers, "oai-language"), vec!["zh-CN"]);
}

#[tokio::test]
async fn plan_check_skips_recheck_when_plus_promo_present_and_tolerates_quota_error() {
    let (client, fp, builder, ctx, at) = env_fixtures();
    let (base, server) = spawn_mock_server(|req, _| {
        if req.target.starts_with("/accounts/check/") || req.target.contains("/accounts/check/") {
            (200, json!({"accounts": {"acct-plan-1": {"account": {"plan_type": "free"}, "eligible_promo_campaigns": {"plus": {"id": "plus-pct-off", "metadata": {"discount": {"percentage": 50}}}}}}}).to_string())
        } else {
            (500, r#"{"error":"quota unavailable"}"#.into())
        }
    });
    let cfg = PlanCheckConfig {
        enabled: true,
        timeout_secs: 5,
        max_attempts: 2,
        retry_delay_ms: 1,
        ..PlanCheckConfig::default()
    };
    let out =
        run_registration_plan_check_with_base(&client, &builder, &ctx, &at, Some(&fp), &cfg, &base)
            .await;
    let reqs = server.finish();
    assert!(out.ok && !out.recheck_triggered);
    let init = out.initial.unwrap();
    assert_eq!(init.quota_status, "failed");
    assert_eq!(init.quota_http_status, Some(500));
    assert_eq!(
        init.quota_error.as_deref(),
        Some("额度查询 HTTP 500，远端说明=quota unavailable")
    );
    assert_eq!(reqs.len(), 2);
}

#[tokio::test]
async fn plan_check_retries_503_and_stops_immediately_on_401() {
    let (client, fp, builder, ctx, at) = env_fixtures();
    let (base, server) = spawn_mock_server(|req, idx| {
        if idx == 1 {
            (503, "{}".into())
        } else if req.target.contains("/accounts/check/") {
            (
                200,
                json!({"accounts": {"acct-plan-1": {"account": {"plan_type": "plus"}}}})
                    .to_string(),
            )
        } else {
            (200, json!({"rate_limit": {}}).to_string())
        }
    });
    let cfg = PlanCheckConfig {
        enabled: true,
        timeout_secs: 5,
        max_attempts: 2,
        retry_delay_ms: 1,
        ..PlanCheckConfig::default()
    };
    let out =
        run_registration_plan_check_with_base(&client, &builder, &ctx, &at, Some(&fp), &cfg, &base)
            .await;
    let reqs = server.finish();
    assert!(out.ok);
    assert_eq!(out.initial.unwrap().attempt_count, 2);
    assert_eq!(reqs.len(), 3);

    let (base401, s401) = spawn_mock_server(|_, _| (401, r#"{"detail":"expired"}"#.into()));
    let out401 = run_registration_plan_check_with_base(
        &client,
        &builder,
        &ctx,
        &at,
        Some(&fp),
        &cfg,
        &base401,
    )
    .await;
    let reqs401 = s401.finish();
    assert!(!out401.ok);
    assert_eq!(reqs401.len(), 1);
    assert_eq!(out401.initial.as_ref().unwrap().http_status, Some(401));
    assert!(!out401.initial.as_ref().unwrap().retryable);
    assert_eq!(out401.error.as_deref(), Some("HTTP 401，远端说明=expired"));
}

#[tokio::test]
async fn plan_check_retries_a_2xx_response_without_parseable_accounts() {
    let (client, fp, builder, ctx, at) = env_fixtures();
    let (base, server) = spawn_mock_server(|req, idx| {
        if req.target.contains("/accounts/check/") {
            if idx == 1 {
                (200, r#"{}"#.into())
            } else {
                (
                    200,
                    json!({"accounts": {"acct-plan-1": {"account": {"plan_type": "plus"}}}})
                        .to_string(),
                )
            }
        } else {
            (200, json!({"rate_limit": {}}).to_string())
        }
    });
    let cfg = PlanCheckConfig {
        enabled: true,
        timeout_secs: 5,
        max_attempts: 2,
        retry_delay_ms: 1,
        ..PlanCheckConfig::default()
    };
    let out =
        run_registration_plan_check_with_base(&client, &builder, &ctx, &at, Some(&fp), &cfg, &base)
            .await;
    let reqs = server.finish();

    assert!(out.ok);
    let initial = out.initial.as_ref().unwrap();
    assert_eq!(initial.attempt_count, 2);
    assert_eq!(initial.max_attempts, 2);
    assert_eq!(reqs.len(), 3);
}

#[tokio::test]
async fn plan_check_retries_transport_error_then_stops_on_free_plan() {
    let (client, fp, builder, ctx, at) = env_fixtures();
    let (base, server) = spawn_mock_server(|req, idx| {
        if idx == 1 {
            (0, String::new())
        } else if req.target.contains("/accounts/check/") {
            (
                200,
                r#"{"accounts":{"default":{"account":{"plan_type":"free"}}}}"#.into(),
            )
        } else {
            (200, "{}".into())
        }
    });
    let cfg = PlanCheckConfig {
        enabled: true,
        retry_delay_ms: 1,
        ..PlanCheckConfig::default()
    };
    let out =
        run_registration_plan_check_with_base(&client, &builder, &ctx, &at, Some(&fp), &cfg, &base)
            .await;
    let reqs = server.finish();
    assert!(out.ok && !out.recheck_triggered);
    let initial = out.initial.unwrap();
    assert_eq!(initial.attempt_count, 2);
    assert_eq!(initial.quota_status, "success");
    assert_eq!(reqs.len(), 3);
    assert!(reqs[0].target.contains("/accounts/check/"));
    assert_eq!(reqs[0].target, reqs[1].target);
    assert!(reqs[2].target.ends_with("/wham/usage"));
}
