//! Password reset execution only; Python owns candidates, leases and confirmation.

use std::time::{Duration, SystemTime, UNIX_EPOCH};

use anyhow::Result;
use serde::Deserialize;
use serde_json::{json, Value};

use super::auth::{self, AuthRequestBuilder};
use super::http::{self, RequestSpec};
use super::refresh::RefreshConfig;
use super::{SentinelToken, SentinelTokenSource};
use crate::device::PreparedDeviceContext;

const AUTH_BASE: &str = "https://auth.openai.com";
const RESET_PAGE: &str = "https://auth.openai.com/reset-password";
const PASSWORD_SEND_OTP: &str = "https://auth.openai.com/api/accounts/password/send-otp";
const PASSWORD_RESET: &str = "https://auth.openai.com/api/accounts/password/reset";
const MAX_REDIRECTS: usize = 12;

/// The flattened authentication fields use the same private wire format as refresh.
#[derive(Clone, Debug, Default, Deserialize)]
pub struct ResetConfig {
    #[serde(flatten)]
    pub auth: RefreshConfig,
    #[serde(default)]
    pub otp_max_wait: Option<u64>,
    #[serde(default)]
    pub resend_count: Option<u32>,
}

#[derive(Debug)]
struct ResetFailure {
    code: String,
    cause: String,
    stage: String,
    category: &'static str,
    retryable: bool,
    unknown: bool,
    http_status: Option<u16>,
    detail: Value,
}

impl ResetFailure {
    fn new(code: &str, stage: &str, category: &'static str) -> Self {
        Self {
            code: code.into(),
            cause: code.into(),
            stage: stage.into(),
            category,
            retryable: false,
            unknown: false,
            http_status: None,
            detail: Value::Null,
        }
    }
}

#[derive(Default)]
struct ExecutionFacts {
    remote_started: bool,
    dispatched: bool,
}

#[derive(Default)]
struct AuthPageContext {
    value: String,
}

fn trusted_url(target: &str, base: &str) -> std::result::Result<String, ResetFailure> {
    if target.is_empty()
        || target.chars().any(|ch| ch <= ' ' || ch == '\u{7f}' || ch == '\\')
    {
        return Err(ResetFailure::new("untrusted_auth_url", "navigation", "response"));
    }
    if target.split(['/', '?', '#']).next().is_some_and(|first| first.contains(':'))
        && !target.starts_with("https://")
    {
        return Err(ResetFailure::new("untrusted_auth_url", "navigation", "response"));
    }
    let absolute = auth::absolute_url(target, base);
    let uri = absolute
        .parse::<wreq::Uri>()
        .map_err(|_| ResetFailure::new("untrusted_auth_url", "navigation", "response"))?;
    if uri.scheme_str() != Some("https")
        || !matches!(uri.host(), Some("auth.openai.com" | "chatgpt.com"))
        || uri.port_u16().is_some_and(|port| port != 443)
        || uri.authority().is_some_and(|value| value.as_str().contains('@'))
    {
        return Err(ResetFailure::new("untrusted_auth_url", "navigation", "response"));
    }
    Ok(absolute)
}

fn page_path(target: &str) -> String {
    let path = target
        .parse::<wreq::Uri>()
        .ok()
        .map(|uri| auth::url_decode(uri.path()))
        .unwrap_or_default();
    let mut segments = Vec::new();
    for segment in path.split('/') {
        match segment {
            "" | "." => {}
            ".." => {
                segments.pop();
            }
            other => segments.push(other),
        }
    }
    format!("/{}", segments.join("/"))
}

fn is_auth_page(target: &str) -> bool {
    let Ok(uri) = target.parse::<wreq::Uri>() else { return false };
    if uri.host() != Some("auth.openai.com") {
        return false;
    }
    let path = page_path(target).to_ascii_lowercase();
    !path.contains('\\')
        && !["/api", "/authorize", "/oauth/authorize"]
            .iter()
            .any(|prefix| path == *prefix || path.starts_with(&format!("{prefix}/")))
}

impl AuthPageContext {
    fn observe_url(&mut self, target: &str) -> bool {
        let Ok(target) = trusted_url(target, AUTH_BASE) else { return false };
        if !is_auth_page(&target) {
            return false;
        }
        let Some(query) = target.split_once('?').map(|(_, query)| query.split('#').next().unwrap_or("")) else {
            return false;
        };
        let values: Vec<String> = query
            .split('&')
            .filter_map(|pair| {
                let (key, value) = pair.split_once('=').unwrap_or((pair, ""));
                (auth::url_decode(key) == "auth_page").then(|| auth::url_decode(value))
            })
            .collect();
        if values.len() == 1 && values[0].chars().all(|ch| ('!'..='~').contains(&ch)) {
            self.value = values[0].clone();
            return true;
        }
        false
    }

    fn observe_payload(&mut self, payload: &Value) {
        for item in [Some(payload), payload.get("page")].into_iter().flatten() {
            for key in ["continue_url", "authPageUrl", "external_url", "redirect_url", "url"] {
                if let Some(target) = item.get(key).and_then(Value::as_str) {
                    if self.observe_url(target) {
                        return;
                    }
                }
            }
        }
    }

    fn navigation_url(&self, target: &str) -> std::result::Result<String, ResetFailure> {
        let target = trusted_url(target, AUTH_BASE)?;
        if self.value.is_empty() || !is_auth_page(&target) {
            return Ok(target);
        }
        let (without_fragment, fragment) = target
            .split_once('#')
            .map(|(prefix, suffix)| (prefix, Some(suffix)))
            .unwrap_or((&target, None));
        if without_fragment.split_once('?').is_some_and(|(_, query)| {
            query.split('&').any(|pair| auth::url_decode(pair.split('=').next().unwrap_or("")) == "auth_page")
        }) {
            return Ok(target);
        }
        let separator = if without_fragment.contains('?') { '&' } else { '?' };
        let mut updated = format!("{without_fragment}{separator}auth_page={}", auth::urlencode(&self.value));
        if let Some(fragment) = fragment {
            updated.push('#');
            updated.push_str(fragment);
        }
        Ok(updated)
    }

