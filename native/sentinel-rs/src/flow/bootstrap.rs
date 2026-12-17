//! Rust 注册预热保留首屏请求，套餐查询由后续独立步骤按开关执行。

use crate::fingerprint::DeviceFingerprint;
use crate::flow::{auth, chatgpt, http, remote_error, sentinel};
use crate::token::{requirements_token, TokenCtx};
use serde_json::{json, Value as JsonValue};
use std::time::{Duration, Instant};
use tracing::{debug, info};
use uuid::Uuid;

mod config;
pub use config::{BootstrapConfig, BootstrapOutcome, DEFAULT_BOOTSTRAP_TIMEOUT_SECS};

const PHASE1_STEPS: &[(&str, &str)] = &[
    ("bootstrap.user_granular_consent", "/user_granular_consent"),
    ("bootstrap.settings_is_adult", "/settings/is_adult"),
    (
        "bootstrap.accounts_optimized_check",
        "/accounts/optimized/check",
    ),
    ("bootstrap.me", "/me"),
    ("bootstrap.settings_user", "/settings/user"),
];
const PHASE3_STEPS: &[(&str, &str)] = &[
    ("bootstrap.system_hints_basic", "/system_hints?mode=basic"),
    (
        "bootstrap.system_hints_plugins",
        "/system_hints?mode=plugins&suggestions=true",
    ),
    (
        "bootstrap.system_hints_custom_agents",
        "/system_hints?mode=custom_agents",
    ),
    (
        "bootstrap.models",
        "/models?iim=false&is_gizmo=false&supports_model_picker_upgrade_presets=true",
    ),
];
const PHASE5_STEPS: &[(&str, &str)] = &[
    (
        "bootstrap.rooms_summary",
        "/calpico/chatgpt/rooms/summary?limit=10&include_pinned=true&include_magic_link=false",
    ),
    ("bootstrap.pins", "/pins"),
    (
        "bootstrap.conversations",
        "/conversations?offset=0&limit=28&order=updated&is_archived=false&is_starred=false",
    ),
    ("bootstrap.aip_eligibility", "/aip/first-party/eligibility"),
];

/// 使用默认 `https://chatgpt.com/backend-api` 执行登录态预热。
pub async fn run_authenticated_bootstrap(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    fp: Option<&DeviceFingerprint>,
    cfg: &BootstrapConfig,
) -> BootstrapOutcome {
    run_authenticated_bootstrap_with_base(
        http,
        builder,
        ctx,
        access_token,
        fp,
        cfg,
        chatgpt::CHATGPT_API_BASE,
    )
    .await
}

/// 可指定 `api_base` 的预热执行器（便于本地 Mock HTTP 测试）。
pub async fn run_authenticated_bootstrap_with_base(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    fp: Option<&DeviceFingerprint>,
    cfg: &BootstrapConfig,
    api_base: &str,
) -> BootstrapOutcome {
    let mut outcome = BootstrapOutcome::new(cfg);
    if !cfg.enabled {
        return outcome;
    }

    let started = Instant::now();
    let api_base = api_base.trim_end_matches('/');
    let timeout = Duration::from_secs(cfg.timeout_secs.max(1));
    let hdrs = || {
        ctx.api_headers(
            builder,
            chatgpt::CHATGPT_HOME_REFERER,
            Some(access_token),
            None,
        )
    };

    info!("[bootstrap] 登录态 ChatGPT 预热开始 strict={}", cfg.strict);

    if run_get_steps(
        http,
        api_base,
        PHASE1_STEPS,
        &hdrs,
        timeout,
        cfg.strict,
        &mut outcome,
    )
    .await
    .is_err()
    {
        return finish(outcome, started);
    }

    let prepare_resp = match build_requirements_payload(builder, fp) {
        Ok(payload) => {
            let spec = http::RequestSpec::post_json(
                "bootstrap.chat_requirements_prepare",
                format!("{api_base}/sentinel/chat-requirements/prepare"),
                Some(hdrs()),
                Some(payload),
            );
            match send_step(http, &spec, timeout, cfg.strict, &mut outcome).await {
                Ok(resp) => resp,
                Err(()) => return finish(outcome, started),
            }
        }
        Err(reason) => {
            outcome.total_requests += 1;
            outcome.failed += 1;
            if cfg.strict {
                outcome.ok = false;
                outcome.error = Some(reason);
                return finish(outcome, started);
            }
            None
        }
    };

    if run_get_steps(
        http,
        api_base,
        PHASE3_STEPS,
        &hdrs,
        timeout,
        cfg.strict,
        &mut outcome,
    )
    .await
    .is_err()
    {
        return finish(outcome, started);
    }

    if let Some(payload) = prepare_resp.as_ref().and_then(build_finalize_payload) {
        let spec = http::RequestSpec::post_json(
            "bootstrap.chat_requirements_finalize",
            format!("{api_base}/sentinel/chat-requirements/finalize"),
            Some(hdrs()),
            Some(payload),
        );
        outcome.finalize_sent = true;
        if send_step(http, &spec, timeout, cfg.strict, &mut outcome)
            .await
            .is_err()
        {
            return finish(outcome, started);
        }
    }

    let _ = run_get_steps(
        http,
        api_base,
        PHASE5_STEPS,
        &hdrs,
        timeout,
        cfg.strict,
        &mut outcome,
    )
    .await;
    finish(outcome, started)
}

