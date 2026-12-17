//! 设备解析、原始快照和重放契约；设备事实与凭据、Cookie、路由资料分开。

use anyhow::{bail, Context, Result};
use serde_json::{json, Value};
use std::sync::{
    atomic::{AtomicBool, Ordering},
    Mutex,
};
use std::time::{SystemTime, UNIX_EPOCH};

use crate::env::EnvProfile;
use crate::fingerprint::DeviceFingerprint;
use crate::flow::{http, refresh::RefreshConfig, SentinelTokenSource};

pub const GENERATOR_VERSION: &str = "sentinel-rs/device-fingerprint-v1/vm-observation-v2";
const BUILD_MANIFEST: &str = include_str!(concat!(env!("OUT_DIR"), "/device-build.txt"));

pub fn kernel_build() -> Value {
    let mut lines = BUILD_MANIFEST.lines();
    let fingerprint = lines.next().unwrap_or_default();
    let sources: serde_json::Map<String, Value> = lines
        .filter_map(|line| line.split_once('='))
        .map(|(name, digest)| (name.to_string(), Value::String(digest.to_string())))
        .collect();
    json!({
        "fingerprint": fingerprint,
        "algorithm": "sha1",
        "source_hashes": sources,
        "implementation": "sentinel-rs",
        "generator_version": GENERATOR_VERSION,
    })
}

#[derive(Debug, Clone)]
pub struct PreparedDeviceContext {
    pub fingerprint: DeviceFingerprint,
    pub device_id: String,
    pub user_agent: String,
    pub accept_language: String,
    pub strict_replay: bool,
    pub strict_vm: Option<Value>,
    /// 历史普通刷新在 auth 与 Sentinel 采用不同来源，采集不能顺便改写此行为。
    pub legacy_refresh_policy: bool,
}

impl PreparedDeviceContext {
    pub fn prepare(cfg: &RefreshConfig) -> Result<Self> {
        let legacy_refresh_policy = !cfg.strict_replay && cfg.fingerprint.is_none();
        let now = now_ts();
        let cookie_ids: Vec<&str> = cfg
            .cookies
            .iter()
            .filter(|cookie| cookie.name.eq_ignore_ascii_case("oai-did"))
            .filter(|cookie| {
                matches!(
                    cookie
                        .domain
                        .trim()
                        .trim_start_matches('.')
                        .to_ascii_lowercase()
                        .as_str(),
                    "auth.openai.com" | "chatgpt.com" | "sentinel.openai.com"
                )
            })
            .filter(|cookie| cookie.expires.map(|expiry| expiry > now).unwrap_or(true))
            .map(|cookie| cookie.value.trim())
            .filter(|id| !id.is_empty())
            .collect();
        let explicit_id = cfg.device_id.trim();
        if cfg.strict_replay {
            if explicit_id.is_empty() {
                bail!("strict_replay_missing_device_id");
            }
            if cookie_ids.iter().any(|id| *id != explicit_id) {
                bail!("strict_replay_device_id_conflict");
            }
        }
        let ordinary_cookie_id = cfg
            .cookies
            .iter()
            .find(|cookie| {
                cookie.name.eq_ignore_ascii_case("oai-did") && !cookie.value.trim().is_empty()
            })
            .map(|cookie| cookie.value.trim());
        let cookie_id = if legacy_refresh_policy {
            ordinary_cookie_id
        } else {
            cookie_ids.first().copied()
        };
        let device_id = if !explicit_id.is_empty() {
            explicit_id.to_string()
        } else if let Some(id) = cookie_id {
            id.to_string()
        } else {
            uuid::Uuid::new_v4().to_string()
        };
        let fingerprint = match &cfg.fingerprint {
            Some(fp) => fp.clone(),
            None if cfg.strict_replay => bail!("strict_replay_missing_fingerprint"),
            None if legacy_refresh_policy => DeviceFingerprint::generate_for_country(
                Some(explicit_id).filter(|value| !value.is_empty()),
                cfg.country.as_deref(),
            ),
            None => {
                DeviceFingerprint::generate_for_country(Some(&device_id), cfg.country.as_deref())
            }
        };
        // 原始快照绝不被旁边的兼容请求参数改写，旧普通路径则保留独立的 UA/语言。
        if !legacy_refresh_policy
            && (cfg
                .user_agent
                .as_ref()
                .is_some_and(|ua| ua != &fingerprint.user_agent)
                || cfg
                    .accept_language
                    .as_ref()
                    .is_some_and(|lang| lang != &fingerprint.accept_language))
        {
            bail!("device_fingerprint_override_conflict");
        }
        validate_fingerprint(&fingerprint)?;
        if cfg.strict_replay {
            validate_vm(
                cfg.strict_vm
                    .as_ref()
                    .context("strict_replay_missing_vm_observation")?,
            )?;
        }
        Ok(Self {
            user_agent: if legacy_refresh_policy {
                cfg.user_agent
                    .clone()
                    .filter(|value| !value.trim().is_empty())
                    .unwrap_or_else(|| crate::flow::DEFAULT_USER_AGENT.to_string())
            } else {
                fingerprint.user_agent.clone()
            },
            accept_language: if legacy_refresh_policy {
                cfg.accept_language
                    .clone()
                    .filter(|value| !value.trim().is_empty())
                    .unwrap_or_else(|| crate::flow::DEFAULT_ACCEPT_LANGUAGE.to_string())
            } else {
                fingerprint.accept_language.clone()
            },
            fingerprint,
            device_id,
            strict_replay: cfg.strict_replay,
            strict_vm: cfg.strict_vm.clone(),
            legacy_refresh_policy,
        })
    }

