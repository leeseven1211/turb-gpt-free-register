//! 传输层：注册链用的 HTTP Client 包装（**wreq / BoringSSL**）。
//!
//! 上游 Python 侧走 `http_client_wreq.py`（wreq = TLS / HTTP2 指纹伪装）。本 crate
//! 现在同样走 **wreq**：TLS 用 BoringSSL（btls），默认套 Chrome 的 JA3 / JA4 /
//! HTTP/2 SETTINGS + 窗口 + 伪头顺序，不再是 reqwest 的 OpenSSL/rustls 指纹。
//!
//! 所有指纹差异都收敛在本文件里：换 emulation / 换传输库只需替换 [`Client`] 的
//! 内部实现，[`RequestSpec`] 与上层流程（`auth` / `authorize` / `mod`）不变。
//!
//! ## 构建要求
//!
//! BoringSSL 要本地编译：MSVC + nasm + Strawberry Perl + LLVM(libclang)。
//! 必须用仓库根的 `build.ps1`（自动 call `vcvars64.bat` 并设 `LIBCLANG_PATH`）。
//!
//! ## emulation
//!
//! 默认 `wreq_util::Emulation::Chrome146`（wreq-util 0.2.0 里可用的 Chrome 档位），
//! 可用环境变量 `TURB_WREQ_EMULATION` 覆盖（值形如 `Chrome146` / `Chrome149`，
//! 大小写 / `_` / `-` 不敏感）。
//!
//! ⚠️ 设备指纹路径在 `Chrome140` / `Chrome145` / `Chrome146` / `Chrome149` 四档里
//! **按档位同版本**配 UA / `sec-ch-ua` / full-version-list（硬规则：TLS 档位必须等于
//! 声称的版本）。wreq-util 最高只到 `Chrome149`，所以任何路径都**不允许**声称 150+
//! 的版本 —— 否则握手是 149、UA 说 152，ja4 一比就穿帮。
//!
//! ## 离线可测的部分（不碰网络）
//!
//!   * [`RetryPolicy`] 的 `should_retry` / `delay_ms`
//!   * [`RequestSpec`] 的构造、header 查找、日志脱敏
//!   * [`normalize_proxy_url`]、[`parse_emulation`] 与 [`Client::build`]（只构造，不发请求）

use anyhow::{bail, Context, Result};
use serde::de::DeserializeOwned;
use serde_json::Value as JsonValue;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tracing::{debug, warn};
use wreq::cookie::{CookieStore, Cookies, Jar};
use wreq::header::{HeaderMap, HeaderName, HeaderValue, CONTENT_TYPE, USER_AGENT};
use wreq_util::{Emulation, Profile};

pub const DEFAULT_TIMEOUT_SECS: u64 = 30;

/// 默认 emulation（wreq-util 0.2.0 提供的 Chrome 档，与指纹的 `impersonate` 同档）。
///
/// 注意类型是 [`Profile`]：`wreq_util::Emulation::Chrome146` 是挂在 wreq-util
/// 的 `Emulation` 配置结构体上的关联常量，值的类型是 `Profile`。
pub const DEFAULT_EMULATION: Profile = Emulation::Chrome146;

/// 覆盖 emulation 的环境变量名。
pub const EMULATION_ENV: &str = "TURB_WREQ_EMULATION";

/// 只由严格刷新开启的设备身份围栏；不输出 Cookie 原值。
#[derive(Debug)]
pub struct StrictDeviceIdChanged;

impl std::fmt::Display for StrictDeviceIdChanged {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("strict_replay_device_id_changed")
    }
}

impl std::error::Error for StrictDeviceIdChanged {}

pub fn is_device_id_changed(error: &anyhow::Error) -> bool {
    error.downcast_ref::<StrictDeviceIdChanged>().is_some()
}

/// HTTP 方法（只用到 GET/POST，够注册链用）。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Method {
    Get,
    Post,
}

#[cfg(test)]
mod device_header_tests {
    use super::*;

    #[test]
    fn observation_preserves_absent_empty_values_and_omits_credentials() {
        let client =
            Client::build_strict("test-ua", None, RetryPolicy::default(), "Chrome149").unwrap();
        let mut spec = RequestSpec::get("device-test", "https://auth.openai.com/?email=private");
        spec.headers = vec![
            ("user-agent".into(), "saved-ua".into()),
            ("accept-language".into(), "".into()),
            ("authorization".into(), "Bearer private-at".into()),
            ("cookie".into(), "private-session".into()),
        ];
        let mut headers = HeaderMap::new();
        for (name, value) in &spec.headers {
            headers.insert(
                HeaderName::from_bytes(name.as_bytes()).unwrap(),
                HeaderValue::from_str(value).unwrap(),
            );
        }
        client.record_device_headers(&spec, &headers);
        let observed = client.observations();
        let fields = &observed["requests"][0]["headers"];
        assert_eq!(fields["user-agent"]["value"], "saved-ua");
        assert_eq!(fields["accept-language"]["state"], "sent_empty");
        assert_eq!(fields["sec-ch-ua-platform-version"]["state"], "not_sent");
        let encoded = observed.to_string();
        for secret in ["private-at", "private-session", "email=private"] {
            assert!(!encoded.contains(secret));
        }
        assert_eq!(observed["requests"][0]["site"], "auth.openai.com");
    }

    #[test]
    fn unsupported_strict_emulation_never_falls_back() {
        assert!(Client::build_strict("test", None, RetryPolicy::default(), "Chrome152").is_err());
    }

    #[tokio::test]
    async fn execute_once_with_timeout_aborts_stalled_response() {
        use std::io::Read;
        use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        listener.set_nonblocking(true).unwrap();
        let count = Arc::new(AtomicUsize::new(0));
        let done = Arc::new(AtomicBool::new(false));
        let observed_count = count.clone();
        let server_done = done.clone();
        let server = std::thread::spawn(move || {
            let mut held = Vec::new();
            let deadline = std::time::Instant::now() + Duration::from_secs(2);
            while !server_done.load(Ordering::SeqCst) && std::time::Instant::now() < deadline {
                match listener.accept() {
                    Ok((mut stream, _)) => {
                        observed_count.fetch_add(1, Ordering::SeqCst);
                        let mut bytes = [0; 4096];
                        let _ = stream.set_read_timeout(Some(Duration::from_millis(50)));
                        let _ = stream.read(&mut bytes);
                        held.push(stream);
                    }
                    Err(error) if error.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                    Err(error) => panic!("{error}"),
                }
            }
        });
        let client =
            Client::build_strict("test", None, RetryPolicy::default(), "Chrome149").unwrap();
        let spec = RequestSpec::get("bootstrap-timeout-test", format!("http://{address}/"));
        let err = client
            .execute_once_with_timeout(&spec, Duration::from_millis(80))
            .await
            .unwrap_err();
        done.store(true, Ordering::SeqCst);
        server.join().unwrap();
        assert!(
            err.to_string().contains("请求超时"),
            "unexpected error: {err:#}"
        );
        assert_eq!(count.load(Ordering::SeqCst), 1);
    }
}

