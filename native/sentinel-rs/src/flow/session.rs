//! 独立的 ChatGPT 会话获取与结构化快照（可供注册及后续独立操作复用）。

use crate::flow::{auth, http};
use anyhow::Result;
use serde::Serialize;
use serde_json::{json, Value as JsonValue};

pub const TRUSTED_SESSION_HOSTS: &[&str] = &["chatgpt.com", "auth.openai.com"];

/// `/api/auth/session` 响应及同一客户端中的结构化 Cookie / 设备标识快照。
#[derive(Debug, Clone, Serialize)]
pub struct SessionSnapshot {
    pub status: u16,
    pub access_token: String,
    pub session_token: String,
    pub raw_json: JsonValue,
    pub cookies: Vec<http::CookieSnapshot>,
    pub device_id: String,
}

impl SessionSnapshot {
    pub fn has_access_token(&self) -> bool {
        !self.access_token.is_empty()
    }
}

/// 请求默认 `https://chatgpt.com/api/auth/session` 并返回完整会话快照。
pub async fn fetch_chatgpt_session(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
) -> Result<SessionSnapshot> {
    fetch_chatgpt_session_at(http, builder, auth::EP_CHAT_SESSION).await
}

/// 请求指定 URL（默认测试用）并返回完整会话快照。
pub async fn fetch_chatgpt_session_at(
    http: &http::Client,
    builder: &auth::AuthRequestBuilder,
    url: &str,
) -> Result<SessionSnapshot> {
    let spec = http::RequestSpec::get("auth.chat_session", url)
        .with_headers(builder.chat_session().headers);
    let resp = http.execute(&spec).await?;
    let (access_token, mut session_token, raw_json) = if resp.is_success() {
        let parsed = auth::parse_chat_session(&resp.body)?;
        (parsed.access_token, parsed.session_token, parsed.raw_json)
    } else {
        let body_json = serde_json::from_str::<JsonValue>(&resp.body).unwrap_or_else(|_| json!({}));
        (String::new(), String::new(), body_json)
    };
    if session_token.is_empty() {
        session_token = auth::cookie_value(
            &http.cookie_header_for(auth::CHATGPT_BASE),
            "__Secure-next-auth.session-token",
        )
        .unwrap_or_default();
    }
    Ok(SessionSnapshot {
        status: resp.status,
        access_token,
        session_token,
        raw_json,
        cookies: http.cookie_snapshot(TRUSTED_SESSION_HOSTS),
        device_id: builder.device_id().to_string(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Read, Write};
    use std::net::TcpListener;
    use std::time::Duration;

    #[tokio::test]
    async fn fetch_chatgpt_session_preserves_full_json_cookies_and_fallback_token() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let server = std::thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            stream
                .set_read_timeout(Some(Duration::from_millis(500)))
                .unwrap();
            let mut buf = [0u8; 4096];
            let _ = stream.read(&mut buf);
            let body = r#"{"accessToken":"at-snap","user":{"id":"u-1","email":"a@example.com"},"account":{"id":"acct-1"}}"#;
            let resp = format!(
                "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                body.len()
            );
            stream.write_all(resp.as_bytes()).unwrap();
        });

        let client = http::Client::build("ua-test", None, http::RetryPolicy::default()).unwrap();
        client
            .add_cookie(
                "__Secure-next-auth.session-token",
                "st-from-cookie",
                "chatgpt.com",
                "/",
                true,
            )
            .unwrap();
        let builder = auth::AuthRequestBuilder::new("ua-test", "en-US", "dev-snap-1");
        let snap = fetch_chatgpt_session_at(
            &client,
            &builder,
            &format!("http://{addr}/api/auth/session"),
        )
        .await
        .unwrap();
        server.join().unwrap();

        assert_eq!(snap.status, 200);
        assert!(snap.has_access_token());
        assert_eq!(snap.access_token, "at-snap");
        assert_eq!(snap.session_token, "st-from-cookie");
        assert_eq!(snap.raw_json["account"]["id"], "acct-1");
        assert_eq!(snap.raw_json["user"]["email"], "a@example.com");
        assert_eq!(snap.device_id, "dev-snap-1");
        assert!(snap
            .cookies
            .iter()
            .any(|c| c.name == "__Secure-next-auth.session-token"));
    }
}