    /// 注册画像已由既有链路确定，此入口只采集，不生成或调整任何字段。
    pub fn for_registration(fp: &DeviceFingerprint, device_id: &str) -> Self {
        Self {
            fingerprint: fp.clone(),
            device_id: device_id.to_string(),
            user_agent: fp.user_agent.clone(),
            accept_language: fp.accept_language.clone(),
            strict_replay: false,
            strict_vm: None,
            legacy_refresh_policy: false,
        }
    }

    pub fn build_client(&self, proxy: Option<&str>) -> Result<http::Client> {
        http::Client::build_strict(
            &self.user_agent,
            proxy,
            http::RetryPolicy::default(),
            &self.fingerprint.emulation,
        )
    }

    /// 从真实构造后的 VM 读取事实，原始 fingerprint 中的 timezone 不代替观测值。
    pub fn vm_environment(&self) -> Result<EnvProfile> {
        let fp = &self.fingerprint;
        let mut environment = EnvProfile {
            user_agent: fp.user_agent.clone(),
            language: fp.locale.clone(),
            languages: fp.lang_list(),
            platform: fp.platform.clone(),
            vendor: fp.vendor.clone(),
            hardware_concurrency: fp.hardware_concurrency,
            device_memory: fp.device_memory,
            max_touch_points: fp.max_touch_points,
            screen_width: fp.screen_width,
            screen_height: fp.screen_height,
            device_pixel_ratio: fp.device_pixel_ratio,
            ..EnvProfile::default()
        };
        if self.strict_replay {
            let facts = self
                .strict_vm
                .as_ref()
                .context("strict_replay_missing_vm_observation")?;
            validate_vm(facts)?;
            environment.enable_runtime_overrides = true;
            environment.timezone = facts["timezone_iana"].as_str().unwrap_or("").to_string();
            environment.webgl_vendor = facts["webgl_vendor"].as_str().unwrap().to_string();
            environment.webgl_renderer = facts["webgl_renderer"].as_str().unwrap().to_string();
            let nav = &facts["navigator"];
            environment.user_agent = nav["userAgent"].as_str().unwrap().to_string();
            environment.language = nav["language"].as_str().unwrap().to_string();
            environment.languages = nav["languages"]
                .as_array()
                .unwrap()
                .iter()
                .map(|item| item.as_str().unwrap().to_string())
                .collect();
            environment.platform = nav["platform"].as_str().unwrap().to_string();
            environment.vendor = nav["vendor"].as_str().unwrap().to_string();
            environment.hardware_concurrency = integer_value(&nav["hardwareConcurrency"]).unwrap();
            environment.device_memory = integer_value(&nav["deviceMemory"]).unwrap();
            environment.max_touch_points = integer_value(&nav["maxTouchPoints"]).unwrap();
            environment.screen_width = integer_value(&facts["screen"]["width"]).unwrap();
            environment.screen_height = integer_value(&facts["screen"]["height"]).unwrap();
            environment.device_pixel_ratio = facts["window"]["devicePixelRatio"].as_f64().unwrap();
            environment.viewport_width = integer_value(&facts["window"]["innerWidth"]);
            environment.viewport_height = integer_value(&facts["window"]["innerHeight"]);
        }
        Ok(environment)
    }

