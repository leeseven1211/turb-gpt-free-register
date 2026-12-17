//! 套餐和额度的 HTTP 查询，包含单次套餐查询内部的有限重试。
use super::PlanProbeAttempt;
use crate::fingerprint::DeviceFingerprint;
use crate::flow::{auth, chatgpt, http, remote_error};
use serde_json::Value as JsonValue;
use std::time::Duration;
use tokio::time::sleep;
use tracing::warn;

/// 对默认 `https://chatgpt.com/backend-api` 执行一次带重试的套餐与额度探测。
#[allow(clippy::too_many_arguments)]
pub async fn query_plan_once(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    fp: Option<&DeviceFingerprint>,
    timeout_secs: u64,
    max_attempts: u32,
    retry_delay_ms: u64,
    tz_override: Option<i32>,
) -> PlanProbeAttempt {
    query_plan_once_with_base(
        http,
        builder,
        ctx,
        access_token,
        fp,
        timeout_secs,
        max_attempts,
        retry_delay_ms,
        tz_override,
        chatgpt::CHATGPT_API_BASE,
    )
    .await
}

#[allow(clippy::too_many_arguments)]
pub async fn query_plan_once_with_base(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    fp: Option<&DeviceFingerprint>,
    timeout_secs: u64,
    max_attempts: u32,
    retry_delay_ms: u64,
    tz_override: Option<i32>,
    api_base: &str,
) -> PlanProbeAttempt {
    let timeout_secs = timeout_secs.clamp(1, 60);
    let max_attempts = max_attempts.clamp(1, 4);
    let retry_delay_ms = retry_delay_ms.clamp(0, 30_000);
    let timeout = Duration::from_secs(timeout_secs);
    let tz =
        tz_override.unwrap_or_else(|| fp.map(DeviceFingerprint::timezone_offset_min).unwrap_or(0));
    let api_base = api_base.trim_end_matches('/');
    let account_id = chatgpt::jwt_chatgpt_account_id(access_token);
    let accounts_url = format!("{api_base}/accounts/check/v4-2023-04-27?timezone_offset_min={tz}");
    let quota_url = format!("{api_base}/wham/usage");

    for attempt in 1..=max_attempts {
        let mut headers = ctx.api_headers(
            builder,
            chatgpt::CHATGPT_HOME_REFERER,
            Some(access_token),
            account_id.as_deref(),
        );
        set_header(
            &mut headers,
            "x-openai-target-path",
            "/backend-api/accounts/check/v4-2023-04-27",
        );
        set_header(
            &mut headers,
            "x-openai-target-route",
            "/backend-api/accounts/check/{version}",
        );
        let spec = http::RequestSpec::get("plan.accounts_check", accounts_url.clone())
            .with_headers(headers);

        let (resp_opt, status_opt, retryable, err_msg) =
            match http.execute_once_with_timeout(&spec, timeout).await {
                Ok(resp) if resp.is_success() => {
                    let status = resp.status;
                    match serde_json::from_str::<JsonValue>(&resp.body) {
                        Ok(JsonValue::Object(map)) if parseable_accounts(&map) => {
                            let quota = query_quota_once(
                                http,
                                builder,
                                ctx,
                                access_token,
                                account_id.as_deref(),
                                &quota_url,
                                timeout,
                            )
                            .await;
                            return PlanProbeAttempt {
                                ok: true,
                                http_status: Some(resp.status),
                                attempt_count: attempt,
                                max_attempts,
                                timeout_secs,
                                retryable: false,
                                error: None,
                                accounts_json: Some(JsonValue::Object(map)),
                                quota_status: quota.0,
                                quota_http_status: quota.1,
                                quota_json: quota.2,
                                quota_error: quota.3,
                                timezone_offset_min: tz,
                            };
                        }
                        Ok(JsonValue::Object(_)) => (
                            Some(resp),
                            Some(status),
                            true,
                            "套餐响应缺少可解析的 accounts 对象".to_string(),
                        ),
                        _ => (
                            Some(resp),
                            Some(status),
                            true,
                            "响应不是 JSON 对象".to_string(),
                        ),
                    }
                }
                Ok(resp) => {
                    let st = resp.status;
                    let msg = remote_error::describe(st, &resp.body);
                    (
                        Some(resp),
                        Some(st),
                        matches!(st, 408 | 409 | 425 | 429) || st >= 500,
                        msg,
                    )
                }
                Err(err) => {
                    let msg = if http::is_device_id_changed(&err) {
                        "strict_replay_device_id_changed"
                    } else if err.to_string().contains("请求超时") {
                        "套餐查询超时"
                    } else {
                        "套餐查询网络错误"
                    }
                    .to_string();
                    (None, None, !http::is_device_id_changed(&err), msg)
                }
            };

        if !retryable || attempt >= max_attempts {
            return PlanProbeAttempt {
                ok: false,
                http_status: status_opt,
                attempt_count: attempt,
                max_attempts,
                timeout_secs,
                retryable,
                error: Some(err_msg),
                accounts_json: None,
                quota_status: "skipped".into(),
                quota_http_status: None,
                quota_json: None,
                quota_error: None,
                timezone_offset_min: tz,
            };
        }
        let wait_ms = retry_wait_ms(resp_opt.as_ref(), retry_delay_ms, attempt);
        warn!(
            "[plan] 套餐查询临时失败（第 {attempt}/{max_attempts} 次），{}ms 后重试: {err_msg}",
            wait_ms
        );
        if wait_ms > 0 {
            sleep(Duration::from_millis(wait_ms)).await;
        }
    }
    unreachable!("max_attempts clamped >= 1")
}

