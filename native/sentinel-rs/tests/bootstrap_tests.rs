//! `flow::bootstrap` 离线 Mock HTTP 集成测试（不触网）。

use sentinel_rs::fingerprint::DeviceFingerprint;
use sentinel_rs::flow::auth::AuthRequestBuilder;
use sentinel_rs::flow::bootstrap::{run_authenticated_bootstrap_with_base, BootstrapConfig};
use sentinel_rs::flow::chatgpt::ChatgptContext;
use sentinel_rs::flow::http::{Client, RetryPolicy};
use serde_json::Value as JsonValue;

#[path = "support/registration_http.rs"]
mod registration_http;
use registration_http::spawn_mock_server;

fn test_client_and_fp() -> (
    Client,
    DeviceFingerprint,
    AuthRequestBuilder,
    ChatgptContext,
) {
    let fp = DeviceFingerprint::generate_for_country(Some("bootstrap-seed"), Some("JP"));
    let client =
        Client::build_strict(&fp.user_agent, None, RetryPolicy::default(), &fp.emulation).unwrap();
    let builder =
        AuthRequestBuilder::new(&fp.user_agent, &fp.lang_full, "did-boot-1").with_fingerprint(&fp);
    let ctx = ChatgptContext::new();
    (client, fp, builder, ctx)
}

#[tokio::test]
async fn bootstrap_disabled_sends_zero_requests() {
    let (client, fp, builder, ctx) = test_client_and_fp();
    let cfg = BootstrapConfig::default();
    let out = run_authenticated_bootstrap_with_base(
        &client,
        &builder,
        &ctx,
        "test-at",
        Some(&fp),
        &cfg,
        "http://127.0.0.1:9/backend-api",
    )
    .await;
    assert!(!out.enabled);
    assert!(out.ok);
    assert_eq!(out.total_requests, 0);
}

#[tokio::test]
async fn bootstrap_full_sequence_and_finalize_headers() {
    let (client, fp, builder, ctx) = test_client_and_fp();
    let (base, server) = spawn_mock_server(|req, _| {
        if req.target.ends_with("/sentinel/chat-requirements/prepare") {
            (
                200,
                r#"{"prepare_token":"pt-1","proofofwork":{"required":false}}"#.into(),
            )
        } else {
            (200, "{}".into())
        }
    });
    let cfg = BootstrapConfig {
        enabled: true,
        strict: false,
        timeout_secs: 5,
    };
    let out = run_authenticated_bootstrap_with_base(
        &client,
        &builder,
        &ctx,
        "test-at",
        Some(&fp),
        &cfg,
        &base,
    )
    .await;
    let reqs = server.finish();

    assert!(out.enabled && out.ok && out.finalize_sent);
    assert_eq!((out.total_requests, out.succeeded, out.failed), (15, 15, 0));

    assert_eq!(reqs[0].method, "GET");
    assert_eq!(reqs[5].method, "POST");
    assert_eq!(reqs[10].method, "POST");
    let targets: Vec<&str> = reqs.iter().map(|r| r.target.as_str()).collect();
    assert_eq!(
        targets,
        vec![
            "/backend-api/user_granular_consent",
            "/backend-api/settings/is_adult",
            "/backend-api/accounts/optimized/check",
            "/backend-api/me",
            "/backend-api/settings/user",
            "/backend-api/sentinel/chat-requirements/prepare",
            "/backend-api/system_hints?mode=basic",
            "/backend-api/system_hints?mode=plugins&suggestions=true",
            "/backend-api/system_hints?mode=custom_agents",
            "/backend-api/models?iim=false&is_gizmo=false&supports_model_picker_upgrade_presets=true",
            "/backend-api/sentinel/chat-requirements/finalize",
            "/backend-api/calpico/chatgpt/rooms/summary?limit=10&include_pinned=true&include_magic_link=false",
            "/backend-api/pins",
            "/backend-api/conversations?offset=0&limit=28&order=updated&is_archived=false&is_starred=false",
            "/backend-api/aip/first-party/eligibility",
        ]
    );
    let first_h: std::collections::HashMap<_, _> = reqs[0].headers.iter().cloned().collect();
    assert_eq!(
        first_h.get("authorization").map(String::as_str),
        Some("Bearer test-at")
    );
    assert_eq!(
        first_h.get("oai-device-id").map(String::as_str),
        Some("did-boot-1")
    );
    assert_eq!(
        first_h.get("oai-session-id").map(String::as_str),
        Some(ctx.oai_session_id())
    );
    assert!(first_h.contains_key("oai-client-version"));
    assert!(first_h.contains_key("oai-client-build-number"));
    assert!(first_h.contains_key("oai-language"));

    let prep_json: JsonValue = serde_json::from_str(&reqs[5].body).unwrap();
    assert!(prep_json["p"].as_str().unwrap().starts_with("gAAAAAC"));
    let fin_json: JsonValue = serde_json::from_str(&reqs[10].body).unwrap();
    assert_eq!(fin_json["prepare_token"], "pt-1");
    assert_eq!(fin_json["proofofwork"]["required"], false);
}