#[cfg(test)]
mod strict_refresh_device_tests {
    use super::*;
    use std::io::{Read, Write};
    use std::sync::atomic::{AtomicUsize, Ordering};

    fn client() -> Client {
        let mut client = Client::build_strict(
            "fixture-UA",
            None,
            RetryPolicy {
                max_attempts: 2,
                base_delay_ms: 1,
                ..RetryPolicy::default()
            },
            "Chrome149",
        )
        .unwrap();
        for domain in [".auth.openai.com", ".chatgpt.com", "127.0.0.1"] {
            client
                .add_cookie("oai-did", "saved-device", domain, "/", false)
                .unwrap();
        }
        client.pin_device_id("saved-device");
        client
    }

    #[tokio::test]
    async fn strict_refresh_rejects_changed_cookie_before_dispatch() {
        let client = client();
        client
            .add_cookie("oai-did", "changed-device", ".auth.openai.com", "/", true)
            .unwrap();
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        listener.set_nonblocking(true).unwrap();
        let spec = RequestSpec::get(
            "fixture",
            format!("http://{}/", listener.local_addr().unwrap()),
        );
        let error = client.execute(&spec).await.unwrap_err();
        assert_eq!(error.to_string(), "strict_replay_device_id_changed");
        assert_eq!(
            listener.accept().unwrap_err().kind(),
            std::io::ErrorKind::WouldBlock
        );
    }

    #[tokio::test]
    async fn strict_refresh_rejects_response_cookie_before_retry() {
        let client = client();
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        listener.set_nonblocking(true).unwrap();
        let count = Arc::new(AtomicUsize::new(0));
        let received = count.clone();
        let server = std::thread::spawn(move || {
            let deadline = std::time::Instant::now() + Duration::from_millis(300);
            while std::time::Instant::now() < deadline {
                match listener.accept() {
                    Ok((mut stream, _)) => {
                        received.fetch_add(1, Ordering::SeqCst);
                        let mut bytes = Vec::new();
                        stream.set_nonblocking(false).unwrap();
                        stream
                            .set_read_timeout(Some(Duration::from_millis(100)))
                            .unwrap();
                        while !bytes.windows(4).any(|part| part == b"\r\n\r\n") {
                            let mut chunk = [0; 8192];
                            let size = stream.read(&mut chunk).unwrap();
                            if size == 0 {
                                break;
                            }
                            bytes.extend_from_slice(&chunk[..size]);
                        }
                        stream.write_all(b"HTTP/1.1 503 Service Unavailable\r\nSet-Cookie: oai-did=changed-device; Path=/\r\nContent-Length: 0\r\nConnection: close\r\n\r\n").unwrap();
                    }
                    Err(error) if error.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::yield_now()
                    }
                    Err(error) => panic!("{error}"),
                }
            }
        });
        let error = client
            .execute(&RequestSpec::get("fixture", format!("http://{address}/")))
            .await
            .unwrap_err();
        server.join().unwrap();
        assert_eq!(
            error.to_string(),
            "strict_replay_device_id_changed",
            "{error:#}; count={}",
            count.load(Ordering::SeqCst)
        );
        assert_eq!(count.load(Ordering::SeqCst), 1);
    }

    #[test]
    fn strict_refresh_rejects_missing_or_path_conflicting_cookie() {
        let client = client();
        client
            .add_cookie(
                "oai-did",
                "changed-device",
                ".auth.openai.com",
                "/api/accounts",
                true,
            )
            .unwrap();
        assert!(client
            .check_device_id("https://auth.openai.com/api/accounts/password/verify")
            .is_err());
        let deleted = self::client();
        deleted.jar.add(
            "oai-did=; Domain=chatgpt.com; Path=/; Max-Age=0",
            "https://chatgpt.com/",
        );
        assert!(deleted.check_device_id("https://auth.openai.com/").is_err());
        let mut missing = Client::build("fixture-UA", None, RetryPolicy::default()).unwrap();
        missing.pin_device_id("saved-device");
        assert!(missing.check_device_id("https://auth.openai.com/").is_err());
    }

    #[tokio::test]
    async fn default_clients_preserve_request_and_retry_after_cookie_change() {
        let client = Client::build_strict(
            "fixture-UA",
            None,
            RetryPolicy {
                max_attempts: 2,
                base_delay_ms: 1,
                ..RetryPolicy::default()
            },
            "Chrome149",
        )
        .unwrap();
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        listener.set_nonblocking(true).unwrap();
        let server = std::thread::spawn(move || {
            let deadline = std::time::Instant::now() + Duration::from_secs(2);
            let mut requests = Vec::new();
            while requests.len() < 2 && std::time::Instant::now() < deadline {
                match listener.accept() {
                    Ok((mut stream, _)) => {
                        stream.set_nonblocking(false).unwrap();
                        stream
                            .set_read_timeout(Some(Duration::from_millis(500)))
                            .unwrap();
                        let mut bytes = Vec::new();
                        while !bytes.windows(4).any(|part| part == b"\r\n\r\n") {
                            let mut chunk = [0; 8192];
                            let size = stream.read(&mut chunk).unwrap();
                            if size == 0 {
                                break;
                            }
                            bytes.extend_from_slice(&chunk[..size]);
                        }
                        requests.push(String::from_utf8(bytes).unwrap());
                        let response = if requests.len() == 1 {
                            b"HTTP/1.1 503 Service Unavailable\r\nSet-Cookie: oai-did=changed-device; Path=/\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".as_slice()
                        } else {
                            b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
                                .as_slice()
                        };
                        stream.write_all(response).unwrap();
                    }
                    Err(error) if error.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::yield_now()
                    }
                    Err(error) => panic!("{error}"),
                }
            }
            requests
        });
        let mut spec = RequestSpec::get("fixture", format!("http://{address}/fixture?scope=same"));
        spec.set_header("x-fixture", "same-parameter");
        assert_eq!(client.execute(&spec).await.unwrap().status, 200);
        let requests = server.join().unwrap();
        assert_eq!(requests.len(), 2);
        for request in &requests {
            assert!(request.starts_with("GET /fixture?scope=same HTTP/1.1\r\n"));
            assert!(request
                .to_ascii_lowercase()
                .contains("x-fixture: same-parameter\r\n"));
        }
        assert!(requests[1].contains("oai-did=changed-device"));
    }

    #[test]
    fn default_clients_keep_device_guard_disabled() {
        for client in [
            Client::build("fixture-UA", None, RetryPolicy::default()).unwrap(),
            Client::build_strict("fixture-UA", None, RetryPolicy::default(), "Chrome149").unwrap(),
        ] {
            client
                .add_cookie("oai-did", "changed-device", ".auth.openai.com", "/", true)
                .unwrap();
            assert!(client.check_device_id("https://auth.openai.com/").is_ok());
        }
        assert!(client().check_device_id("https://auth.openai.com/").is_ok());
    }
}