    pub fn new_vm(&self) -> Result<crate::vm::Vm> {
        if !self.strict_replay {
            if self.legacy_refresh_policy {
                return Ok(crate::mint::new_vm(&crate::flow::sentinel::profile_for(
                    &self.user_agent,
                    &self.accept_language,
                )));
            }
            return Ok(crate::mint::new_vm(
                &crate::flow::sentinel::profile_from_fp(&self.fingerprint),
            ));
        }
        let machine = crate::mint::new_vm_for(&self.vm_environment()?);
        if self.strict_replay {
            let facts = self.strict_vm.as_ref().unwrap();
            // 所有字段已先验证，这里按原值覆盖保存时实际可读取的尺寸。
            for (section, object_key, names) in [
                (
                    "screen",
                    Some("screen"),
                    vec![
                        "width",
                        "height",
                        "availWidth",
                        "availHeight",
                        "colorDepth",
                        "pixelDepth",
                    ],
                ),
                (
                    "window",
                    None,
                    vec![
                        "innerWidth",
                        "innerHeight",
                        "outerWidth",
                        "outerHeight",
                        "devicePixelRatio",
                    ],
                ),
            ] {
                let object = match object_key {
                    Some(key) => match crate::value::obj_get(&machine.window, key) {
                        Some(crate::value::Value::Obj(object)) => object,
                        _ => bail!("strict_replay_vm_object_missing"),
                    },
                    None => machine.window.clone(),
                };
                for name in names {
                    crate::value::obj_set(
                        &object,
                        name,
                        crate::value::from_json(&facts[section][name]),
                    );
                }
            }
        }
        Ok(machine)
    }

    pub fn snapshot(&self, client: &http::Client, operation: &str, capture_kind: &str) -> Value {
        let vm = match self.new_vm() {
            Ok(machine) => {
                let mut observed = crate::env::observe_window(&machine.window);
                observed["execution_status"] = json!("configured_vm_not_challenge_execution");
                observed
            }
            Err(_) => json!({"observation_status": "unobserved"}),
        };
        let raw = serde_json::to_value(&self.fingerprint).expect("原始设备结构可序列化");
        let fields: Vec<_> = raw.as_object().unwrap().keys().cloned().collect();
        json!({
            "capture_kind": capture_kind,
            "operation": operation,
            "profile_driver": "sentinel_rs",
            "profile_source": "runtime",
            "registration_driver": if operation == "registration" { "sentinel_rs" } else { "" },
            "kernel_build": kernel_build(),
            "generator_version": GENERATOR_VERSION,
            "device_id": self.device_id,
            "emulation": format!("{:?}", client.emulation),
            "raw_payload": raw,
            "captured_fields": fields,
            "http_observation": client.observations(),
            "vm_observation": vm,
            "captured_at": capture_time(),
            "observation_status": "partial",
            "strict_replay": self.strict_replay,
        })
    }
}

