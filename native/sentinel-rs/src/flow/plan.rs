//! 注册套餐查询的开关、共享限速与回执。独立的套餐及额度查询由 query 模块实现。

use crate::fingerprint::DeviceFingerprint;
use crate::flow::{auth, chatgpt, http};
use serde::Serialize;
use serde_json::Value as JsonValue;
use std::time::Instant;

mod query;
#[cfg(test)]
mod tests;

pub use query::{query_plan_once, query_plan_once_with_base};

pub const DEFAULT_PLAN_TIMEOUT_SECS: u64 = 15;
pub const DEFAULT_PLAN_MAX_ATTEMPTS: u32 = 2;
pub const DEFAULT_PLAN_RETRY_DELAY_MS: u64 = 1500;

/// 套餐查询开关与重试配置，默认关闭以免 CLI dry-run/旧调用发额外请求。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PlanCheckConfig {
    pub enabled: bool,
    pub timeout_secs: u64,
    pub max_attempts: u32,
    pub retry_delay_ms: u64,
    pub initial_delay_ms: u64,
    pub timezone_offset_min: Option<i32>,
}

impl Default for PlanCheckConfig {
    fn default() -> Self {
        Self {
            enabled: false,
            timeout_secs: DEFAULT_PLAN_TIMEOUT_SECS,
            max_attempts: DEFAULT_PLAN_MAX_ATTEMPTS,
            retry_delay_ms: DEFAULT_PLAN_RETRY_DELAY_MS,
            initial_delay_ms: 0,
            timezone_offset_min: None,
        }
    }
}

impl PlanCheckConfig {
    pub fn from_env() -> Self {
        Self::from_lookup(|key| std::env::var(key).ok())
    }

    pub fn from_lookup<F: Fn(&str) -> Option<String>>(lookup: F) -> Self {
        let enabled = lookup("SENTINEL_ENABLE_PLAN_CHECK")
            .as_deref()
            .is_some_and(|raw| {
                matches!(
                    raw.trim().to_ascii_lowercase().as_str(),
                    "1" | "true" | "yes" | "on"
                )
            });
        let parse_u64 = |k: &str, lo: u64, hi: u64, def: u64| {
            lookup(k)
                .and_then(|v| v.trim().parse::<u64>().ok())
                .map(|v| v.clamp(lo, hi))
                .unwrap_or(def)
        };
        let max_attempts = lookup("SENTINEL_PLAN_CHECK_MAX_ATTEMPTS")
            .and_then(|v| v.trim().parse::<u32>().ok())
            .map(|v| v.clamp(1, 4))
            .unwrap_or(DEFAULT_PLAN_MAX_ATTEMPTS);
        Self {
            enabled,
            timeout_secs: parse_u64(
                "SENTINEL_PLAN_CHECK_TIMEOUT_SECONDS",
                1,
                60,
                DEFAULT_PLAN_TIMEOUT_SECS,
            ),
            max_attempts,
            retry_delay_ms: parse_u64(
                "SENTINEL_PLAN_CHECK_RETRY_DELAY_MS",
                0,
                30_000,
                DEFAULT_PLAN_RETRY_DELAY_MS,
            ),
            initial_delay_ms: parse_u64("SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS", 0, 30_000, 0),
            timezone_offset_min: None,
        }
    }
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct PlanProbeAttempt {
    pub ok: bool,
    pub http_status: Option<u16>,
    pub attempt_count: u32,
    pub max_attempts: u32,
    pub timeout_secs: u64,
    pub retryable: bool,
    pub error: Option<String>,
    pub accounts_json: Option<JsonValue>,
    pub quota_status: String,
    pub quota_http_status: Option<u16>,
    pub quota_json: Option<JsonValue>,
    pub quota_error: Option<String>,
    pub timezone_offset_min: i32,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct PlanCheckOutcome {
    pub enabled: bool,
    pub ok: bool,
    pub initial: Option<PlanProbeAttempt>,
    /// 保留旧协议的回执结构。注册仅查询一次，复查结果始终为空。
    pub recheck: Option<PlanProbeAttempt>,
    pub recheck_triggered: bool,
    pub elapsed_ms: u64,
    pub error: Option<String>,
}

/// 注册只执行一轮套餐及额度查询，免费无优惠同样不追加复查。
pub async fn run_registration_plan_check(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    fp: Option<&DeviceFingerprint>,
    cfg: &PlanCheckConfig,
) -> PlanCheckOutcome {
    run_registration_plan_check_with_base(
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

pub async fn run_registration_plan_check_with_base(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    fp: Option<&DeviceFingerprint>,
    cfg: &PlanCheckConfig,
    api_base: &str,
) -> PlanCheckOutcome {
    let timezone_offset_min = cfg
        .timezone_offset_min
        .or_else(|| fp.map(DeviceFingerprint::timezone_offset_min))
        .unwrap_or(0);
    run_with_slot(
        cfg,
        timezone_offset_min,
        crate::protocol::wait_for_plan_slot,
        |max_attempts| {
            query_plan_once_with_base(
                http,
                builder,
                ctx,
                access_token,
                fp,
                cfg.timeout_secs,
                max_attempts,
                cfg.retry_delay_ms,
                Some(timezone_offset_min),
                api_base,
            )
        },
    )
    .await
}

/// 正式查询占用一次共享限速名额，内部的 HTTP 重试不重复申请。
async fn run_with_slot<F: std::future::Future<Output = PlanProbeAttempt>>(
    cfg: &PlanCheckConfig,
    timezone_offset_min: i32,
    wait_for_slot: impl FnOnce() -> anyhow::Result<()>,
    query: impl FnOnce(u32) -> F,
) -> PlanCheckOutcome {
    if !cfg.enabled {
        return PlanCheckOutcome {
            enabled: false,
            ok: true,
            initial: None,
            recheck: None,
            recheck_triggered: false,
            elapsed_ms: 0,
            error: None,
        };
    }
    let started = Instant::now();
    let delay_ms = cfg.initial_delay_ms.min(30_000);
    if delay_ms > 0 {
        tracing::info!("[plan] 注册后等待 {delay_ms}ms 再执行单次套餐与额度查询");
        tokio::time::sleep(std::time::Duration::from_millis(delay_ms)).await;
    }
    let initial = if wait_for_slot().is_ok() {
        query(cfg.max_attempts).await
    } else {
        PlanProbeAttempt {
            ok: false,
            http_status: None,
            attempt_count: 0,
            max_attempts: cfg.max_attempts.clamp(1, 4),
            timeout_secs: cfg.timeout_secs.clamp(1, 60),
            retryable: true,
            error: Some("套餐查询限速等待失败".into()),
            accounts_json: None,
            quota_status: "skipped".into(),
            quota_http_status: None,
            quota_json: None,
            quota_error: None,
            timezone_offset_min,
        }
    };
    PlanCheckOutcome {
        enabled: true,
        ok: initial.ok,
        error: initial.error.clone(),
        initial: Some(initial),
        recheck_triggered: false,
        recheck: None,
        elapsed_ms: started.elapsed().as_millis() as u64,
    }
}