impl std::fmt::Display for Method {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Method::Get => f.write_str("GET"),
            Method::Post => f.write_str("POST"),
        }
    }
}

impl Method {
    fn to_wreq(self) -> wreq::Method {
        match self {
            Method::Get => wreq::Method::GET,
            Method::Post => wreq::Method::POST,
        }
    }
}

/// 非 JSON 的请求正文（`oauth/token` 的 form、`sentinel/req` 的 text/plain）。
///
/// 之所以不复用 [`RequestSpec::body`]：`serde_json::Value` 的键序是字典序，
/// 而这些请求在 Python 侧用的是 `urlencode()` / `json.dumps(separators=(",",":"))`
/// 的**固定字段顺序**，必须原样发出。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RawBody {
    pub content_type: &'static str,
    pub text: String,
}

/// 一个待发送的请求：纯数据，先构造、后发送，方便离线断言。
#[derive(Debug, Clone)]
pub struct RequestSpec {
    /// 日志/计划里用的短标签，例如 `auth.user_register`。
    pub label: &'static str,
    pub method: Method,
    pub url: String,
    pub headers: Vec<(String, String)>,
    pub body: Option<JsonValue>,
    /// 原始正文（与 `body` 互斥）。表单 / `text/plain` 请求走这里。
    pub raw_body: Option<RawBody>,
}

impl RequestSpec {
    pub fn get(label: &'static str, url: impl Into<String>) -> Self {
        Self {
            label,
            method: Method::Get,
            url: url.into(),
            headers: Vec::new(),
            body: None,
            raw_body: None,
        }
    }

    pub fn post_json(
        label: &'static str,
        url: impl Into<String>,
        headers: Option<Vec<(String, String)>>,
        body: Option<JsonValue>,
    ) -> Self {
        Self {
            label,
            method: Method::Post,
            url: url.into(),
            headers: headers.unwrap_or_default(),
            body,
            raw_body: None,
        }
    }

    /// POST 原始正文（自带 content-type）。用于 form 与 `text/plain` 请求。
    pub fn post_raw(
        label: &'static str,
        url: impl Into<String>,
        headers: Option<Vec<(String, String)>>,
        content_type: &'static str,
        text: impl Into<String>,
    ) -> Self {
        Self {
            label,
            method: Method::Post,
            url: url.into(),
            headers: headers.unwrap_or_default(),
            body: None,
            raw_body: Some(RawBody {
                content_type,
                text: text.into(),
            }),
        }
    }

    /// POST `x-www-form-urlencoded`（对齐 Python `urlencode()` + `data=`）。
    pub fn post_form(
        label: &'static str,
        url: impl Into<String>,
        headers: Option<Vec<(String, String)>>,
        form: impl Into<String>,
    ) -> Self {
        Self::post_raw(
            label,
            url,
            headers,
            "application/x-www-form-urlencoded",
            form,
        )
    }

    /// 原始正文（若有）。
    pub fn raw(&self) -> Option<&str> {
        self.raw_body.as_ref().map(|r| r.text.as_str())
    }

    /// 待发送字节（JSON 正文 / 原始正文 / 无）。
    pub fn payload(&self) -> Option<String> {
        match (&self.raw_body, &self.body) {
            (Some(raw), _) => Some(raw.text.clone()),
            (None, Some(body)) => Some(body.to_string()),
            (None, None) => None,
        }
    }

    pub fn with_headers(mut self, headers: Vec<(String, String)>) -> Self {
        for (name, value) in headers {
            self.set_header(&name, &value);
        }
        self
    }

    /// 同名 header 覆盖写（对齐浏览器行为，避免出现两份相同头）。
    pub fn set_header(&mut self, name: &str, value: &str) {
        if let Some(slot) = self
            .headers
            .iter_mut()
            .find(|(n, _)| n.eq_ignore_ascii_case(name))
        {
            slot.1 = value.to_string();
        } else {
            self.headers.push((name.to_string(), value.to_string()));
        }
    }

    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers
            .iter()
            .find(|(n, _)| n.eq_ignore_ascii_case(name))
            .map(|(_, v)| v.as_str())
    }

    /// `METHOD url (label)`，dry-run 打印用。
    pub fn describe(&self) -> String {
        format!("{} {} ({})", self.method, self.url, self.label)
    }

    /// 打印用：敏感头只留前缀。
    pub fn describe_with_headers(&self) -> String {
        let mut out = self.describe();
        for (name, value) in &self.headers {
            let lower = name.to_ascii_lowercase();
            let shown = if lower.contains("token")
                || lower.contains("authorization")
                || lower.contains("cookie")
            {
                let head: String = value.chars().take(12).collect();
                format!("{head}…<redacted>")
            } else {
                value.clone()
            };
            out.push_str(&format!("\n    {name}: {shown}"));
        }
        if let Some(body) = &self.body {
            out.push_str(&format!("\n    body: {body}"));
        }
        if let Some(raw) = &self.raw_body {
            out.push_str(&format!("\n    body[{}]: {}", raw.content_type, raw.text));
        }
        out
    }
}

/// 重试策略（纯逻辑，可单测）。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RetryPolicy {
    /// 总尝试次数（含首次）。
    pub max_attempts: u32,
    /// 退避基数：第 n 次重试等 base * 2^(n-1)。
    pub base_delay_ms: u64,
    /// 429 是否重试。
    pub retry_on_429: bool,
}

impl Default for RetryPolicy {
    fn default() -> Self {
        Self {
            max_attempts: 3,
            base_delay_ms: 400,
            retry_on_429: true,
        }
    }
}

impl RetryPolicy {
    /// `attempt` 是已经发生的第几次尝试（1-based）；`status` 是本次结果（None = 传输层错误）。
    pub fn should_retry(&self, attempt: u32, status: Option<u16>) -> bool {
        if attempt >= self.max_attempts {
            return false;
        }
        match status {
            None => true,
            Some(429) => self.retry_on_429,
            Some(code) => (500..600).contains(&code),
        }
    }

    /// 第 `attempt` 次尝试失败后该等多久（指数退避）。
    pub fn delay_ms(&self, attempt: u32) -> u64 {
        let exp = attempt.saturating_sub(1).min(6);
        self.base_delay_ms.saturating_mul(1u64 << exp)
    }
}