async fn run_get_steps<F: Fn() -> Vec<(String, String)>>(
    client: &http::Client,
    api_base: &str,
    steps: &[(&'static str, &str)],
    make_headers: &F,
    timeout: Duration,
    strict: bool,
    outcome: &mut BootstrapOutcome,
) -> std::result::Result<(), ()> {
    for &(label, path) in steps {
        let spec =
            http::RequestSpec::get(label, format!("{api_base}{path}")).with_headers(make_headers());
        send_step(client, &spec, timeout, strict, outcome).await?;
    }
    Ok(())
}

async fn send_step(
    client: &http::Client,
    spec: &http::RequestSpec,
    timeout: Duration,
    strict: bool,
    outcome: &mut BootstrapOutcome,
) -> std::result::Result<Option<http::HttpResponse>, ()> {
    outcome.total_requests += 1;
    let err_msg = match client.execute_once_with_timeout(spec, timeout).await {
        Ok(resp) if resp.status < 400 => {
            outcome.succeeded += 1;
            return Ok(Some(resp));
        }
        Ok(resp) => format!("{}: {}", spec.label, remote_error::describe(resp.status, &resp.body)),
        Err(err) => sanitize_transport_error(spec.label, &err),
    };
    outcome.failed += 1;
    debug!("[bootstrap] 非致命跳过或异常: {err_msg}");
    if strict {
        outcome.ok = false;
        outcome.error = Some(err_msg);
        return Err(());
    }
    Ok(None)
}

fn sanitize_transport_error(label: &str, err: &anyhow::Error) -> String {
    if http::is_device_id_changed(err) {
        return format!("{label}: strict_replay_device_id_changed");
    }
    if err.to_string().contains("请求超时") {
        format!("{label}: timeout")
    } else {
        format!("{label}: transport_error")
    }
}

fn build_requirements_payload(
    builder: &auth::AuthRequestBuilder,
    fp: Option<&DeviceFingerprint>,
) -> std::result::Result<JsonValue, String> {
    let profile = match fp {
        Some(fp) => sentinel::profile_from_fp(fp),
        None => sentinel::profile_for(builder.user_agent(), builder.accept_language()),
    };
    let sid = Uuid::new_v4().to_string();
    let seed = Uuid::new_v4().to_string();
    let mut ctx = TokenCtx::system();
    let p = requirements_token(&profile, &sid, &seed, &mut ctx).map_err(|_| {
        "bootstrap.chat_requirements_prepare: requirements_token_failed".to_string()
    })?;
    Ok(json!({ "p": p }))
}

fn build_finalize_payload(prepare_resp: &http::HttpResponse) -> Option<JsonValue> {
    let data: JsonValue = serde_json::from_str(&prepare_resp.body).ok()?;
    let obj = data.as_object()?;
    let token = obj
        .get("prepare_token")
        .or_else(|| obj.get("token"))
        .or_else(|| obj.get("c"))
        .and_then(JsonValue::as_str)
        .map(str::trim)
        .filter(|s| !s.is_empty())?;
    let mut payload = serde_json::Map::new();
    payload.insert("prepare_token".into(), JsonValue::String(token.to_string()));
    for key in ["proofofwork", "turnstile"] {
        if let Some(val) = obj.get(key) {
            let truthy = match val {
                JsonValue::Null => false,
                JsonValue::Bool(b) => *b,
                JsonValue::Number(n) => n.as_f64().is_some_and(|x| x != 0.0),
                JsonValue::String(s) => !s.is_empty(),
                JsonValue::Array(a) => !a.is_empty(),
                JsonValue::Object(o) => !o.is_empty(),
            };
            if truthy {
                payload.insert(key.into(), val.clone());
            }
        }
    }
    Some(JsonValue::Object(payload))
}

fn finish(mut outcome: BootstrapOutcome, started: Instant) -> BootstrapOutcome {
    outcome.elapsed_ms = started.elapsed().as_millis() as u64;
    info!(
        "[bootstrap] 完成 ok={} total={} ok_cnt={} fail_cnt={} finalize={} elapsed={}ms",
        outcome.ok,
        outcome.total_requests,
        outcome.succeeded,
        outcome.failed,
        outcome.finalize_sent,
        outcome.elapsed_ms
    );
    outcome
}