    fn apply(&self, spec: &mut RequestSpec) {
        spec.headers.retain(|(name, _)| !name.eq_ignore_ascii_case("OpenAI-Auth-Page"));
        if !self.value.is_empty()
            && spec.url.starts_with("https://auth.openai.com/api/accounts/")
            && page_path(&spec.url).starts_with("/api/accounts/")
        {
            spec.set_header("OpenAI-Auth-Page", &self.value);
        }
    }
}

fn remote_error(payload: &Value) -> Option<(&Value, &str)> {
    fn visit(value: &Value, depth: usize) -> Option<(&Value, &str)> {
        if depth > 3 {
            return None;
        }
        match value {
            Value::Object(object) => {
                for key in ["error", "errors"] {
                    if let Some(found) = object.get(key).and_then(|value| visit(value, depth + 1)) {
                        return Some(found);
                    }
                }
                for key in ["code", "error_code", "errorCode"] {
                    if let Some(candidate) = object.get(key).and_then(Value::as_str) {
                        if !candidate.is_empty()
                            && candidate.len() <= 100
                            && candidate.chars().all(|ch| ch.is_ascii_lowercase() || ch.is_ascii_digit() || "_.-".contains(ch))
                        {
                            return Some((value, candidate));
                        }
                    }
                }
                None
            }
            Value::Array(items) => items.iter().take(8).find_map(|value| visit(value, depth + 1)),
            _ => None,
        }
    }
    visit(payload, 0)
}

fn remote_code(payload: &Value) -> String {
    remote_error(payload).map(|(_, code)| code.to_owned()).unwrap_or_default()
}

fn explicit_negative_payload(payload: &Value) -> bool {
    payload.get("success").and_then(Value::as_bool) == Some(false)
        || remote_code(payload) == "sensitive_action_cooldown"
        || ["error", "errors"].iter().any(|key| {
            payload.get(key).is_some_and(|value| match value {
                Value::Null | Value::Bool(false) => false,
                Value::String(text) => !text.trim().is_empty(),
                Value::Array(items) => !items.is_empty(),
                Value::Object(object) => !object.is_empty(),
                _ => true,
            })
        })
}

fn response_error(status: u16, payload: &Value, stage: &str, final_write: bool) -> ResetFailure {
    let selected_error = remote_error(payload);
    let cause = selected_error.map(|(_, code)| code.to_owned()).unwrap_or_default();
    let mut error = ResetFailure::new(
        if cause == "sensitive_action_cooldown" {
            "sensitive_action_cooldown"
        } else if status == 429 {
            "password_reset_rate_limited"
        } else if status >= 500 {
            if final_write { "password_reset_request_unknown" } else { "password_reset_network_failed" }
        } else if stage == "validate_otp" {
            "password_reset_otp_rejected"
        } else {
            "password_reset_rejected"
        },
        stage,
        if status >= 500 || status == 429 { "network" } else { "auth" },
    );
    error.cause = if !cause.is_empty() {
        cause
    } else if explicit_negative_payload(payload) {
        "response_declared_failure".into()
    } else {
        format!("http_{status}")
    };
    error.retryable = status >= 500 || status == 429 || error.cause == "sensitive_action_cooldown";
    // A client status alone cannot establish whether a final credential write
    // took effect. Only a structured, known rejection is definitive.
    error.unknown = final_write && !explicit_final_rejection(status, &error.cause);
    if error.unknown {
        error.code = "password_reset_request_unknown".into();
        error.retryable = true;
    }
    error.http_status = Some(status);
    let mut detail = serde_json::Map::new();
    if error.cause == "sensitive_action_cooldown" || status == 429 {
        // Root fields are fallback only; unrelated error siblings cannot replace
        // metadata from the exact object whose code won the bounded traversal.
        let selected_object = selected_error.map(|(object, _)| object)
            .or_else(|| payload.get("error").filter(|object| object.is_object()));
        for object in [Some(payload), selected_object].into_iter().flatten() {
            for key in ["cooldownAction", "cooldown_action", "unlockAt", "unlock_at", "retryAfter", "retry_after", "cooldownUntil", "cooldown_until"] {
                if let Some(value) = object.get(key) {
                    if value.is_number() || value.as_str().is_some_and(|text| text.len() <= 120 && !text.chars().any(char::is_control)) {
                        detail.insert(key.into(), value.clone());
                    }
                }
            }
        }
    }
    error.detail = Value::Object(detail);
    error
}

fn explicit_final_rejection(status: u16, cause: &str) -> bool {
    if !(400..500).contains(&status) {
        return false;
    }
    matches!(
        cause,
        "incorrect_password" | "invalid_password" | "wrong_password"
            | "password_not_allowed" | "password_policy_error" | "password_too_weak"
            | "invalid_otp" | "incorrect_otp" | "expired_otp" | "invalid_code"
            | "sensitive_action_cooldown"
    ) || (status == 429 && matches!(cause, "rate_limit_exceeded" | "rate_limited" | "too_many_requests"))
}

fn network_error(stage: &str, final_write: bool) -> ResetFailure {
    let mut error = ResetFailure::new(
        if final_write { "password_reset_request_unknown" } else { "password_reset_network_failed" },
        stage,
        "network",
    );
    error.cause = "transport_failed".into();
    error.retryable = true;
    error.unknown = final_write;
    error
}