fn validate_fingerprint(fp: &DeviceFingerprint) -> Result<()> {
    if !matches!(
        fp.emulation.as_str(),
        "Chrome140" | "Chrome145" | "Chrome146" | "Chrome149"
    ) || http::parse_emulation(&fp.emulation).is_none()
    {
        bail!("strict_replay_unsupported_emulation");
    }
    fp.version_consistency().map_err(anyhow::Error::msg)?;
    let major = fp.tls_major().unwrap();
    if fp.chrome_major != major
        || fp.impersonate != format!("chrome{major}")
        || !fp.browser_version.starts_with(&format!("{major}."))
        || !fp.chrome_full_version.starts_with(&format!("{major}."))
    {
        bail!("device_fingerprint_version_mismatch");
    }
    if fp.accept_language != fp.lang_full {
        bail!("device_fingerprint_language_mismatch");
    }
    if fp.screen_width <= 0
        || fp.screen_height <= 0
        || fp.viewport_w <= 0
        || fp.viewport_h <= 0
        || !fp.device_pixel_ratio.is_finite()
        || fp.device_pixel_ratio <= 0.0
    {
        bail!("device_fingerprint_invalid_dimensions");
    }
    Ok(())
}

fn validate_vm(facts: &Value) -> Result<()> {
    for key in ["userAgent", "language", "platform", "vendor"] {
        if !facts["navigator"][key].is_string() {
            bail!("strict_replay_vm_field_missing: navigator.{key}");
        }
    }
    if !facts["navigator"]["languages"]
        .as_array()
        .is_some_and(|items| !items.is_empty() && items.iter().all(Value::is_string))
    {
        bail!("strict_replay_vm_field_missing: navigator.languages");
    }
    for (section, keys) in [
        (
            "navigator",
            vec!["hardwareConcurrency", "deviceMemory", "maxTouchPoints"],
        ),
        (
            "screen",
            vec![
                "width",
                "height",
                "availWidth",
                "availHeight",
                "colorDepth",
                "pixelDepth",
            ],
        ),
        (
            "window",
            vec!["innerWidth", "innerHeight", "outerWidth", "outerHeight"],
        ),
    ] {
        for key in keys {
            if integer_value(&facts[section][key]).is_none() {
                bail!("strict_replay_vm_field_missing: {section}.{key}");
            }
        }
    }
    if facts["window"]["devicePixelRatio"].as_f64().is_none()
        || !facts["webgl_vendor"].is_string()
        || !facts["webgl_renderer"].is_string()
        || facts.get("timezone_iana").is_none()
        || !(facts["timezone_iana"].is_null() || facts["timezone_iana"].is_string())
        || !matches!(
            facts["timezone_status"].as_str(),
            Some("observed" | "unavailable")
        )
    {
        bail!("strict_replay_vm_field_missing");
    }
    Ok(())
}

fn integer_value(value: &Value) -> Option<i64> {
    value.as_i64().or_else(|| {
        value
            .as_f64()
            .filter(|number| {
                number.is_finite()
                    && number.fract() == 0.0
                    && *number >= i64::MIN as f64
                    && *number <= i64::MAX as f64
            })
            .map(|number| number as i64)
    })
}

/// 初次与退出时都输出设备事实，后续步骤失败也能由 Python 独立消费。
pub struct DeviceCapture<'a> {
    context: &'a PreparedDeviceContext,
    client: &'a http::Client,
    sentinel: &'a dyn SentinelTokenSource,
    operation: &'a str,
    capture_kind: &'a str,
    device_id: Mutex<String>,
    registration_confirmed: AtomicBool,
}