/// Python 投影至少需要一个可选取的账号条目。遇到无效的 2xx 响应时只重试套餐查询，不查额度。
fn parseable_accounts(root: &serde_json::Map<String, JsonValue>) -> bool {
    root.get("accounts")
        .and_then(JsonValue::as_object)
        .is_some_and(|accounts| accounts.values().any(JsonValue::is_object))
}

async fn query_quota_once(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    account_id: Option<&str>,
    quota_url: &str,
    timeout: Duration,
) -> (String, Option<u16>, Option<JsonValue>, Option<String>) {
    let mut h = ctx.api_headers(
        builder,
        chatgpt::CHATGPT_HOME_REFERER,
        Some(access_token),
        account_id,
    );
    for (k, v) in [
        ("openai-beta", "codex-1"),
        ("oai-language", "zh-CN"),
        ("originator", "Codex Desktop"),
        ("accept", "application/json"),
        ("sec-fetch-site", "none"),
        ("sec-fetch-mode", "no-cors"),
        ("sec-fetch-dest", "empty"),
        ("priority", "u=4, i"),
        ("x-openai-target-path", "/backend-api/wham/usage"),
        ("x-openai-target-route", "/backend-api/wham/usage"),
    ] {
        set_header(&mut h, k, v);
    }
    let spec = http::RequestSpec::get("plan.wham_usage", quota_url).with_headers(h);
    match http.execute_once_with_timeout(&spec, timeout).await {
        Ok(resp) if resp.is_success() => match serde_json::from_str::<JsonValue>(&resp.body) {
            Ok(JsonValue::Object(obj)) => (
                "success".into(),
                Some(resp.status),
                Some(JsonValue::Object(obj)),
                None,
            ),
            _ => (
                "failed".into(),
                Some(resp.status),
                None,
                Some("额度响应不是 JSON 对象".into()),
            ),
        },
        Ok(resp) => {
            let err = format!("额度查询 {}", remote_error::describe(resp.status, &resp.body));
            ("failed".into(), Some(resp.status), None, Some(err))
        }
        Err(err) => (
            "failed".into(),
            None,
            None,
            Some(
                if err.to_string().contains("请求超时") {
                    "额度查询超时"
                } else {
                    "额度查询网络错误"
                }
                .into(),
            ),
        ),
    }
}

fn set_header(headers: &mut Vec<(String, String)>, name: &str, value: &str) {
    if let Some((_, existing)) = headers
        .iter_mut()
        .find(|(k, _)| k.eq_ignore_ascii_case(name))
    {
        *existing = value.to_string();
    } else {
        headers.push((name.to_string(), value.to_string()));
    }
}

fn retry_wait_ms(resp: Option<&http::HttpResponse>, retry_delay_ms: u64, attempt: u32) -> u64 {
    if let Some(secs) = resp
        .and_then(|r| r.header("retry-after"))
        .and_then(|s| s.trim().parse::<f64>().ok())
    {
        if secs.is_finite() && secs >= 0.0 {
            return ((secs * 1000.0).round() as u64).min(30_000);
        }
    }
    retry_delay_ms
        .saturating_mul(u64::from(attempt))
        .min(30_000)
}