async fn navigate(
    client: &http::Client,
    builder: &AuthRequestBuilder,
    page: &mut AuthPageContext,
    target: &str,
    referer: &str,
    context: &PreparedDeviceContext,
) -> std::result::Result<String, ResetFailure> {
    let mut current = page.navigation_url(target)?;
    let mut referer = referer.to_string();
    for _ in 0..MAX_REDIRECTS {
        page.observe_url(&current);
        let spec = if ["/authorize", "/oauth/authorize"].contains(&page_path(&current).as_str()) {
            builder.authorize_init_spec(&current)
        } else {
            builder.navigation_from(&current, &referer)
        };
        let response = client.execute(&spec).await.map_err(|_| network_error("navigation", false))?;
        validate_device_id(client, context, "navigation")?;
        if matches!(response.status, 301 | 302 | 303 | 307 | 308) {
            let location = response.header("location")
                .filter(|value| !value.is_empty())
                .ok_or_else(|| ResetFailure::new("auth_redirect_invalid", "navigation", "response"))?;
            let next = trusted_url(location, &current)?;
            page.observe_url(&next);
            referer = current;
            current = page.navigation_url(&next)?;
            continue;
        }
        if response.status != 200 {
            let payload = serde_json::from_str(&response.body).unwrap_or(Value::Null);
            return Err(response_error(response.status, &payload, "navigation", false));
        }
        builder.new_document_navigation();
        return Ok(current);
    }
    Err(ResetFailure::new("auth_redirect_limit", "navigation", "response"))
}

fn require_reset_landing(target: &str) -> std::result::Result<(), ResetFailure> {
    let target = trusted_url(target, AUTH_BASE)?;
    let uri = target.parse::<wreq::Uri>()
        .map_err(|_| ResetFailure::new("password_reset_page_unconfirmed", "send_otp", "auth"))?;
    if uri.host() != Some("auth.openai.com") || uri.path() != "/reset-password" {
        return Err(ResetFailure::new("password_reset_page_unconfirmed", "send_otp", "auth"));
    }
    Ok(())
}

async fn post(
    client: &http::Client,
    page: &mut AuthPageContext,
    mut spec: RequestSpec,
    stage: &str,
    context: &PreparedDeviceContext,
) -> std::result::Result<Value, ResetFailure> {
    page.apply(&mut spec);
    let response = if stage == "send_otp" {
        // A send timeout or cooldown must reach the caller before another OTP is dispatched.
        client.execute_once(&spec).await
    } else {
        client.execute(&spec).await
    }.map_err(|_| network_error(stage, false))?;
    validate_device_id(client, context, stage)?;
    let payload: Value = if response.body.trim().is_empty() && stage == "send_otp" {
        json!({})
    } else {
        serde_json::from_str(&response.body).unwrap_or(Value::Null)
    };
    if response.status != 200 || explicit_negative_payload(&payload) {
        return Err(response_error(response.status, &payload, stage, false));
    }
    if !payload.is_object() {
        return Err(ResetFailure::new("password_reset_response_invalid", stage, "response"));
    }
    page.observe_payload(&payload);
    Ok(payload)
}

fn continue_url(payload: &Value) -> String {
    for item in [Some(payload), payload.get("page"), payload.pointer("/page/payload")].into_iter().flatten() {
        for key in ["continue_url", "external_url", "redirect_url", "url"] {
            if let Some(value) = item.get(key).and_then(Value::as_str).filter(|value| !value.is_empty()) {
                return auth::absolute_url(value, AUTH_BASE);
            }
        }
    }
    String::new()
}

fn mfa_factor(payload: &Value, url: &str) -> String {
    for item in [Some(payload), payload.get("page"), payload.pointer("/page/payload")].into_iter().flatten() {
        for key in ["factor_id", "factorId", "id"] {
            if let Some(value) = item.get(key).and_then(Value::as_str).filter(|value| !value.is_empty()) {
                return value.into();
            }
        }
    }
    if page_path(url).starts_with("/mfa-challenge/") {
        return page_path(url).rsplit('/').next().unwrap_or("").into();
    }
    String::new()
}

fn reset_request(
    builder: &AuthRequestBuilder,
    page: &AuthPageContext,
    candidate: &str,
    token: &SentinelToken,
) -> RequestSpec {
    let mut spec = RequestSpec::post_json(
        "auth.password_reset",
        PASSWORD_RESET,
        Some(builder.auth_api_headers("https://auth.openai.com/reset-password/new-password")),
        Some(json!({"password": candidate})),
    );
    spec.set_header(auth::HDR_SENTINEL, &token.token);
    if let Some(so) = token.so_token.as_deref().filter(|value| !value.is_empty()) {
        spec.set_header(auth::HDR_SENTINEL_SO, so);
    }
    page.apply(&mut spec);
    spec
}

fn now_seconds() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|value| value.as_secs()).unwrap_or(0)
}

fn validate_device_id(
    client: &http::Client,
    context: &PreparedDeviceContext,
    stage: &str,
) -> std::result::Result<(), ResetFailure> {
    if !context.strict_replay {
        return Ok(());
    }
    for host in [auth::CHATGPT_BASE, AUTH_BASE, PASSWORD_RESET, PASSWORD_SEND_OTP, auth::EP_OTP_VALIDATE] {
        if !cookie_device_matches(&client.cookie_header_for(host), &context.device_id) {
            return Err(ResetFailure::new("strict_replay_device_id_changed", stage, "response"));
        }
    }
    Ok(())
}

fn cookie_device_matches(header: &str, expected: &str) -> bool {
    let mut found = false;
    for pair in header.split(';') {
        if let Some((name, value)) = pair.trim().split_once('=') {
            if name.eq_ignore_ascii_case("oai-did") {
                found = true;
                if value != expected {
                    return false;
                }
            }
        }
    }
    found
}