#[tokio::test]
async fn bootstrap_non_strict_tolerates_http_errors() {
    let (client, fp, builder, ctx) = test_client_and_fp();
    let (base, server) = spawn_mock_server(|_, idx| {
        if idx == 3 {
            (500, r#"{"error":"boom"}"#.into())
        } else {
            (200, "{}".into())
        }
    });
    let cfg = BootstrapConfig {
        enabled: true,
        strict: false,
        timeout_secs: 5,
    };
    let out = run_authenticated_bootstrap_with_base(
        &client,
        &builder,
        &ctx,
        "test-at",
        Some(&fp),
        &cfg,
        &base,
    )
    .await;
    let reqs = server.finish();
    assert!(out.ok);
    assert!(!out.finalize_sent);
    assert_eq!((out.total_requests, out.succeeded, out.failed), (14, 13, 1));
    assert_eq!(reqs.len(), 14);
}

#[tokio::test]
async fn bootstrap_strict_aborts_on_first_failure() {
    let (client, fp, builder, ctx) = test_client_and_fp();
    let (base, server) = spawn_mock_server(|_, idx| {
        if idx == 2 {
            (
                500,
                r#"{"secret":"secret-at-leak","message":"Service unavailable."}"#.into(),
            )
        } else {
            (200, "{}".into())
        }
    });
    let cfg = BootstrapConfig {
        enabled: true,
        strict: true,
        timeout_secs: 5,
    };
    let out = run_authenticated_bootstrap_with_base(
        &client,
        &builder,
        &ctx,
        "secret-at-leak",
        Some(&fp),
        &cfg,
        &base,
    )
    .await;
    let reqs = server.finish();
    assert!(!out.ok);
    assert_eq!((out.total_requests, out.succeeded, out.failed), (2, 1, 1));
    assert_eq!(reqs.len(), 2);
    let err = out.error.unwrap();
    assert!(err.contains("HTTP 500，远端说明=Service unavailable."));
    assert!(!err.contains("secret-at-leak"));
}

#[test]
fn bootstrap_config_from_lookup_parses_env() {
    assert_eq!(
        BootstrapConfig::from_lookup(|_| None),
        BootstrapConfig::default()
    );
    let cfg = BootstrapConfig::from_lookup(|k| match k {
        "SENTINEL_ENABLE_BOOTSTRAP" => Some("true".into()),
        "SENTINEL_BOOTSTRAP_STRICT" => Some("1".into()),
        "SENTINEL_BOOTSTRAP_TIMEOUT_SECONDS" => Some("15".into()),
        _ => None,
    });
    assert_eq!(
        cfg,
        BootstrapConfig {
            enabled: true,
            strict: true,
            timeout_secs: 15
        }
    );
}

#[tokio::test]
async fn registration_only_queries_plan_after_bootstrap_when_enabled() {
    use sentinel_rs::flow::plan::{run_registration_plan_check_with_base, PlanCheckConfig};
    for (bootstrap_enabled, plan_enabled) in
        [(true, true), (true, false), (false, true), (false, false)]
    {
        let (client, fp, builder, ctx) = test_client_and_fp();
        let (base, server) = spawn_mock_server(|req, _| {
            if req.target.contains("/accounts/check/") {
                (
                    200,
                    r#"{"accounts":{"default":{"account":{"plan_type":"free"}}}}"#.into(),
                )
            } else {
                (200, "{}".into())
            }
        });
        let bootstrap = BootstrapConfig {
            enabled: bootstrap_enabled,
            ..BootstrapConfig::default()
        };
        let plan = PlanCheckConfig::from_lookup(|key| match key {
            "SENTINEL_ENABLE_PLAN_CHECK" => Some(plan_enabled.to_string()),
            // 历史配置残留不能让免费无优惠账号再查一次。
            "SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS" => Some("1".into()),
            _ => None,
        });
        let warm = run_authenticated_bootstrap_with_base(
            &client,
            &builder,
            &ctx,
            "fixture",
            Some(&fp),
            &bootstrap,
            &base,
        )
        .await;
        let out = run_registration_plan_check_with_base(
            &client,
            &builder,
            &ctx,
            "fixture",
            Some(&fp),
            &plan,
            &base,
        )
        .await;
        let reqs = server.finish();
        let paths: Vec<_> = reqs.iter().map(|req| req.target.as_str()).collect();
        let checks: Vec<_> = paths
            .iter()
            .copied()
            .filter(|path| path.contains("/accounts/check/") || path.ends_with("/wham/usage"))
            .collect();
        assert_eq!(
            checks,
            if plan_enabled {
                vec![
                    "/backend-api/accounts/check/v4-2023-04-27?timezone_offset_min=-540",
                    "/backend-api/wham/usage",
                ]
            } else {
                vec![]
            }
        );
        assert!(warm.ok && out.ok && !out.recheck_triggered && out.recheck.is_none());
        assert_eq!(out.initial.is_some(), plan_enabled);
        assert_eq!(warm.total_requests, if bootstrap_enabled { 14 } else { 0 });
        assert_eq!(&paths[warm.total_requests..], checks.as_slice());
    }
}
