//! ChatGPT 登录后前端 API 头与文档版本上下文，对齐 Python `BrowserSession`。

use crate::flow::auth::{self, AuthRequestBuilder};
use serde_json::Value as JsonValue;
use std::sync::Mutex;
use tracing::debug;
use uuid::Uuid;

pub const CHATGPT_API_BASE: &str = "https://chatgpt.com/backend-api";
pub const CHATGPT_HOME_REFERER: &str = "https://chatgpt.com/";
pub const DEFAULT_OAI_CLIENT_BUILD_NUMBER: &str = "10762726";
pub const DEFAULT_OAI_CLIENT_VERSION: &str = "prod-d4e40d432de549a66bf9feb61d43c262b258386f";

/// 单个会话在 chatgpt.com 前端共享的 build/session 上下文。
pub struct ChatgptContext {
    oai_session_id: String,
    client_build_number: Mutex<String>,
    client_version: Mutex<String>,
}

impl Default for ChatgptContext {
    fn default() -> Self {
        Self::new()
    }
}

impl ChatgptContext {
    pub fn new() -> Self {
        Self {
            oai_session_id: Uuid::new_v4().to_string(),
            client_build_number: Mutex::new(DEFAULT_OAI_CLIENT_BUILD_NUMBER.to_string()),
            client_version: Mutex::new(DEFAULT_OAI_CLIENT_VERSION.to_string()),
        }
    }

    pub fn oai_session_id(&self) -> &str {
        &self.oai_session_id
    }

    pub fn client_build_number(&self) -> String {
        self.client_build_number
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .clone()
    }

    pub fn client_version(&self) -> String {
        self.client_version
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .clone()
    }

    /// 从 chatgpt.com 页面 HTML 前 200KB 提取 `data-build` 与 `data-seq` 并更新上下文。
    pub fn observe_document(&self, html: &str) -> bool {
        let mut end = html.len().min(200_000);
        while end > 0 && !html.is_char_boundary(end) {
            end -= 1;
        }
        let window = &html[..end];
        let build = extract_html_attr(window, "data-build");
        let seq = extract_html_attr(window, "data-seq");
        let mut updated = false;
        if let Some(value) = build {
            *self
                .client_version
                .lock()
                .unwrap_or_else(|e| e.into_inner()) = value;
            updated = true;
        }
        if let Some(value) = seq {
            *self
                .client_build_number
                .lock()
                .unwrap_or_else(|e| e.into_inner()) = value;
            updated = true;
        }
        if updated {
            debug!(
                "[chatgpt] 已从 HTML 同步前端版本 build={} seq={}",
                self.client_version(),
                self.client_build_number()
            );
        }
        updated
    }

    /// 构造 ChatGPT 前端 API 通用请求头（对齐 `BrowserSession.get_chatgpt_headers`）。
    pub fn api_headers(
        &self,
        builder: &AuthRequestBuilder,
        referer: &str,
        access_token: Option<&str>,
        account_id: Option<&str>,
    ) -> Vec<(String, String)> {
        let mut headers = vec![
            ("accept".into(), "*/*".into()),
            ("content-type".into(), "application/json".into()),
            ("accept-language".into(), builder.accept_language().into()),
            ("accept-encoding".into(), "gzip, deflate, br, zstd".into()),
            ("sec-fetch-site".into(), "same-origin".into()),
            ("sec-fetch-mode".into(), "cors".into()),
            ("sec-fetch-dest".into(), "empty".into()),
            ("referer".into(), referer.into()),
            ("priority".into(), "u=1, i".into()),
        ];
        if let Some(hints) = builder.client_hints() {
            headers.extend(hints.header_pairs());
        }
        headers.push(("oai-client-build-number".into(), self.client_build_number()));
        headers.push(("oai-client-version".into(), self.client_version()));
        headers.push(("oai-device-id".into(), builder.device_id().into()));
        headers.push((
            "oai-language".into(),
            primary_language(builder.accept_language()),
        ));
        headers.push(("oai-session-id".into(), self.oai_session_id.clone()));
        headers.extend(auth::datadog_trace_headers());
        if let Some(at) = access_token.map(str::trim).filter(|s| !s.is_empty()) {
            let value = match at.split_once(' ') {
                Some((scheme, rest))
                    if scheme.eq_ignore_ascii_case("bearer") && !rest.trim().is_empty() =>
                {
                    at.to_string()
                }
                _ => format!("Bearer {at}"),
            };
            headers.push(("authorization".into(), value));
        }
        if let Some(aid) = account_id.map(str::trim).filter(|s| !s.is_empty()) {
            headers.push(("chatgpt-account-id".into(), aid.to_string()));
        }
        headers
    }
}