fn install_context_cookies(
    cfg: &ResetConfig,
    context: &PreparedDeviceContext,
    client: &http::Client,
) -> std::result::Result<(), ResetFailure> {
    // Strict replay preserves device identity, never a historical login state.
    // Fresh auth cookies from this execution may subsequently enter this jar.
    if !context.strict_replay {
        for cookie in &cfg.auth.cookies {
            let domain = cookie.domain.trim_start_matches('.');
            if !matches!(domain, "auth.openai.com" | "chatgpt.com" | "sentinel.openai.com")
                || cookie.expires.is_some_and(|expires| expires <= now_seconds() as i64)
            {
                continue;
            }
            client.add_cookie(&cookie.name, &cookie.value, &cookie.domain, &cookie.path, cookie.secure)
                .map_err(|_| ResetFailure::new("password_reset_cookie_invalid", "preflight", "configuration"))?;
        }
    }
    for domain in [".chatgpt.com", ".auth.openai.com"] {
        client.add_cookie("oai-did", &context.device_id, domain, "/", true)
            .map_err(|_| ResetFailure::new("password_reset_device_cookie_invalid", "preflight", "configuration"))?;
    }
    Ok(())
}

async fn submit_final_reset(
    client: &http::Client,
    spec: &RequestSpec,
) -> std::result::Result<(), ResetFailure> {
    let response = client.execute_once(spec).await.map_err(|_| network_error("reset", true))?;
    let payload = if response.body.trim().is_empty() { json!({}) } else {
        serde_json::from_str(&response.body).unwrap_or(Value::Null)
    };
    if response.status != 200 || explicit_negative_payload(&payload) {
        return Err(response_error(response.status, &payload, "reset", true));
    }
    if !payload.is_object() {
        let mut error = ResetFailure::new("password_reset_response_invalid", "reset", "response");
        error.unknown = true;
        error.cause = "response_not_json".into();
        return Err(error);
    }
    Ok(())
}

async fn execute_reset(
    cfg: &ResetConfig,
    context: &PreparedDeviceContext,
    client: &http::Client,
    sentinel: &dyn SentinelTokenSource,
    facts: &mut ExecutionFacts,
) -> std::result::Result<(), ResetFailure> {
    let email = cfg.auth.email.trim();
    if email.is_empty() {
        return Err(ResetFailure::new("password_reset_email_missing", "preflight", "configuration"));
    }
    let mut page = AuthPageContext::default();
    let builder = AuthRequestBuilder::new(&context.user_agent, &context.accept_language, &context.device_id)
        .with_fingerprint(&context.fingerprint);
    install_context_cookies(cfg, context, client)?;
    facts.remote_started = true;
    crate::protocol::progress("password_reset_preflight", "running", None);
    let warm = super::authorize::warmup(client, &builder).await
        .map_err(|_| network_error("preflight", false))?;
    if cfg.auth.strict_replay && warm.device_id != context.device_id {
        return Err(ResetFailure::new("strict_replay_device_id_changed", "preflight", "response"));
    }
    let authorize = super::authorize::fetch_authorize_url(client, &builder, email, &warm.csrf_token, &context.device_id)
        .await.map_err(|_| network_error("preflight", false))?;
    let mut landing = navigate(client, &builder, &mut page, &authorize, "https://chatgpt.com/", context).await?;
    if page_path(&landing) == "/email-verification" {
        landing = navigate(client, &builder, &mut page, auth::PAGE_LOG_IN_PASSWORD, &landing, context).await?;
    }
    let reset_landing = navigate(client, &builder, &mut page, RESET_PAGE, &landing, context).await?;
    require_reset_landing(&reset_landing)?;

    let attempts = 1 + cfg.resend_count.unwrap_or_else(crate::protocol::otp_resend_count);
    let wait = cfg.otp_max_wait.unwrap_or_else(crate::protocol::otp_max_wait_seconds).max(1);
    let mut code = None;
    for _ in 0..attempts {
        let after_ts = now_seconds();
        let spec = RequestSpec::post_json(
            "auth.password_reset_send_otp",
            PASSWORD_SEND_OTP,
            Some(builder.auth_api_headers(RESET_PAGE)),
            Some(json!({})),
        );
        post(client, &mut page, spec, "send_otp", context).await?;
        crate::protocol::progress("password_reset_otp", "running", None);
        code = crate::protocol::request_otp_window(email, after_ts, Duration::from_secs(wait))
            .map_err(|_| ResetFailure::new("password_reset_otp_failed", "wait_otp", "email"))?;
        if code.is_some() {
            break;
        }
    }
    let code = code.ok_or_else(|| {
        let mut error = ResetFailure::new("password_reset_otp_timeout", "wait_otp", "email");
        error.retryable = true;
        error
    })?;
    let mut payload = post(client, &mut page, builder.otp_validate(&code), "validate_otp", context).await?;
    let mut next = continue_url(&payload);
    for _ in 0..3 {
        if !next.is_empty() {
            next = trusted_url(&next, AUTH_BASE)?;
        }
        if !page_path(&next).starts_with("/mfa-challenge") {
            break;
        }
        let factor = mfa_factor(&payload, &next);
        if factor.is_empty() || cfg.auth.totp_secret.is_empty() {
            return Err(ResetFailure::new("mfa_secret_or_factor_missing", "mfa", "configuration"));
        }
        post(client, &mut page, builder.mfa_issue_challenge(&factor), "mfa_issue_challenge", context).await?;
        let remaining = 30 - now_seconds() % 30;
        if remaining < 6 {
            tokio::time::sleep(Duration::from_secs(remaining + 1)).await;
        }
        let totp = super::twofa::totp_now(&cfg.auth.totp_secret)
            .map_err(|_| ResetFailure::new("mfa_secret_invalid", "mfa", "configuration"))?;
        payload = post(client, &mut page, builder.mfa_verify_login(&factor, &totp), "mfa_verify", context).await?;
        next = continue_url(&payload);
    }
    if !next.is_empty() {
        let target = trusted_url(&next, AUTH_BASE)?;
        let landing = navigate(client, &builder, &mut page, &target, "https://auth.openai.com/email-verification", context).await?;
        if landing.parse::<wreq::Uri>().ok().and_then(|uri| uri.host().map(str::to_string)).as_deref() != Some("auth.openai.com")
            || !matches!(page_path(&landing).as_str(), "/reset-password/new-password" | "/reset-password")
        {
            return Err(ResetFailure::new("password_reset_page_unconfirmed", "validate_otp", "auth"));
        }
    } else if !matches!(payload.pointer("/page/type").and_then(Value::as_str), Some("new_password" | "password_reset")) {
        return Err(ResetFailure::new("password_reset_page_unconfirmed", "validate_otp", "auth"));
    }

    let candidate = crate::protocol::request_password_commit(email)
        .map_err(|_| ResetFailure::new("password_reset_checkpoint_failed", "candidate_prepare", "runtime"))?;
    let token = sentinel.token("password_reset", &context.device_id)
        .map_err(|_| network_error("password_reset_sentinel", false))?;
    let spec = reset_request(&builder, &page, &candidate, &token);
    validate_device_id(client, context, "dispatch")?;
    crate::protocol::request_password_dispatch(email)
        .map_err(|_| ResetFailure::new("password_reset_dispatch_rejected", "dispatch", "runtime"))?;
    // No logging, awaits, token generation or retry layer between fence and send.
    facts.dispatched = true;
    submit_final_reset(client, &spec).await?;
    crate::protocol::progress("password_reset", "success", None);
    Ok(())
}

