//! 独立的 TOTP 2FA 开通执行器（零注册耦合，供注册与后续独立操作复用）。

use crate::flow::{auth, chatgpt, http, twofa};
use anyhow::Result;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use tokio::time::sleep;
use tracing::{info, warn};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TwofaSetupConfig {
    pub retry_delay_ms: u64,
    pub window_guard_secs: u64,
    pub wait_next_window: bool,
}

impl Default for TwofaSetupConfig {
    fn default() -> Self {
        Self {
            retry_delay_ms: 1500,
            window_guard_secs: 6,
            wait_next_window: true,
        }
    }
}

mod diagnostics;
pub use diagnostics::{activation_400_is_retryable, TwofaErrorKind, TwofaOutcome};
use diagnostics::{extract_error_meta, finish_err, Failure};

pub async fn setup_totp<F>(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    cfg: &TwofaSetupConfig,
    on_secret: F,
) -> TwofaOutcome
where
    F: FnMut(&str) -> Result<()>,
{
    setup_totp_with_base(
        http,
        builder,
        ctx,
        access_token,
        chatgpt::CHATGPT_API_BASE,
        cfg,
        on_secret,
    )
    .await
}

pub async fn setup_totp_with_base<F>(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    api_base: &str,
    cfg: &TwofaSetupConfig,
    mut on_secret: F,
) -> TwofaOutcome
where
    F: FnMut(&str) -> Result<()>,
{
    let started = Instant::now();
    let mut enroll_attempts = 0u32;
    let mut activate_attempts = 0u32;

    let enrolled = match run_enroll(
        http,
        builder,
        ctx,
        access_token,
        api_base,
        cfg,
        &mut enroll_attempts,
    )
    .await
    {
        Ok(val) => val,
        Err(fail) => return finish_err(started, enroll_attempts, activate_attempts, fail),
    };

    if on_secret(&enrolled.secret).is_err() {
        return finish_err(
            started,
            enroll_attempts,
            activate_attempts,
            Failure::local(TwofaErrorKind::CheckpointFailed, "TOTP 检查点未确认落库"),
        );
    }

    if cfg.wait_next_window && cfg.window_guard_secs > 0 {
        let remaining = 30 - (now_secs() % 30);
        if remaining < cfg.window_guard_secs {
            sleep(Duration::from_secs(remaining + 1)).await;
        }
    }

    match run_activate(
        http,
        builder,
        ctx,
        access_token,
        api_base,
        cfg,
        &enrolled.secret,
        &enrolled.session_id,
        &mut activate_attempts,
    )
    .await
    {
        Ok(()) => {
            info!("[2fa] TOTP 激活成功（enroll={enroll_attempts}, activate={activate_attempts}）");
            TwofaOutcome {
                ok: true,
                secret: Some(enrolled.secret),
                http_status: Some(200),
                error_kind: None,
                error_code: None,
                error_detail: None,
                error: None,
                enroll_attempts,
                activate_attempts,
                elapsed_ms: started.elapsed().as_millis() as u64,
            }
        }
        Err(fail) => finish_err(started, enroll_attempts, activate_attempts, fail),
    }
}