/// 从 `accept-language` 提取主语言标签（如 `ja-JP,en;q=0.9` → `ja-JP`）。
pub fn primary_language(accept_language: &str) -> String {
    let tag = accept_language
        .split(',')
        .next()
        .unwrap_or("")
        .split(';')
        .next()
        .unwrap_or("")
        .trim();
    if tag.is_empty() {
        "en-US".to_string()
    } else {
        tag.to_string()
    }
}

/// 从 AT JWT payload 提取 `chatgpt_account_id`。
pub fn jwt_chatgpt_account_id(access_token: &str) -> Option<String> {
    let trimmed = access_token.trim();
    let raw = match trimmed.split_once(' ') {
        Some((scheme, rest)) if scheme.eq_ignore_ascii_case("bearer") => rest.trim(),
        _ => trimmed,
    };
    let payload_seg = raw.split('.').nth(1)?;
    let decoded = auth::base64url_decode(payload_seg).ok()?;
    let claims: JsonValue = serde_json::from_slice(&decoded).ok()?;
    let candidates = [
        claims
            .get("https://api.openai.com/auth")
            .and_then(|v| v.get("chatgpt_account_id")),
        claims.get("https://api.openai.com/auth.chatgpt_account_id"),
        claims.get("chatgpt_account_id"),
    ];
    let found = candidates
        .into_iter()
        .flatten()
        .filter_map(JsonValue::as_str)
        .map(str::trim)
        .find(|s| !s.is_empty())
        .map(str::to_string);
    found
}

/// 返回 JS `Date.getTimezoneOffset()` 语义偏移（`UTC - local`，分钟）。
pub fn js_timezone_offset_min(timezone: &str) -> i32 {
    crate::token::tz_table(timezone)
        .map(|tz| -tz.offset)
        .unwrap_or(0)
}

fn is_attr_boundary_char(byte: u8) -> bool {
    byte.is_ascii_alphanumeric() || byte == b'_' || byte == b'-'
}

fn extract_html_attr(html: &str, attr: &str) -> Option<String> {
    let bytes = html.as_bytes();
    let mut offset = 0;
    while let Some(rel) = html[offset..].find(attr) {
        let start = offset + rel;
        let after = start + attr.len();
        offset = after;
        if start > 0 && is_attr_boundary_char(bytes[start - 1]) {
            continue;
        }
        let mut cursor = after;
        while cursor < bytes.len() && bytes[cursor].is_ascii_whitespace() {
            cursor += 1;
        }
        if bytes.get(cursor) != Some(&b'=') {
            continue;
        }
        cursor += 1;
        while cursor < bytes.len() && bytes[cursor].is_ascii_whitespace() {
            cursor += 1;
        }
        let quote = match bytes.get(cursor) {
            Some(q @ (b'"' | b'\'')) => *q,
            _ => continue,
        };
        let val_start = cursor + 1;
        let rest = &html[val_start..];
        let Some(end_rel) = rest.find(|ch| ch == '"' || ch == '\'') else {
            continue;
        };
        if rest.as_bytes()[end_rel] != quote {
            continue;
        }
        let value = rest[..end_rel].trim();
        if !value.is_empty() {
            return Some(value.to_string());
        }
    }
    None
}

#[cfg(test)]
mod tests;