/// Returns remote reset facts only. A 200 is never password-authentication evidence.
pub async fn reset_once(cfg: &ResetConfig, sentinel: &dyn SentinelTokenSource) -> Result<Value> {
    let prepared = PreparedDeviceContext::prepare(&cfg.auth);
    let context = match prepared {
        Ok(value) => value,
        Err(error) => return Ok(json!({
            "ok": false, "reset_accepted": false, "remote_request_started": false,
            "mutation_submitted": false, "action_dispatched": false, "request_unknown": false,
            "error_code": "password_reset_device_invalid", "error_category": "configuration",
            "stage": "preflight", "cause_code": device_cause_code(&error), "retryable": false,
            "device_id": cfg.auth.device_id, "device_snapshot": null,
        })),
    };
    reset_once_prepared(cfg, sentinel, &context).await
}

pub fn device_cause_code(error: &anyhow::Error) -> String {
    let cause = error.to_string();
    if !cause.is_empty()
        && cause.len() <= 120
        && cause.chars().all(|ch| ch.is_ascii_lowercase() || ch.is_ascii_digit() || ch == '_')
    {
        cause
    } else {
        "device_context_invalid".into()
    }
}

pub async fn reset_once_prepared(
    cfg: &ResetConfig,
    sentinel: &dyn SentinelTokenSource,
    context: &PreparedDeviceContext,
) -> Result<Value> {
    let client = context.build_client(cfg.auth.proxy.as_deref())?;
    let capture = crate::device::DeviceCapture::new(
        context, &client, sentinel, "password_reset", "operation",
    );
    let mut facts = ExecutionFacts::default();
    let outcome = execute_reset(cfg, &context, &client, sentinel, &mut facts).await;
    let snapshot = capture.snapshot();
    let mut result = json!({
        "ok": outcome.is_ok(), "reset_accepted": outcome.is_ok(),
        "remote_request_started": facts.remote_started,
        "mutation_submitted": facts.dispatched, "action_dispatched": facts.dispatched,
        "request_unknown": false, "device_id": context.device_id, "device_snapshot": snapshot,
        "stage": "reset", "error_code": "", "cause_code": "", "retryable": false,
    });
    if let Err(error) = outcome {
        result["error"] = json!(error.code);
        result["error_code"] = json!(error.code);
        result["cause_code"] = json!(error.cause);
        result["stage"] = json!(error.stage);
        result["error_category"] = json!(error.category);
        result["retryable"] = json!(error.retryable);
        result["request_unknown"] = json!(error.unknown);
        result["http_status"] = json!(error.http_status);
        result["detail"] = error.detail;
        result["rejected"] = json!(facts.dispatched && !error.unknown);
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn auth_page_is_observed_only_from_unique_trusted_page_urls() {
        let mut page = AuthPageContext::default();
        page.observe_url("https://auth.openai.com/reset-password?auth_page=selected");
        assert_eq!(page.value, "selected");
        for ignored in [
            "https://evil.example/reset-password?auth_page=evil",
            "https://auth.openai.com/api/accounts/x?auth_page=evil",
            "https://auth.openai.com/authorize?auth_page=evil",
            "https://auth.openai.com/reset-password?auth_page=a&auth_page=b",
        ] {
            page.observe_url(ignored);
            assert_eq!(page.value, "selected");
        }
        let target = page.navigation_url("https://auth.openai.com/reset-password/new-password").unwrap();
        assert!(target.contains("auth_page=selected"));
        page.observe_url("https://auth.openai.com/reset-password?auth_page=");
        assert!(page.value.is_empty());
    }

    #[test]
    fn reset_builder_carries_candidate_and_sentinel_without_logging_them() {
        let builder = auth::AuthRequestBuilder::new("test-agent", "en-US", "actual-device");
        let page = AuthPageContext { value: "selected".into() };
        let token = SentinelToken { token: "sentinel-secret".into(), so_token: Some("so-secret".into()) };
        let request = reset_request(&builder, &page, "saved-password", &token);
        assert_eq!(request.url, PASSWORD_RESET);
        assert_eq!(request.body, Some(json!({"password": "saved-password"})));
        assert_eq!(request.header("OpenAI-Auth-Page"), Some("selected"));
        assert_eq!(request.header(auth::HDR_SENTINEL), Some("sentinel-secret"));
        assert_eq!(request.header(auth::HDR_SENTINEL_SO), Some("so-secret"));
        assert!(!request.describe().contains("saved-password"));
    }

    #[test]
    fn final_response_separates_rejection_and_unknown_after_dispatch() {
        let rejected = response_error(400, &json!({"error": {"code": "password_not_allowed"}}), "reset", true);
        assert_eq!(rejected.cause, "password_not_allowed");
        assert!(!rejected.unknown);
        let unavailable = response_error(503, &json!({}), "reset", true);
        assert!(unavailable.unknown);
        let cooldown = response_error(403, &json!({"error": {"code": "sensitive_action_cooldown", "cooldownAction": "password_reset"}}), "reset", true);
        assert_eq!(cooldown.code, "sensitive_action_cooldown");
        assert!(!cooldown.unknown);
        for status in [201, 204, 302] {
            assert!(response_error(status, &json!({}), "reset", true).unknown);
        }
    }

    #[test]
    fn cooldown_metadata_follows_the_selected_remote_error() {
        let cases = [
            (
                json!({"errors": [{
                    "code": "sensitive_action_cooldown",
                    "cooldownAction": "password_reset", "cooldown_action": "password_change",
                    "unlockAt": "2026-11-29T00:00:00Z", "unlock_at": 1795910400,
                    "retryAfter": 60, "retry_after": 61,
                    "cooldownUntil": "2026-11-29T00:00:01Z", "cooldown_until": 1795910401,
                    "message": "private error text", "unrelated": {"password": "private"}
                }]}),
                "sensitive_action_cooldown",
                json!({
                    "cooldownAction": "password_reset", "cooldown_action": "password_change",
                    "unlockAt": "2026-11-29T00:00:00Z", "unlock_at": 1795910400,
                    "retryAfter": 60, "retry_after": 61,
                    "cooldownUntil": "2026-11-29T00:00:01Z", "cooldown_until": 1795910401
                }),
            ),
            (
                json!({
                    "code": "root_code", "retryAfter": 90, "unlockAt": "root-unlock",
                    "error": {
                        "code": "wrapper_code", "unlockAt": "unrelated-wrapper",
                        "errors": [{
                            "errorCode": "sensitive_action_cooldown",
                            "unlockAt": "selected-unlock", "cooldownAction": "password_reset"
                        }, {"code": "sensitive_action_cooldown", "retryAfter": 999}]
                    },
                    "errors": [{"code": "sensitive_action_cooldown", "unlockAt": "unrelated-sibling"}]
                }),
                "sensitive_action_cooldown",
                json!({"retryAfter": 90, "unlockAt": "selected-unlock", "cooldownAction": "password_reset"}),
            ),
            (
                json!({
                    "errors": {"error_code": "sensitive_action_cooldown", "retry_after": 45}
                }),
                "sensitive_action_cooldown",
                json!({"retry_after": 45}),
            ),
            (
                json!({
                    "retryAfter": 90,
                    "errors": [
                        {"code": "rate_limited", "retryAfter": 30},
                        {"code": "sensitive_action_cooldown", "retryAfter": 999, "unlockAt": "unrelated"}
                    ]
                }),
                "rate_limited",
                json!({"retryAfter": 30}),
            ),
            (
                json!({
                    "code": "sensitive_action_cooldown", "retryAfter": 10,
                    "error": {"retryAfter": 999, "unlockAt": "unrelated"}
                }),
                "sensitive_action_cooldown",
                json!({"retryAfter": 10}),
            ),
            (
                json!({"retryAfter": 90, "error": {"retryAfter": 30}}),
                "response_declared_failure",
                json!({"retryAfter": 30}),
            ),
            (
                json!({"errors": [{
                    "code": "sensitive_action_cooldown",
                    "cooldownAction": true, "cooldown_action": ["password_reset"],
                    "unlockAt": {"value": "private"}, "unlock_at": "control\n",
                    "retryAfter": "x".repeat(121), "retry_after": 15
                }]}),
                "sensitive_action_cooldown",
                json!({"retry_after": 15}),
            ),
        ];
        for (payload, cause, detail) in cases {
            let error = response_error(429, &payload, "send_otp", false);
            assert_eq!(error.cause, cause);
            assert_eq!(error.detail, detail);
            assert!(error.retryable);
            assert!(!error.unknown);
        }
        let bounded = json!({
            "code": "sensitive_action_cooldown", "retryAfter": 10,
            "errors": [null, null, null, null, null, null, null, null,
                {"code": "sensitive_action_cooldown", "retryAfter": 999}],
            "error": {"errors": [{"error": {
                "code": "sensitive_action_cooldown", "retryAfter": 999
            }}]}
        });
        let error = response_error(429, &bounded, "send_otp", false);
        assert_eq!(error.cause, "sensitive_action_cooldown");
        assert_eq!(error.detail, json!({"retryAfter": 10}));
    }

    #[test]
    fn ambiguous_final_client_errors_keep_original_candidate_unconfirmed() {
        for status in [400, 401, 403, 409, 429] {
            for payload in [
                Value::Null,
                json!({}),
                json!({"error": {"code": "unknown"}}),
                json!({"error": {"code": "invalid_auth_step"}}),
            ] {
                let error = response_error(status, &payload, "reset", true);
                assert!(error.unknown, "{status} {payload}");
                assert_eq!(error.code, "password_reset_request_unknown");
                assert_ne!(error.cause, "password_reset_request_unknown");
            }
        }
        for code in ["incorrect_password", "invalid_password", "wrong_password", "password_not_allowed"] {
            let error = response_error(400, &json!({"error": {"code": code}}), "reset", true);
            assert!(!error.unknown, "{code}");
            assert_eq!(error.cause, code);
        }
        let throttled = response_error(429, &json!({"error": {"code": "rate_limit_exceeded"}}), "reset", true);
        assert!(!throttled.unknown);
    }

    #[test]
    fn strict_reset_restores_only_original_device_cookie() {
        let fp = crate::fingerprint::DeviceFingerprint::generate(Some("strict-reset-cookie-test"));
        let mut context = PreparedDeviceContext::for_registration(&fp, "saved-device");
        context.strict_replay = true;
        let client = context.build_client(None).unwrap();
        let cfg: ResetConfig = serde_json::from_value(json!({
            "email": "fixture@example.test", "device_id": "saved-device", "strict_replay": true,
            "cookies": [
                {"name": "__Secure-next-auth.session-token", "value": "historical-session", "domain": ".chatgpt.com", "path": "/", "secure": true},
                {"name": "login_session", "value": "historical-auth", "domain": ".auth.openai.com", "path": "/", "secure": true},
                {"name": "oai-did", "value": "saved-device", "domain": ".chatgpt.com", "path": "/", "secure": true}
            ]
        })).unwrap();
        install_context_cookies(&cfg, &context, &client).unwrap();
        for host in [auth::CHATGPT_BASE, AUTH_BASE] {
            let header = client.cookie_header_for(host);
            assert!(cookie_device_matches(&header, "saved-device"));
            assert!(!header.contains("historical"));
            assert!(!header.contains("session"));
        }
    }

    async fn final_response_fixture(
        response: Option<&str>,
    ) -> (std::result::Result<(), ResetFailure>, usize) {
        use std::io::{Read, Write};
        use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};
        let response = response.map(str::to_owned);
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        listener.set_nonblocking(true).unwrap();
        let count = Arc::new(AtomicUsize::new(0));
        let observed_count = count.clone();
        let server = std::thread::spawn(move || {
            let deadline = std::time::Instant::now() + Duration::from_millis(600);
            while std::time::Instant::now() < deadline {
                match listener.accept() {
                    Ok((mut stream, _)) => {
                        observed_count.fetch_add(1, Ordering::SeqCst);
                        stream.set_read_timeout(Some(Duration::from_millis(200))).unwrap();
                        let mut bytes = [0; 8192];
                        let _ = stream.read(&mut bytes);
                        if let Some(response) = &response {
                            let _ = stream.write_all(response.as_bytes());
                        }
                    }
                    Err(error) if error.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                    Err(error) => panic!("{error}"),
                }
            }
        });
        let client = http::Client::build_strict("fixture-agent", None, http::RetryPolicy::default(), "Chrome149").unwrap();
        let spec = RequestSpec::post_json(
            "auth.password_reset",
            format!("http://{address}/reset"),
            None,
            Some(json!({"password": "fixture-candidate"})),
        );
        let outcome = submit_final_reset(&client, &spec).await;
        server.join().unwrap();
        (outcome, count.load(Ordering::SeqCst))
    }

    async fn final_write_fixture(response: Option<&str>) -> (ResetFailure, usize) {
        let (outcome, count) = final_response_fixture(response).await;
        (outcome.unwrap_err(), count)
    }

    #[tokio::test]
    async fn final_server_failure_is_unknown_and_sent_only_once() {
        let (error, count) = final_write_fixture(Some(
            "HTTP/1.1 503 Service Unavailable\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}"
        )).await;
        assert!(error.unknown);
        assert_eq!(error.cause, "http_503");
        assert_eq!(count, 1);
    }

    #[tokio::test]
    async fn final_disconnect_is_unknown_and_sent_only_once() {
        let (error, count) = final_write_fixture(None).await;
        assert!(error.unknown);
        assert_eq!(error.cause, "transport_failed");
        assert_eq!(count, 1);
    }

    #[tokio::test]
    async fn final_client_status_requires_structured_rejection_evidence() {
        for (response, unknown, cause) in [
            (
                "HTTP/1.1 400 Bad Request\r\nContent-Length: 28\r\nConnection: close\r\n\r\n{\"error\":{\"code\":\"unknown\"}}",
                true,
                "unknown",
            ),
            (
                "HTTP/1.1 429 Too Many Requests\r\nContent-Length: 7\r\nConnection: close\r\n\r\ngateway",
                true,
                "http_429",
            ),
            (
                "HTTP/1.1 401 Unauthorized\r\nContent-Length: 39\r\nConnection: close\r\n\r\n{\"error\":{\"code\":\"incorrect_password\"}}",
                false,
                "incorrect_password",
            ),
        ] {
            let (error, count) = final_write_fixture(Some(response)).await;
            assert_eq!(error.unknown, unknown, "{response}");
            assert_eq!(error.cause, cause);
            assert_eq!(count, 1);
        }
    }

    fn http_fixture_response(status: u16, body: &str) -> String {
        format!(
            "HTTP/1.1 {status} Fixture\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
            body.len(),
        )
    }

    async fn send_fixture(
        response: Option<(u16, &str)>,
    ) -> (std::result::Result<Value, ResetFailure>, usize, AuthPageContext) {
        use std::io::{Read, Write};
        use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};
        let response = response.map(|(status, body)| http_fixture_response(status, body));
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        listener.set_nonblocking(true).unwrap();
        let count = Arc::new(AtomicUsize::new(0));
        let observed_count = count.clone();
        let server = std::thread::spawn(move || {
            let deadline = std::time::Instant::now() + Duration::from_millis(1900);
            while std::time::Instant::now() < deadline {
                match listener.accept() {
                    Ok((mut stream, _)) => {
                        observed_count.fetch_add(1, Ordering::SeqCst);
                        stream.set_read_timeout(Some(Duration::from_millis(200))).unwrap();
                        let mut bytes = [0; 8192];
                        let _ = stream.read(&mut bytes);
                        if let Some(response) = &response {
                            let _ = stream.write_all(response.as_bytes());
                        }
                    }
                    Err(error) if error.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                    Err(error) => panic!("{error}"),
                }
            }
        });
        let fp = crate::fingerprint::DeviceFingerprint::generate(Some("reset-send-fixture"));
        let context = PreparedDeviceContext::for_registration(&fp, "fixture-device");
        let client = context.build_client(None).unwrap();
        let mut page = AuthPageContext { value: "before-send".into() };
        let request = RequestSpec::post_json(
            "auth.password_reset_send_otp",
            format!("http://{address}/send"),
            None,
            Some(json!({})),
        );
        let outcome = post(&client, &mut page, request, "send_otp", &context).await;
        server.join().unwrap();
        (outcome, count.load(Ordering::SeqCst), page)
    }

    #[tokio::test]
    async fn reset_send_429_is_returned_before_any_transport_retry() {
        let (outcome, count, _) = send_fixture(Some((
            429, r#"{"error":{"code":"sensitive_action_cooldown","cooldownAction":"password_reset"}}"#,
        ))).await;
        let error = outcome.unwrap_err();
        assert_eq!(error.cause, "sensitive_action_cooldown");
        assert_eq!(error.detail["cooldownAction"], "password_reset");
        assert_eq!(count, 1);
    }

    #[tokio::test]
    async fn reset_send_server_failure_is_not_repeated() {
        let (outcome, count, _) = send_fixture(Some((503, "{}"))).await;
        let error = outcome.unwrap_err();
        assert_eq!(error.cause, "http_503");
        assert!(!error.unknown);
        assert_eq!(count, 1);
    }

    #[tokio::test]
    async fn reset_send_disconnect_is_not_repeated() {
        let (outcome, count, _) = send_fixture(None).await;
        let error = outcome.unwrap_err();
        assert_eq!(error.cause, "transport_failed");
        assert!(!error.unknown);
        assert_eq!(count, 1);
    }

    #[tokio::test]
    async fn reset_send_200_rejections_stop_before_observing_next_auth_page() {
        for (body, cause) in [
            (
                r#"{"error":{"code":"invalid_auth_step"},"continue_url":"/reset-password?auth_page=unaccepted"}"#,
                "invalid_auth_step",
            ),
            (r#"{"errors":[{"code":"invalid_auth_step"}]}"#, "invalid_auth_step"),
            (
                r#"{"code":"not_the_error","error":{"code":"sensitive_action_cooldown"}}"#,
                "sensitive_action_cooldown",
            ),
            (r#"{"code":"sensitive_action_cooldown"}"#, "sensitive_action_cooldown"),
            (r#"{"success":false}"#, "response_declared_failure"),
        ] {
            let (outcome, count, page) = send_fixture(Some((200, body))).await;
            assert_eq!(outcome.unwrap_err().cause, cause, "{body}");
            assert_eq!(page.value, "before-send");
            assert_eq!(count, 1);
        }
    }

    #[tokio::test]
    async fn reset_send_keeps_empty_200_and_non_error_objects_compatible() {
        for body in [
            "",
            "{}",
            r#"{"success":true,"error":null,"errors":[]}"#,
        ] {
            let (outcome, count, _) = send_fixture(Some((200, body))).await;
            assert!(outcome.is_ok(), "{body}");
            assert_eq!(count, 1);
        }
    }

    #[tokio::test]
    async fn final_200_negative_receipts_are_unconfirmed_and_keep_unknown_state() {
        for body in [
            r#"{"error":{"code":"invalid_auth_step"}}"#,
            r#"{"error":{"code":"password_not_allowed"}}"#,
            r#"{"errors":[{"code":"sensitive_action_cooldown"}]}"#,
            r#"{"success":false}"#,
        ] {
            let response = http_fixture_response(200, body);
            let (error, count) = final_write_fixture(Some(&response)).await;
            assert!(error.unknown, "{body}");
            assert_eq!(error.code, "password_reset_request_unknown");
            assert_eq!(count, 1);
        }
    }

    #[tokio::test]
    async fn final_empty_200_and_non_error_receipts_keep_existing_compatibility() {
        for body in ["", "{}", r#"{"success":true,"error":null,"errors":[]}"#] {
            let response = http_fixture_response(200, body);
            let (outcome, count) = final_response_fixture(Some(&response)).await;
            assert!(outcome.is_ok(), "{body}");
            assert_eq!(count, 1);
        }
    }

    #[test]
    fn payload_uses_first_explicit_trusted_auth_page() {
        let mut page = AuthPageContext::default();
        page.observe_payload(&json!({
            "continue_url": "/reset-password?auth_page=first",
            "page": {"url": "/reset-password?auth_page=last"}
        }));
        assert_eq!(page.value, "first");
    }

    #[test]
    fn strict_device_cookie_checks_every_duplicate_value() {
        assert!(cookie_device_matches("oai-did=saved; other=x", "saved"));
        assert!(!cookie_device_matches("oai-did=saved; oai-did=changed", "saved"));
        assert!(!cookie_device_matches("other=x", "saved"));
    }

    #[test]
    fn trusted_navigation_rejects_credentials_backslashes_and_foreign_hosts() {
        for target in [
            "http://auth.openai.com/reset-password",
            "https://auth.openai.com.evil.example/reset-password",
            "https://user@auth.openai.com/reset-password",
            "https://auth.openai.com\\@evil.example/reset-password",
            "https://auth.openai.com/reset-password?bad=\n",
        ] {
            assert!(trusted_url(target, AUTH_BASE).is_err(), "{target:?}");
        }
        assert_eq!(trusted_url("/reset-password", AUTH_BASE).unwrap(), RESET_PAGE);
    }

    #[test]
    fn reset_send_requires_the_auth_reset_page_after_navigation() {
        for target in [
            "https://chatgpt.com/reset-password",
            "https://auth.openai.com/email-verification",
            "https://auth.openai.com/create-account/password",
            "https://auth.openai.com/log-in/password",
            "https://auth.openai.com/reset-password/",
            "https://auth.openai.com/reset%2Dpassword",
            "https://auth.openai.com/other/../reset-password",
        ] {
            assert!(require_reset_landing(target).is_err(), "{target}");
        }
        for target in [
            RESET_PAGE,
            "https://auth.openai.com/reset-password?auth_page=selected",
        ] {
            assert!(require_reset_landing(target).is_ok(), "{target}");
        }
    }
}