/// Cookie 的结构化快照（`expires` 为 Unix 秒，None 表示会话 Cookie）。
#[derive(Debug, Clone, Default, serde::Serialize, serde::Deserialize, PartialEq, Eq)]
pub struct CookieSnapshot {
    pub name: String,
    pub value: String,
    #[serde(default)]
    pub domain: String,
    #[serde(default)]
    pub path: String,
    #[serde(default)]
    pub secure: bool,
    #[serde(default)]
    pub expires: Option<i64>,
    /// 为 true 时 domain 是有效来源主机，原始 Cookie 不含 Domain 属性。
    #[serde(default)]
    pub host_only: bool,
}

#[cfg(test)]
mod refresh_cookie_snapshot_tests {
    use super::*;

    fn client() -> Client {
        Client::build("fixture-UA", None, RetryPolicy::default()).unwrap()
    }

    fn snapshot(client: &Client) -> Vec<CookieSnapshot> {
        client.cookie_snapshot(&["auth.openai.com", "chatgpt.com", "sentinel.openai.com"])
    }

    #[test]
    fn snapshot_keeps_host_only_authentication_cookie_origin() {
        let client = client();
        client.jar.add(
            "auth-session=fixture-auth; Secure; HttpOnly; Path=/",
            "https://auth.openai.com/api/accounts/password/verify",
        );
        assert!(client
            .cookie_header_for("https://auth.openai.com/api/accounts/authorize")
            .contains("auth-session=fixture-auth"));

        let cookies = snapshot(&client);
        let cookie = cookies
            .iter()
            .find(|cookie| cookie.name == "auth-session")
            .unwrap();
        assert_eq!(cookie.domain, "auth.openai.com");
        assert_eq!(cookie.path, "/");
        assert!(cookie.secure);
        assert_eq!(serde_json::to_value(cookie).unwrap()["host_only"], true);
    }

    #[test]
    fn snapshot_isolates_same_name_values_and_effective_paths() {
        let client = client();
        for (raw, origin) in [
            (
                "session=shared; Secure; Path=/",
                "https://auth.openai.com/login",
            ),
            (
                "session=shared; Secure; Path=/",
                "https://chatgpt.com/login",
            ),
            (
                "session=auth-api; Secure; Path=/api/accounts",
                "https://auth.openai.com/api/accounts/password/verify",
            ),
            (
                "default-path=fixture; Secure",
                "https://auth.openai.com/api/accounts/password/verify",
            ),
        ] {
            client.jar.add(raw, origin);
        }
        let cookies = snapshot(&client);
        let mut scopes = cookies
            .iter()
            .map(|cookie| {
                (
                    cookie.domain.as_str(),
                    cookie.name.as_str(),
                    cookie.path.as_str(),
                    cookie.value.as_str(),
                )
            })
            .collect::<Vec<_>>();
        scopes.sort_unstable();
        assert_eq!(
            scopes,
            vec![
                (
                    "auth.openai.com",
                    "default-path",
                    "/api/accounts/password",
                    "fixture"
                ),
                ("auth.openai.com", "session", "/", "shared"),
                ("auth.openai.com", "session", "/api/accounts", "auth-api"),
                ("chatgpt.com", "session", "/", "shared"),
            ]
        );
    }

    #[test]
    fn snapshot_keeps_domain_scope_distinct_and_omits_unknown_host_only_origins() {
        let client = client();
        client.jar.add(
            "session=shared; Secure; Path=/",
            "https://auth.openai.com/login",
        );
        client.jar.add(
            "session=shared; Domain=auth.openai.com; Secure; Path=/",
            "https://auth.openai.com/login",
        );
        client.jar.add(
            "foreign=fixture; Secure; Path=/",
            "https://example.test/login",
        );
        client.jar.add(
            "expired=fixture; Secure; Path=/; Max-Age=0",
            "https://auth.openai.com/login",
        );

        let cookies = snapshot(&client);
        assert_eq!(
            cookies
                .iter()
                .filter(|cookie| cookie.name == "session")
                .count(),
            2
        );
        assert!(!cookies
            .iter()
            .any(|cookie| matches!(cookie.name.as_str(), "foreign" | "expired")));
        let mut flags = cookies
            .iter()
            .map(|cookie| {
                serde_json::to_value(cookie).unwrap()["host_only"]
                    .as_bool()
                    .unwrap()
            })
            .collect::<Vec<_>>();
        flags.sort_unstable();
        assert_eq!(flags, vec![false, true]);
    }

    #[test]
    fn refresh_import_preserves_host_scope_without_changing_legacy_domain_import() {
        let client = client();
        client
            .add_refresh_cookie(
                "session",
                "auth-only",
                "auth.openai.com",
                "/api/accounts",
                true,
                true,
                None,
            )
            .unwrap();
        client
            .add_refresh_cookie("session", "chat-only", "chatgpt.com", "/", true, true, None)
            .unwrap();
        client
            .add_refresh_cookie(
                "legacy",
                "domain",
                "auth.openai.com",
                "/api/accounts",
                true,
                false,
                None,
            )
            .unwrap();

        let auth = client.cookie_header_for("https://auth.openai.com/api/accounts/authorize");
        assert!(auth.contains("session=auth-only"));
        assert!(auth.contains("legacy=domain"));
        assert!(!auth.contains("chat-only"));
        let child =
            client.cookie_header_for("https://child.auth.openai.com/api/accounts/authorize");
        assert!(!child.contains("session=auth-only"));
        assert!(child.contains("legacy=domain"));
        assert!(!client
            .cookie_header_for("https://auth.openai.com/other")
            .contains("auth-only"));
        assert!(!client
            .cookie_header_for("http://auth.openai.com/api/accounts/authorize")
            .contains("auth-only"));
        assert!(!client
            .cookie_header_for("https://chatgpt.com/")
            .contains("auth-only"));

        let cookies = snapshot(&client);
        assert_eq!(cookies.iter().filter(|cookie| cookie.host_only).count(), 2);
        assert_eq!(cookies.iter().filter(|cookie| !cookie.host_only).count(), 1);
    }

    #[test]
    fn refresh_import_keeps_absolute_expiry_from_the_exported_cookie() {
        for host_only in [false, true] {
            let source = client();
            let domain = if host_only {
                ""
            } else {
                "; Domain=auth.openai.com"
            };
            source.jar.add(
                format!("persistent=fixture; Path=/; Secure; Expires=Fri, 01 Jan 2100 00:00:00 GMT{domain}"),
                "https://auth.openai.com/login",
            );
            let seed = snapshot(&source).pop().unwrap();
            assert_eq!(seed.expires, Some(4_102_444_800));
            let target = client();
            target
                .add_refresh_cookie(
                    &seed.name,
                    &seed.value,
                    &seed.domain,
                    &seed.path,
                    seed.secure,
                    seed.host_only,
                    seed.expires,
                )
                .unwrap();
            let restored = snapshot(&target).pop().unwrap();
            assert_eq!(
                restored.expires, seed.expires,
                "刷新不能把持久 Cookie 改成无限期会话 Cookie"
            );
        }
    }

