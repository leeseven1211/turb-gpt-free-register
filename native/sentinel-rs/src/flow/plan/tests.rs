use super::*;
use serde_json::json;
use std::future::ready;

fn config() -> PlanCheckConfig {
    PlanCheckConfig {
        enabled: true,
        ..PlanCheckConfig::default()
    }
}

fn success(max_attempts: u32) -> PlanProbeAttempt {
    PlanProbeAttempt {
        ok: true,
        http_status: Some(200),
        attempt_count: max_attempts,
        max_attempts,
        timeout_secs: 15,
        retryable: false,
        error: None,
        accounts_json: Some(json!({"accounts": {"default": {"account": {"plan_type": "free"}}}})),
        quota_status: "success".into(),
        quota_http_status: Some(200),
        quota_json: Some(json!({})),
        quota_error: None,
        timezone_offset_min: 0,
    }
}

#[tokio::test]
async fn failed_initial_slot_skips_request_and_sanitizes_error() {
    let outcome = run_with_slot(
        &config(),
        -480,
        || anyhow::bail!("模拟内部错误"),
        |_| async { panic!("限速失败后不应发送查询") },
    )
    .await;
    assert!(!outcome.ok && !outcome.recheck_triggered);
    assert_eq!(outcome.error.as_deref(), Some("套餐查询限速等待失败"));
    let initial = outcome.initial.unwrap();
    assert_eq!(initial.error, outcome.error);
    assert_eq!(initial.attempt_count, 0);
    assert_eq!(initial.http_status, None);
    assert_eq!(initial.quota_status, "skipped");
    assert_eq!(initial.timezone_offset_min, -480);
    assert!(initial.retryable);
}

#[tokio::test]
async fn disabled_plan_uses_no_slot() {
    let outcome = run_with_slot(
        &PlanCheckConfig::default(),
        0,
        || panic!("关闭时不应申请限速名额"),
        |_| async { panic!("关闭时不应发起请求") },
    )
    .await;
    assert!(outcome.ok && !outcome.enabled);
    assert!(outcome.initial.is_none() && outcome.recheck.is_none());
}

#[tokio::test]
async fn free_plan_uses_one_slot_even_with_retry() {
    let mut slots = 0;
    let mut calls = vec![];
    let outcome = run_with_slot(
        &config(),
        0,
        || {
            slots += 1;
            Ok(())
        },
        |n| {
            calls.push(n);
            ready(success(n))
        },
    )
    .await;
    assert!(outcome.ok && !outcome.recheck_triggered && outcome.recheck.is_none());
    assert_eq!(slots, 1);
    assert_eq!(calls, [2]);
}

#[test]
fn plan_config_from_lookup_parses_and_clamps_initial_delay() {
    let parsed = PlanCheckConfig::from_lookup(|k| match k {
        "SENTINEL_ENABLE_PLAN_CHECK" => Some("1".into()),
        "SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS" => Some("2500".into()),
        _ => None,
    });
    assert!(parsed.enabled);
    assert_eq!(parsed.initial_delay_ms, 2500);

    let clamped = PlanCheckConfig::from_lookup(|k| match k {
        "SENTINEL_ENABLE_PLAN_CHECK" => Some("true".into()),
        "SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS" => Some("99999".into()),
        _ => None,
    });
    assert_eq!(clamped.initial_delay_ms, 30_000);

    let default_cfg = PlanCheckConfig::from_lookup(|_| None);
    assert_eq!(default_cfg.initial_delay_ms, 0);
}

#[tokio::test]
async fn run_with_slot_waits_initial_delay_before_requesting_slot_and_queries_once() {
    let events = std::sync::Mutex::new(Vec::<&'static str>::new());
    let delay_cfg = PlanCheckConfig {
        enabled: true,
        initial_delay_ms: 25,
        ..PlanCheckConfig::default()
    };
    let outcome = run_with_slot(
        &delay_cfg,
        0,
        || {
            events.lock().unwrap().push("slot");
            Ok(())
        },
        |n| {
            events.lock().unwrap().push("query");
            ready(success(n))
        },
    )
    .await;
    assert!(outcome.ok && !outcome.recheck_triggered && outcome.recheck.is_none());
    assert!(outcome.elapsed_ms >= 20);
    assert_eq!(*events.lock().unwrap(), vec!["slot", "query"]);
}
