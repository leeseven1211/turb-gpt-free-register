//! 登录态预热开关与结果结构。
use serde::Serialize;

pub const DEFAULT_BOOTSTRAP_TIMEOUT_SECS: u64 = 10;

/// 登录态首屏预热配置，默认关闭且非严格。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BootstrapConfig {
    pub enabled: bool,
    pub strict: bool,
    pub timeout_secs: u64,
}

impl Default for BootstrapConfig {
    fn default() -> Self {
        Self {
            enabled: false,
            strict: false,
            timeout_secs: DEFAULT_BOOTSTRAP_TIMEOUT_SECS,
        }
    }
}

impl BootstrapConfig {
    pub fn from_env() -> Self {
        Self::from_lookup(|key| std::env::var(key).ok())
    }

    pub fn from_lookup<F: Fn(&str) -> Option<String>>(lookup: F) -> Self {
        let enabled = lookup("SENTINEL_ENABLE_BOOTSTRAP")
            .as_deref()
            .is_some_and(parse_bool_flag);
        let strict = lookup("SENTINEL_BOOTSTRAP_STRICT")
            .as_deref()
            .is_some_and(parse_bool_flag);
        let timeout_secs = lookup("SENTINEL_BOOTSTRAP_TIMEOUT_SECONDS")
            .and_then(|raw| raw.trim().parse::<u64>().ok())
            .filter(|secs| *secs > 0)
            .unwrap_or(DEFAULT_BOOTSTRAP_TIMEOUT_SECS);
        Self {
            enabled,
            strict,
            timeout_secs,
        }
    }
}

fn parse_bool_flag(raw: &str) -> bool {
    matches!(
        raw.trim().to_ascii_lowercase().as_str(),
        "1" | "true" | "yes" | "on"
    )
}

/// 首屏预热执行结果（无任何 token / Cookie / 响应原文）。
#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct BootstrapOutcome {
    pub enabled: bool,
    pub ok: bool,
    pub strict: bool,
    pub total_requests: usize,
    pub succeeded: usize,
    pub failed: usize,
    pub finalize_sent: bool,
    pub elapsed_ms: u64,
    pub error: Option<String>,
}

impl BootstrapOutcome {
    pub(super) fn new(cfg: &BootstrapConfig) -> Self {
        Self {
            enabled: cfg.enabled,
            ok: true,
            strict: cfg.strict,
            total_requests: 0,
            succeeded: 0,
            failed: 0,
            finalize_sent: false,
            elapsed_ms: 0,
            error: None,
        }
    }
}