async fn run_enroll(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    api_base: &str,
    cfg: &TwofaSetupConfig,
    attempts: &mut u32,
) -> std::result::Result<twofa::EnrollResponse, Failure> {
    let spec = twofa::enroll_request(builder, ctx, access_token, api_base);
    for attempt in 1..=2u32 {
        *attempts = attempt;
        match http.execute_once(&spec).await {
            Ok(resp) if resp.status == 200 => {
                return twofa::parse_enroll(&resp.body).map_err(|_| {
                    Failure::response("enroll", 200, &resp.body, TwofaErrorKind::InvalidResponse)
                });
            }
            Ok(resp) if resp.status == 401 => {
                return Err(Failure::response(
                    "enroll",
                    401,
                    &resp.body,
                    TwofaErrorKind::AuthRequired401,
                ));
            }
            Ok(resp) if attempt < 2 && is_retryable_status(resp.status) => {
                warn!(
                    "[2fa] enroll 临时 HTTP {}，{}ms 后重试",
                    resp.status, cfg.retry_delay_ms
                );
                sleep(Duration::from_millis(cfg.retry_delay_ms)).await;
            }
            Ok(resp) => {
                return Err(Failure::response(
                    "enroll",
                    resp.status,
                    &resp.body,
                    TwofaErrorKind::HttpError,
                ));
            }
            Err(err) if attempt < 2 && !http::is_device_id_changed(&err) => {
                warn!("[2fa] enroll 传输失败，{}ms 后重试", cfg.retry_delay_ms);
                sleep(Duration::from_millis(cfg.retry_delay_ms)).await;
            }
            Err(err) => {
                let msg = if http::is_device_id_changed(&err) {
                    "strict_replay_device_id_changed"
                } else {
                    "MFA enroll 传输失败"
                };
                return Err(Failure::local(TwofaErrorKind::TransportError, msg));
            }
        }
    }
    unreachable!()
}

#[allow(clippy::too_many_arguments)]
async fn run_activate(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    ctx: &chatgpt::ChatgptContext,
    access_token: &str,
    api_base: &str,
    cfg: &TwofaSetupConfig,
    secret: &str,
    session_id: &str,
    attempts: &mut u32,
) -> std::result::Result<(), Failure> {
    for attempt in 1..=2u32 {
        *attempts = attempt;
        let code = twofa::totp_now(secret)
            .map_err(|_| Failure::local(TwofaErrorKind::InvalidResponse, "生成 TOTP 验证码失败"))?;
        let spec = twofa::activate_request(builder, ctx, access_token, &code, session_id, api_base);
        match http.execute_once(&spec).await {
            Ok(resp) if resp.status == 200 => {
                let kind = match twofa::parse_activate_success(&resp.body) {
                    Ok(true) => return Ok(()),
                    Ok(false) => TwofaErrorKind::ActivateRejected,
                    Err(_) => TwofaErrorKind::ActivateUnknown,
                };
                return Err(Failure::response("activate", 200, &resp.body, kind));
            }
            // 已发送激活写入。缺少明确回执时保留待确认检查点，禁止再次提交。
            Ok(resp)
                if resp.status == 408
                    || resp.status >= 500
                    || (201..300).contains(&resp.status) =>
            {
                return Err(Failure::response(
                    "activate",
                    resp.status,
                    &resp.body,
                    TwofaErrorKind::ActivateUnknown,
                ));
            }
            Ok(resp) if attempt < 2 && matches!(resp.status, 425 | 429) => {
                warn!(
                    "[2fa] activate 临时 HTTP {}，{}ms 后重试",
                    resp.status, cfg.retry_delay_ms
                );
                sleep(Duration::from_millis(cfg.retry_delay_ms)).await;
            }
            Ok(resp) => {
                if attempt < 2 && resp.status == 400 && extract_error_meta(&resp.body).1 {
                    warn!("[2fa] activate 400 可重试（窗口或会话候选错误），准备重算 TOTP 重试");
                    if cfg.wait_next_window {
                        let rem = 30 - (now_secs() % 30);
                        sleep(Duration::from_secs((rem + 1).min(31))).await;
                    } else if cfg.retry_delay_ms > 0 {
                        sleep(Duration::from_millis(cfg.retry_delay_ms)).await;
                    }
                    continue;
                }
                return Err(Failure::response(
                    "activate",
                    resp.status,
                    &resp.body,
                    TwofaErrorKind::HttpError,
                ));
            }
            Err(_) => {
                return Err(Failure::local(
                    TwofaErrorKind::ActivateUnknown,
                    "MFA activate 传输失败",
                ))
            }
        }
    }
    unreachable!()
}

fn is_retryable_status(status: u16) -> bool {
    matches!(status, 408 | 425 | 429) || status >= 500
}

fn now_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}