    #[test]
    fn refresh_import_does_not_revive_expired_cookies() {
        for host_only in [false, true] {
            let client = client();
            client
                .add_refresh_cookie(
                    "expired",
                    "fixture",
                    "auth.openai.com",
                    "/",
                    true,
                    host_only,
                    Some(1),
                )
                .unwrap();
            assert!(!client
                .cookie_header_for("https://auth.openai.com/")
                .contains("expired="));
            assert!(snapshot(&client).is_empty());
        }
    }
}

/// 响应：与传输库解耦，方便上层/测试断言。
#[derive(Clone, Default)]
pub struct HttpResponse {
    pub status: u16,
    pub headers: Vec<(String, String)>,
    pub body: String,
}

impl std::fmt::Debug for HttpResponse {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("HttpResponse")
            .field("status", &self.status)
            .field("body_bytes", &self.body.len())
            .finish_non_exhaustive()
    }
}

impl HttpResponse {
    pub fn is_success(&self) -> bool {
        (200..300).contains(&self.status)
    }

    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers
            .iter()
            .find(|(n, _)| n.eq_ignore_ascii_case(name))
            .map(|(_, v)| v.as_str())
    }

    pub fn json<T: DeserializeOwned>(&self) -> Result<T> {
        // serde 的类型错误也可能回显原值，仅记录位置和错误分类。
        serde_json::from_str(&self.body).map_err(|err| {
            anyhow::anyhow!(
                "响应 JSON 解析失败（status={}，位置={}:{}，类型={:?}）",
                self.status,
                err.line(),
                err.column(),
                err.classify()
            )
        })
    }
}

/// 便捷：拿响应正文。
pub fn body_string(resp: &HttpResponse) -> &str {
    &resp.body
}

/// 把 `host:port` 补成 `http://host:port`；非法输入报错。
///
/// 用 `wreq::Uri`（http crate 的 Uri）做校验：它认任意 scheme
/// （`http` / `https` / `socks5` / `socks5h` …）和 `user:pass@` 形式的 userinfo。
pub fn normalize_proxy_url(raw: &str) -> Result<String> {
    let raw = raw.trim();
    if raw.is_empty() {
        bail!("代理地址为空");
    }
    let with_scheme = if raw.contains("://") {
        raw.to_string()
    } else {
        format!("http://{raw}")
    };
    let uri: wreq::Uri = with_scheme.parse().context("代理地址不是合法 URL")?;
    let host = uri.host().unwrap_or_default();
    if host.is_empty() {
        bail!("代理地址缺少 host/port");
    }
    Ok(with_scheme)
}

/// 代理清单的环境变量名（每行 `host:port:user:pass`）。
pub const ENV_PROXY_FILE: &str = "SENTINEL_PROXY_FILE";

/// 代理清单：每行 `host:port:user:pass`，按账号下标轮换。
///
/// 规范化后落成 `http://user:pass@host:port`（`user`/`pass` 里的特殊字符做
/// percent-encode），第 N 个账号用第 `N % len` 行 —— 纯函数式的取模，
/// 所以天然并发安全（不维护"下一个是谁"的可变状态）。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ProxyPool {
    entries: Vec<String>,
    path: std::path::PathBuf,
}

impl ProxyPool {
    /// 读文件并逐行规范化；一个有效行都没有就报错（静默直连是最坏的失败模式）。
    pub fn load(path: impl AsRef<std::path::Path>) -> Result<Self> {
        let path = path.as_ref().to_path_buf();
        let text = std::fs::read_to_string(&path)
            .with_context(|| format!("读取代理清单失败: {}", path.display()))?;
        let mut entries = Vec::new();
        for (i, line) in text.lines().enumerate() {
            match Self::parse_line(line)
                .with_context(|| format!("代理清单第 {} 行格式不对", i + 1))?
            {
                Some(url) => entries.push(url),
                None => continue, // 空行 / 注释
            }
        }
        if entries.is_empty() {
            bail!(
                "代理清单里没有任何有效行: {}（每行 host:port:user:pass）",
                path.display()
            );
        }
        debug!(
            "[http] 代理清单就绪：{} 条（{}）",
            entries.len(),
            path.display()
        );
        Ok(Self { entries, path })
    }

    /// 从可注入读取器解析 `SENTINEL_PROXY_FILE`；未设置返回 `Ok(None)`。
    pub fn from_lookup<F>(lookup: &F) -> Result<Option<Self>>
    where
        F: Fn(&str) -> Option<String> + ?Sized,
    {
        let raw = lookup(ENV_PROXY_FILE)
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty());
        match raw {
            Some(path) => Ok(Some(Self::load(path)?)),
            None => Ok(None),
        }
    }

    /// 解析一行：`host:port` 或 `host:port:user:pass`（也接受带 scheme 的完整 URL）。
    ///
    /// 空行 / `#` 注释行返回 `Ok(None)`。
    pub fn parse_line(line: &str) -> Result<Option<String>> {
        let trimmed = line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') {
            return Ok(None);
        }
        if trimmed.contains("://") {
            return normalize_proxy_url(trimmed).map(Some);
        }
        let mut parts = trimmed.splitn(4, ':');
        let host = parts.next().unwrap_or("").trim();
        let port = parts.next().unwrap_or("").trim();
        let user = parts.next().map(str::trim);
        let pass = parts.next().map(str::trim);
        if host.is_empty() || port.is_empty() {
            bail!("需要 host:port 前缀");
        }
        if port.parse::<u16>().is_err() {
            bail!("端口不是合法数字");
        }
        let url = match (user, pass) {
            (Some(user), pass) if !user.is_empty() => {
                let pass = pass.unwrap_or("");
                format!(
                    "http://{}:{}@{host}:{port}",
                    encode_userinfo(user),
                    encode_userinfo(pass)
                )
            }
            _ => format!("http://{host}:{port}"),
        };
        normalize_proxy_url(&url).map(Some)
    }

    pub fn len(&self) -> usize {
        self.entries.len()
    }

    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }

    pub fn path(&self) -> &std::path::Path {
        &self.path
    }

    /// 第 `index` 个账号用第 `index % len` 条代理（并发安全：只读 + 取模）。
    pub fn pick(&self, index: usize) -> Option<&str> {
        if self.entries.is_empty() {
            return None;
        }
        Some(self.entries[index % self.entries.len()].as_str())
    }

    /// 全部条目（日志/计划用，调用方负责脱敏）。
    pub fn entries(&self) -> &[String] {
        &self.entries
    }
}

/// userinfo 的 percent-encode：只保留 unreserved 字符，其余按 `%XX` 编码。
fn encode_userinfo(raw: &str) -> String {
    let mut out = String::with_capacity(raw.len());
    for byte in raw.bytes() {
        match byte {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'.' | b'_' | b'~' => {
                out.push(byte as char)
            }
            _ => out.push_str(&format!("%{byte:02X}")),
        }
    }
    out
}