impl<'a> DeviceCapture<'a> {
    pub fn new(
        context: &'a PreparedDeviceContext,
        client: &'a http::Client,
        sentinel: &'a dyn SentinelTokenSource,
        operation: &'a str,
        capture_kind: &'a str,
    ) -> Self {
        let capture = Self {
            context,
            client,
            sentinel,
            operation,
            capture_kind,
            device_id: Mutex::new(context.device_id.clone()),
            registration_confirmed: AtomicBool::new(false),
        };
        capture.publish();
        capture
    }

    pub fn set_device_id(&self, device_id: &str) {
        *self.device_id.lock().unwrap_or_else(|e| e.into_inner()) = device_id.to_string();
    }

    /// 只有远端 user/register 已接受后，才把本轮设备事实标记为注册快照。
    pub fn confirm_registration(&self) {
        self.registration_confirmed.store(true, Ordering::SeqCst);
        self.publish();
    }

    pub fn snapshot(&self) -> Value {
        let mut snapshot = self
            .context
            .snapshot(self.client, self.operation, self.capture_kind);
        snapshot["device_id"] = json!(*self.device_id.lock().unwrap_or_else(|e| e.into_inner()));
        if self.registration_confirmed.load(Ordering::SeqCst) {
            snapshot["capture_kind"] = json!("registration");
            snapshot["operation"] = json!("registration");
            snapshot["registration_driver"] = json!("sentinel_rs");
            snapshot["registration_evidence"] = json!({"user_register_accepted": true});
            snapshot["provenance"] = json!({"user_register_accepted": true});
        }
        if let Some(vm) = self.sentinel.device_vm_observation() {
            snapshot["vm_observation"] = vm;
        }
        if let Some(http) = self.sentinel.device_http_observation() {
            if let Some(requests) = snapshot["http_observation"]["requests"].as_array_mut() {
                for request in requests.iter_mut() {
                    request["scope"] = json!("auth_transport_dispatch");
                }
                if let Some(sentinel_requests) = http["requests"].as_array() {
                    for request in sentinel_requests {
                        let mut request = request.clone();
                        request["scope"] = json!("sentinel_transport_dispatch");
                        requests.push(request);
                    }
                }
            }
        }
        snapshot
    }

    pub fn publish(&self) {
        let snapshot = self.snapshot();
        crate::protocol::emit("device_snapshot", snapshot.clone());
        if let Err(error) = write_sidecar(&snapshot) {
            tracing::warn!("[device] 设备快照写入失败: {error}");
        }
    }
}

impl Drop for DeviceCapture<'_> {
    fn drop(&mut self) {
        self.publish();
    }
}

pub fn write_sidecar(snapshot: &Value) -> Result<()> {
    let Some(path) = std::env::var_os("SENTINEL_DEVICE_SNAPSHOT_PATH") else {
        return Ok(());
    };
    let path = std::path::PathBuf::from(path);
    let temporary = path.with_extension(format!("device-{}.tmp", std::process::id()));
    let bytes = serde_json::to_vec(snapshot)?;
    std::fs::write(&temporary, bytes)?;
    std::fs::rename(&temporary, path)?;
    Ok(())
}