/// 把 `TURB_WREQ_EMULATION` 的字符串映射成 [`Profile`]。
///
/// 接受 `Chrome146` / `chrome_146` / `chrome-146` 这类写法（大小写与分隔符不敏感），
/// 也接受其它 profile（`Firefox148`、`Edge148`、`Safari26`… 取决于 wreq-util 版本）。
/// 未知名字返回 `None`，由调用方决定回退。
pub fn parse_emulation(raw: &str) -> Option<Profile> {
    let want = normalize_emulation_key(raw);
    if want.is_empty() {
        return None;
    }
    Profile::VARIANTS
        .iter()
        .copied()
        .find(|candidate| normalize_emulation_key(&format!("{candidate:?}")) == want)
}

fn normalize_emulation_key(raw: &str) -> String {
    raw.chars()
        .filter(|c| c.is_ascii_alphanumeric())
        .collect::<String>()
        .to_ascii_lowercase()
}

/// 解析 emulation：环境变量优先，缺省 [`DEFAULT_EMULATION`]。
pub fn emulation_from_env() -> Profile {
    let raw = std::env::var(EMULATION_ENV).unwrap_or_default();
    if raw.trim().is_empty() {
        return DEFAULT_EMULATION;
    }
    match parse_emulation(&raw) {
        Some(emulation) => emulation,
        None => {
            warn!(
                "[http] {EMULATION_ENV}={raw:?} 不认识，回退 {:?}",
                DEFAULT_EMULATION
            );
            DEFAULT_EMULATION
        }
    }
}

/// wreq 包装：Chrome emulation（TLS/HTTP2 指纹）+ cookie jar + 代理 + 重试。
pub struct Client {
    inner: wreq::Client,
    jar: Arc<Jar>,
    pub policy: RetryPolicy,
    pub proxy: Option<String>,
    pub user_agent: String,
    /// 实际生效的 TLS/HTTP2 emulation（`TURB_WREQ_EMULATION` 可覆盖）。
    pub emulation: Profile,
    default_device_headers: HeaderMap,
    device_observations: Mutex<Vec<JsonValue>>,
    single_attempt_inner: wreq::Client,
    pinned_device_id: Option<String>,
}

impl Client {
    /// 初始 Cookie 安装完成后才启用；普通刷新与注册保持默认关闭。
    pub fn pin_device_id(&mut self, device_id: &str) {
        self.pinned_device_id = Some(device_id.to_string());
    }

    fn check_device_id(&self, url: &str) -> Result<()> {
        let Some(expected) = self.pinned_device_id.as_deref() else {
            return Ok(());
        };
        // 当前路径包括同名多路径 Cookie；基址保证两认证站点的设备没有被删除或替换。
        for target in ["https://chatgpt.com/", "https://auth.openai.com/", url] {
            let header = self.cookie_header_for(target);
            let mut found = false;
            for pair in header.split(';') {
                if let Some((name, value)) = pair.trim().split_once('=') {
                    if name.eq_ignore_ascii_case("oai-did") {
                        if value != expected {
                            return Err(StrictDeviceIdChanged.into());
                        }
                        found = true;
                    }
                }
            }
            if !found {
                return Err(StrictDeviceIdChanged.into());
            }
        }
        Ok(())
    }

    /// 严格设备路径不读取环境档位，也不在不支持时回落到其它 Chrome。
    pub fn build_strict(
        user_agent: &str,
        proxy: Option<&str>,
        policy: RetryPolicy,
        emulation_name: &str,
    ) -> Result<Self> {
        if !matches!(
            emulation_name,
            "Chrome140" | "Chrome145" | "Chrome146" | "Chrome149"
        ) {
            bail!("strict_replay_unsupported_emulation: {emulation_name}");
        }
        let emulation = parse_emulation(emulation_name)
            .with_context(|| format!("strict_replay_unsupported_emulation: {emulation_name}"))?;
        Self::build_with_emulation(user_agent, proxy, policy, Some(emulation))
    }

    /// 只构造，不发请求 —— 可以在离线环境调用。
    ///
    /// emulation 取 `TURB_WREQ_EMULATION` 或默认 [`DEFAULT_EMULATION`]；要按设备指纹
    /// 切档位用 [`Client::build_with_emulation`]。
    pub fn build(user_agent: &str, proxy: Option<&str>, policy: RetryPolicy) -> Result<Self> {
        Self::build_with_emulation(user_agent, proxy, policy, None)
    }

    /// 指定 emulation 的构造入口（`None` = 走环境变量 / 默认档）。
    ///
    /// 设备指纹路径用这个把 TLS/HTTP2 档位和 UA 的 Chrome 版本对齐
    /// （UA 说 145、握手按 149 就是一眼假的组合）。
    pub fn build_with_emulation(
        user_agent: &str,
        proxy: Option<&str>,
        policy: RetryPolicy,
        emulation: Option<Profile>,
    ) -> Result<Self> {
        Self::build_with_timeout(user_agent, proxy, policy, emulation, DEFAULT_TIMEOUT_SECS)
    }

    /// 指定超时的构造入口：出口国家探测用它（Python 侧 `timeout=10`，比注册链的
    /// 30s 短，免得一个坏代理把启动卡半分钟）。
    pub fn build_with_timeout(
        user_agent: &str,
        proxy: Option<&str>,
        policy: RetryPolicy,
        emulation: Option<Profile>,
        timeout_secs: u64,
    ) -> Result<Self> {
        let timeout_secs = timeout_secs.max(1);
        let jar = Arc::new(Jar::default());
        let emulation = emulation.unwrap_or_else(emulation_from_env);
        let emulation_config = wreq::IntoEmulation::into_emulation(emulation);
        let default_device_headers = emulation_config.headers.clone();

        let build_transport = |single_attempt: bool| -> Result<wreq::Client> {
            let mut builder = wreq::Client::builder()
                // Chrome TLS(JA3/JA4) + HTTP/2 (SETTINGS/窗口/伪头顺序) + 默认头。
                // 注意：emulation 必须在 http1/http2/tls 细调之前设置（会覆盖）。
                .emulation(emulation_config.clone())
                .cookie_provider(jar.clone())
                .timeout(Duration::from_secs(timeout_secs))
                // 手动跟随重定向，注册链需要看 302 的 Location。
                .redirect(wreq::redirect::Policy::none());

            // 上层显式给的 UA 覆盖 profile 自带的那条（`SENTINEL_USER_AGENT` 仍然生效），
            // 其余 profile 头（sec-ch-ua / accept / accept-language …）保持不变。
            if !user_agent.trim().is_empty() {
                builder = builder.user_agent(user_agent);
            }

            if let Some(raw) = proxy {
                if !raw.trim().is_empty() {
                    let url = normalize_proxy_url(raw)?;
                    let proxy = wreq::Proxy::all(url.as_str())
                        .map_err(wreq::Error::without_uri)
                        .context("代理初始化失败")?;
                    builder = builder.proxy(proxy);
                }
            }

            if single_attempt {
                builder = builder.retry(wreq::retry::Policy::never());
            }
            builder.build().context("构建 wreq HTTP client 失败")
        };
        let single_attempt_inner = build_transport(true)?;
        let inner = build_transport(false)?;
        debug!(
            "[http] client 就绪：emulation={emulation:?} proxy={} timeout={timeout_secs}s",
            proxy.is_some_and(|value| !value.trim().is_empty())
        );
        Ok(Self {
            inner,
            jar,
            policy,
            proxy: proxy.map(str::to_string),
            user_agent: user_agent.to_string(),
            emulation,
            default_device_headers,
            device_observations: Mutex::new(Vec::new()),
            single_attempt_inner,
            pinned_device_id: None,
        })
    }

    /// 注入一条会话 Cookie（刷新 AT 的可选快路径使用）。
    ///
    /// 入参与私有会话缓存一致：name/value/domain/path/secure。`expires` 为空表示
    /// 会话 Cookie；过期的 Cookie 由调用方在传入前过滤。
    pub fn add_cookie(
        &self,
        name: &str,
        value: &str,
        domain: &str,
        path: &str,
        secure: bool,
    ) -> Result<()> {
        let name = name.trim();
        let domain = domain.trim();
        if name.is_empty() || domain.is_empty() {
            bail!("cookie 缺少 name/domain");
        }
        let host = domain.trim_start_matches('.');
        let path = if path.trim().is_empty() {
            "/"
        } else {
            path.trim()
        };
        let mut raw = format!("{name}={value}; Domain={domain}; Path={path}");
        if secure {
            raw.push_str("; Secure");
        }
        let url = format!("https://{host}/");
        self.jar.add(raw, url);
        Ok(())
    }

    /// 刷新缓存显式保存 host-only 作用域；旧缓存仍沿用原 Domain 导入行为。
    pub fn add_refresh_cookie(
        &self,
        name: &str,
        value: &str,
        domain: &str,
        path: &str,
        secure: bool,
        host_only: bool,
        expires: Option<i64>,
    ) -> Result<()> {
        if !host_only && expires.is_none() {
            return self.add_cookie(name, value, domain, path, secure);
        }
        let name = name.trim();
        let host = domain.trim().trim_start_matches('.');
        if name.is_empty() || host.is_empty() {
            bail!("刷新 Cookie 缺少 name/domain");
        }
        let path = if path.trim().is_empty() {
            "/"
        } else {
            path.trim()
        };
        let mut raw = cookie::Cookie::build((name, value))
            .path(path)
            .secure(secure);
        if !host_only {
            raw = raw.domain(domain.trim());
        }
        if let Some(expires) = expires {
            let when = cookie::time::OffsetDateTime::from_unix_timestamp(expires)
                .context("刷新 Cookie 过期时间无效")?;
            if when <= cookie::time::OffsetDateTime::now_utc() {
                return Ok(());
            }
            raw = raw.expires(when);
        }
        self.jar.add(raw.build(), format!("https://{host}/"));
        Ok(())
    }

    /// 刷新成功后交回 Python 加密落库的 Cookie 快照。
    ///
    /// host-only Cookie 在 `get_all` 中没有 Domain，必须用真实 URL 匹配找回
    /// 受信来源；不能把空域当成失效，也不能统一猜成认证域。
    pub fn cookie_snapshot(&self, trusted_hosts: &[&str]) -> Vec<CookieSnapshot> {
        let mut cookies = Vec::new();
        let mut seen = std::collections::HashSet::new();
        for item in self.jar.get_all() {
            let scopes = if let Some(domain) = item.domain() {
                vec![(domain.to_string(), false)]
            } else {
                let raw = item.to_string();
                trusted_hosts
                    .iter()
                    .filter_map(|host| {
                        let url = format!("https://{host}{}", item.path().unwrap_or("/"));
                        let matched = self.jar.matches(url.as_str()).any(|candidate| {
                            candidate.domain().is_none() && candidate.to_string() == raw
                        });
                        matched.then(|| ((*host).to_string(), true))
                    })
                    .collect()
            };
            for (domain, host_only) in scopes {
                // 两个来源可有完全相同的 Cookie；同一来源的 host-only 和 Domain
                // 条目也可共存，因此来源域和 scope 都必须进入去重键。
                if !seen.insert((
                    domain.clone(),
                    item.name().to_string(),
                    item.path().unwrap_or("/").to_string(),
                    host_only,
                )) {
                    continue;
                }
                cookies.push(CookieSnapshot {
                    name: item.name().to_string(),
                    value: item.value().to_string(),
                    domain,
                    path: item.path().unwrap_or("/").to_string(),
                    secure: item.secure(),
                    expires: item.expires().and_then(|when| {
                        when.duration_since(std::time::UNIX_EPOCH)
                            .ok()
                            .map(|value| value.as_secs() as i64)
                    }),
                    host_only,
                });
            }
        }
        cookies
    }

    /// 当前 jar 里对 `url` 的 Cookie 头（落库/调试用）。
    ///
    /// wreq 的 [`Jar`] 不再提供 `cookies(&url)`，改走 [`CookieStore::cookies`]：
    /// 按 HTTP/1.1 规则序列化成单条 `Cookie` 头（`a=1; b=2`），与 reqwest 时代一致。
    pub fn cookie_header_for(&self, url: &str) -> String {
        let Ok(uri) = url.parse::<wreq::Uri>() else {
            return String::new();
        };
        match self.jar.cookies(&uri, wreq::Version::HTTP_11) {
            Cookies::Compressed(value) => value.to_str().unwrap_or_default().to_string(),
            Cookies::Uncompressed(values) => values
                .iter()
                .filter_map(|v| v.to_str().ok())
                .collect::<Vec<_>>()
                .join("; "),
            _ => String::new(),
        }
    }

    /// 发送请求（带重试）。5xx / 429 / 传输错误按 [`RetryPolicy`] 重试。
    pub async fn execute(&self, spec: &RequestSpec) -> Result<HttpResponse> {
        let mut attempt = 0u32;
        loop {
            attempt += 1;
            let result = self.send_once(spec).await;
            if result.as_ref().err().is_some_and(is_device_id_changed) {
                return result;
            }

            let (retryable, status) = match &result {
                Ok(resp) => (
                    !resp.is_success() && self.policy.should_retry(attempt, Some(resp.status)),
                    Some(resp.status),
                ),
                Err(_) => (self.policy.should_retry(attempt, None), None),
            };

            if !retryable {
                return result;
            }

            let delay = self.policy.delay_ms(attempt);
            match status {
                Some(code) => warn!(
                    "[http] {} 返回 {}（第 {}/{} 次），{}ms 后重试",
                    spec.label, code, attempt, self.policy.max_attempts, delay
                ),
                None => warn!(
                    "[http] {} 传输失败（第 {}/{} 次），{}ms 后重试",
                    spec.label, attempt, self.policy.max_attempts, delay
                ),
            }
            tokio::time::sleep(Duration::from_millis(delay)).await;
        }
    }