/// 隔离探针只发送无凭据 GET；目标必须在 loopback 或经 loopback 代理抵达受控握手端。
pub async fn probe_device(cfg: &RefreshConfig) -> Result<Value> {
    let context = PreparedDeviceContext::prepare(cfg)?;
    let target = cfg
        .device_probe_url
        .as_deref()
        .unwrap_or("https://auth.openai.com/");
    let uri = target
        .parse::<wreq::Uri>()
        .context("device_probe_invalid_url")?;
    let local = |host: &str| matches!(host, "127.0.0.1" | "localhost" | "[::1]" | "::1");
    let host = uri.host().context("device_probe_invalid_url")?;
    let proxy_is_local = cfg
        .proxy
        .as_deref()
        .and_then(|proxy| http::normalize_proxy_url(proxy).ok())
        .and_then(|proxy| proxy.parse::<wreq::Uri>().ok())
        .and_then(|proxy| proxy.host().map(local))
        .unwrap_or(false);
    if uri.scheme_str() != Some("https") && !(uri.scheme_str() == Some("http") && local(host)) {
        bail!("device_probe_target_not_allowed");
    }
    if !local(host) && !(host == "auth.openai.com" && proxy_is_local) {
        bail!("device_probe_requires_loopback");
    }
    let client = context.build_client(cfg.proxy.as_deref())?;
    let spec = crate::flow::auth::AuthRequestBuilder::new(
        &context.user_agent,
        &context.accept_language,
        &context.device_id,
    )
    .with_fingerprint(&context.fingerprint)
    .authorize_init_spec(target);
    let result = client.execute_once(&spec).await;
    let mut snapshot = context.snapshot(&client, "device_probe", "operation");
    snapshot["probe_result"] = match result {
        Ok(response) => json!({"status": response.status}),
        Err(_) => json!({"error": "transport_failed", "expected_for_client_hello_capture": true}),
    };
    write_sidecar(&snapshot)?;
    Ok(snapshot)
}

fn now_ts() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0)
}

/// 系统实测采集时刻统一输出 UTC ISO 8601，数据库无需猜测数字时间单位。
pub fn capture_time() -> String {
    let timestamp = now_ts();
    let days = timestamp.div_euclid(86_400);
    let seconds = timestamp.rem_euclid(86_400);
    let shifted = days + 719_468;
    let era = shifted.div_euclid(146_097);
    let day_of_era = shifted - era * 146_097;
    let year_of_era =
        (day_of_era - day_of_era / 1460 + day_of_era / 36_524 - day_of_era / 146_096) / 365;
    let mut year = year_of_era + era * 400;
    let day_of_year = day_of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
    let month_part = (5 * day_of_year + 2) / 153;
    let day = day_of_year - (153 * month_part + 2) / 5 + 1;
    let month = month_part + if month_part < 10 { 3 } else { -9 };
    year += if month <= 2 { 1 } else { 0 };
    format!(
        "{year:04}-{month:02}-{day:02}T{:02}:{:02}:{:02}Z",
        seconds / 3600,
        seconds / 60 % 60,
        seconds % 60
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::flow::refresh::CookieSeed;

    #[test]
    fn ordinary_refresh_retains_default_transport_and_independent_sentinel_profile() {
        let cfg = RefreshConfig {
            device_id: "saved-device".into(),
            country: Some("JP".into()),
            ..RefreshConfig::default()
        };
        let prepared = PreparedDeviceContext::prepare(&cfg).unwrap();
        assert_eq!(prepared.device_id, "saved-device");
        assert_eq!(prepared.user_agent, crate::flow::DEFAULT_USER_AGENT);
        assert_eq!(
            prepared.accept_language,
            crate::flow::DEFAULT_ACCEPT_LANGUAGE
        );
        assert_eq!(
            prepared.fingerprint,
            DeviceFingerprint::generate_for_country(Some("saved-device"), Some("JP"))
        );
        let source = crate::flow::sentinel::live_source_prepared(&prepared, None).unwrap();
        assert_eq!(source.profile().user_agent, crate::flow::DEFAULT_USER_AGENT);
        assert_eq!(source.profile().language, "en-US");
        assert_eq!(source.profile().screen_width, 1920);
        assert_eq!(source.profile().screen_height, 1080);
    }

    #[test]
    fn ordinary_refresh_keeps_explicit_ua_outside_generated_raw_fingerprint() {
        let cfg = RefreshConfig {
            device_id: "seed".into(),
            user_agent: Some("caller-specified-ua".into()),
            accept_language: Some("fr-FR,fr;q=0.9".into()),
            ..RefreshConfig::default()
        };
        let prepared = PreparedDeviceContext::prepare(&cfg).unwrap();
        assert_eq!(prepared.user_agent, "caller-specified-ua");
        assert_eq!(prepared.accept_language, "fr-FR,fr;q=0.9");
        assert_eq!(
            prepared.fingerprint,
            DeviceFingerprint::generate_for_country(Some("seed"), None)
        );
    }

    #[test]
    fn supplied_raw_fingerprint_roundtrips_without_refilling_or_regeneration() {
        let fp = DeviceFingerprint::generate(Some("raw"));
        let raw = serde_json::to_value(&fp).unwrap();
        let decoded: DeviceFingerprint = serde_json::from_value(raw.clone()).unwrap();
        let cfg = RefreshConfig {
            fingerprint: Some(decoded),
            device_id: "different-seed".into(),
            ..RefreshConfig::default()
        };
        let prepared = PreparedDeviceContext::prepare(&cfg).unwrap();
        assert_eq!(serde_json::to_value(prepared.fingerprint).unwrap(), raw);
        let mut incomplete = raw;
        incomplete.as_object_mut().unwrap().remove("timezone");
        assert!(serde_json::from_value::<DeviceFingerprint>(incomplete).is_err());
    }

    #[test]
    fn strict_context_rejects_missing_evidence_and_conflicting_cookie() {
        let cfg = RefreshConfig {
            strict_replay: true,
            device_id: "pinned".into(),
            fingerprint: Some(DeviceFingerprint::generate(Some("strict"))),
            strict_kernel_build: Some(kernel_build()),
            ..RefreshConfig::default()
        };
        assert_eq!(
            PreparedDeviceContext::prepare(&cfg)
                .unwrap_err()
                .to_string(),
            "strict_replay_missing_vm_observation"
        );
        let mut conflict = cfg;
        conflict.cookies.push(CookieSeed {
            name: "oai-did".into(),
            value: "different".into(),
            domain: "chatgpt.com".into(),
            ..CookieSeed::default()
        });
        assert!(PreparedDeviceContext::prepare(&conflict)
            .unwrap_err()
            .to_string()
            .contains("device_id_conflict"));
    }

    #[test]
    fn strict_replay_allows_different_or_missing_kernel_build_when_vm_matches() {
        let ordinary = PreparedDeviceContext::prepare(&RefreshConfig {
            device_id: "same".into(),
            ..RefreshConfig::default()
        })
        .unwrap();
        let machine = ordinary.new_vm().unwrap();
        let mut cfg = RefreshConfig {
            device_id: ordinary.device_id,
            fingerprint: Some(ordinary.fingerprint),
            strict_replay: true,
            strict_vm: Some(crate::env::observe_window(&machine.window)),
            ..RefreshConfig::default()
        };
        for build in [
            None,
            Some(json!({})),
            Some(json!({"fingerprint": "older-build"})),
        ] {
            cfg.strict_kernel_build = build;
            assert!(PreparedDeviceContext::prepare(&cfg).is_ok());
        }
    }

    #[test]
    fn strict_replay_preserves_observed_unavailable_timezone_and_window_dimensions() {
        let ordinary = PreparedDeviceContext::prepare(&RefreshConfig {
            device_id: "same".into(),
            ..RefreshConfig::default()
        })
        .unwrap();
        let machine = ordinary.new_vm().unwrap();
        let mut facts = crate::env::observe_window(&machine.window);
        facts["window"]["outerHeight"] = json!(777.0);
        let cfg = RefreshConfig {
            device_id: ordinary.device_id.clone(),
            fingerprint: Some(ordinary.fingerprint.clone()),
            strict_replay: true,
            strict_kernel_build: Some(kernel_build()),
            strict_vm: Some(facts.clone()),
            ..RefreshConfig::default()
        };
        let replay = PreparedDeviceContext::prepare(&cfg).unwrap();
        assert_eq!(
            crate::env::observe_window(&replay.new_vm().unwrap().window),
            facts
        );
    }
}