    /// 最终凭据变更请求只能发送一次；传输未知状态交给上层恢复协议处理。
    pub async fn execute_once(&self, spec: &RequestSpec) -> Result<HttpResponse> {
        self.send_once_with(spec, &self.single_attempt_inner).await
    }

    /// 单次发送并附加独立超时（用于可选预热等非关键链路，避免慢代理拖慢注册主流程）。
    pub async fn execute_once_with_timeout(
        &self,
        spec: &RequestSpec,
        timeout: Duration,
    ) -> Result<HttpResponse> {
        tokio::time::timeout(
            timeout,
            self.send_once_with(spec, &self.single_attempt_inner),
        )
        .await
        .map_err(|_| {
            anyhow::anyhow!(
                "请求超时（{}ms）: {} ({})",
                timeout.as_millis(),
                spec.method,
                spec.label
            )
        })?
    }

    /// 这里只报告本进程发送边界的设备头，不承诺代理之后的线上头或握手一致。
    pub fn observations(&self) -> JsonValue {
        let observations = self
            .device_observations
            .lock()
            .unwrap_or_else(|e| e.into_inner());
        serde_json::json!({
            "scope": "transport_dispatch_effective_device_headers",
            "observation_scope": "execute_boundary_effective_device_headers",
            "observation_status": if observations.is_empty() { "unobserved" } else { "observed" },
            "wire_verified": false,
            "native_defaults_not_observed": false,
            "requests": *observations,
        })
    }

    fn record_device_headers(&self, spec: &RequestSpec, explicit: &HeaderMap) {
        // 默认头和请求头按 wreq 的同名覆盖规则合并，只保留白名单设备字段。
        let mut effective = self.default_device_headers.clone();
        for (name, value) in explicit {
            effective.insert(name.clone(), value.clone());
        }
        let mut values = serde_json::Map::new();
        for name in [
            "user-agent",
            "accept-language",
            "sec-ch-ua",
            "sec-ch-ua-mobile",
            "sec-ch-ua-platform",
            "sec-ch-ua-platform-version",
            "sec-ch-ua-full-version-list",
            "sec-ch-ua-arch",
            "sec-ch-ua-bitness",
            "sec-ch-ua-model",
            "sec-ch-ua-full-version",
        ] {
            let value = match effective.get(name) {
                Some(value) => {
                    let value = value.to_str().unwrap_or_default();
                    serde_json::json!({"state": if value.is_empty() { "sent_empty" } else { "sent_value" }, "value": value})
                }
                None => serde_json::json!({"state": "not_sent"}),
            };
            values.insert(name.to_string(), value);
        }
        // URL 只保留站点；路径、查询和标签可能包含邮箱或授权资料。
        let site = spec
            .url
            .parse::<wreq::Uri>()
            .ok()
            .and_then(|uri| uri.host().map(str::to_string));
        let mut observations = self
            .device_observations
            .lock()
            .unwrap_or_else(|e| e.into_inner());
        observations.push(serde_json::json!({
            "site": site,
            "scope": "transport_dispatch_effective_device_headers",
            "observed_at": crate::device::capture_time(),
            "request_category": spec.label,
            "method": format!("{}", spec.method),
            "emulation": format!("{:?}", self.emulation),
            "headers": values,
        }));
    }

    async fn send_once(&self, spec: &RequestSpec) -> Result<HttpResponse> {
        // 严格路径由外层执行原有重试预算，每个响应都必须先过设备围栏。
        let transport = if self.pinned_device_id.is_some() {
            &self.single_attempt_inner
        } else {
            &self.inner
        };
        self.send_once_with(spec, transport).await
    }

    async fn send_once_with(
        &self,
        spec: &RequestSpec,
        transport: &wreq::Client,
    ) -> Result<HttpResponse> {
        self.check_device_id(&spec.url)?;
        let mut headers = HeaderMap::new();
        for (name, value) in &spec.headers {
            let name = HeaderName::from_bytes(name.as_bytes())
                .with_context(|| format!("非法 header 名: {name}"))?;
            let value = HeaderValue::from_str(value).context("非法 header 值")?;
            headers.insert(name, value);
        }
        if spec
            .headers
            .iter()
            .all(|(n, _)| !n.eq_ignore_ascii_case("user-agent"))
        {
            headers.insert(
                USER_AGENT,
                HeaderValue::from_str(&self.user_agent).context("UA 非法")?,
            );
        }
        if spec.body.is_some()
            && spec
                .headers
                .iter()
                .all(|(n, _)| !n.eq_ignore_ascii_case("content-type"))
        {
            headers.insert(CONTENT_TYPE, HeaderValue::from_static("application/json"));
        }
        if let Some(raw) = &spec.raw_body {
            if spec
                .headers
                .iter()
                .all(|(n, _)| !n.eq_ignore_ascii_case("content-type"))
            {
                headers.insert(
                    CONTENT_TYPE,
                    HeaderValue::from_str(raw.content_type)
                        .context("raw body content-type 非法")?,
                );
            }
        }

        self.record_device_headers(spec, &headers);
        debug!("[http] {} ({})", spec.method, spec.label);
        let mut request = transport
            .request(spec.method.to_wreq(), spec.url.as_str())
            .headers(headers);
        if let Some(raw) = &spec.raw_body {
            request = request.body(raw.text.clone());
        } else if let Some(body) = &spec.body {
            request = request.body(body.to_string());
        }

        let resp = request
            .send()
            .await
            .map_err(wreq::Error::without_uri)
            .with_context(|| format!("请求失败: {} ({})", spec.method, spec.label))?;
        // wreq 在返回响应前同步完成 Set-Cookie 入 jar；这里读取已经生效的 Cookie。
        self.check_device_id(&spec.url)?;
        let status = resp.status().as_u16();
        let headers = resp
            .headers()
            .iter()
            .map(|(k, v)| {
                (
                    k.as_str().to_string(),
                    v.to_str().unwrap_or_default().to_string(),
                )
            })
            .collect::<Vec<_>>();
        let body = resp
            .text()
            .await
            .map_err(wreq::Error::without_uri)
            .context("读取响应正文失败")?;
        // 正文和头中可能包含密钥及会话凭据，调试日志也只保留传输摘要。
        debug!(
            "[http] <- {} {} ({}) bytes={}",
            status,
            spec.method,
            spec.label,
            body.len()
        );
        Ok(HttpResponse {
            status,
            headers,
            body,
        })
    }
}
