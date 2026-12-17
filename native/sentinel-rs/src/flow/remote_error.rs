//! 只摘取失败响应中可安全展示的简短解释，原文不离开解析边界。
use serde_json::Value;

const MAX_BODY_BYTES: usize = 64 * 1024;

fn safe_sentence(raw: &str) -> Option<String> {
    if raw.chars().count() > 180
        || !raw.chars().all(|c| {
            c.is_ascii_alphanumeric()
                || ('一'..='鿿').contains(&c)
                || " .,!?:'()-，。！？：（）、’".contains(c)
        })
    {
        return None;
    }
    let text = raw.split_ascii_whitespace().collect::<Vec<_>>().join(" ");
    let lower = text.to_ascii_lowercase();
    // 只放行完整的已知短句，不能附加输入值。
    if matches!(
        lower.trim_end_matches(['.', '。']),
        "incorrect password"
            | "invalid password"
            | "invalid email or password"
            | "incorrect email or password"
            | "密码错误"
            | "邮箱或密码错误"
            | "令牌已过期"
    ) {
        return Some(text);
    }
    let normalized = lower.replace('：', ":").replace(" :", ":");
    if text.is_empty()
        || [
            "bearer",
            "cookie",
            "secret",
            "password",
            "passwd",
            "authorization:",
            "proxy",
            "private",
            "api key",
            "token:",
            "token is:",
            "key:",
            "key is ",
            "otp:",
            "passcode:",
            "session:",
            "session-id",
            "sessionid",
            "session id",
            "密钥",
            "密码",
            "令牌",
            "落地判定为已有账号",
            "订单结果待核验",
        ]
        .iter()
        .any(|marker| normalized.contains(marker))
        || text.chars().filter(char::is_ascii_digit).count() >= 4
        || text
            .as_bytes()
            .windows(2)
            .any(|pair| pair[0] == b'.' && pair[1].is_ascii_alphanumeric())
    {
        return None;
    }
    // 拦截无字段名的 TOTP 密钥、不透明标识和短随机串。保留 2FA、MFA 等术语。
    let mut groups = 0;
    for word in text
        .split(|c: char| !c.is_ascii_alphanumeric() && c != '-')
        .filter(|word| !word.is_empty())
    {
        groups = if word.len() == 4 { groups + 1 } else { 0 };
        if word.len() >= 20
            || groups >= 4
            || (groups >= 3 && !word.chars().any(|c| c.is_ascii_lowercase()))
            || (word.len() >= 8 && !word.chars().any(|c| c.is_ascii_lowercase()))
            || (word.len() >= 6 && word.chars().any(|c| c.is_ascii_digit()))
            || (word.len() >= 6 && word.chars().skip(1).any(|c| c.is_ascii_uppercase()))
        {
            return None;
        }
    }
    let bare = text.trim_matches(|c: char| c.is_ascii_punctuation());
    if bare.chars().all(|c| c.is_ascii_alphanumeric() || c == '-')
        && !matches!(
            bare.to_ascii_lowercase().as_str(),
            "expired"
                | "forbidden"
                | "unauthorized"
                | "denied"
                | "invalid"
                | "unavailable"
                | "timeout"
                | "rejected"
                | "blocked"
                | "failed"
                | "conflict"
        )
    {
        return None;
    }
    Some(text)
}

fn extract(value: &Value) -> Option<String> {
    ["message", "detail", "error_description"]
        .into_iter()
        .find_map(|key| {
            let field = value.get(key)?;
            field
                .as_str()
                .or_else(|| field.get("message")?.as_str())
                .and_then(safe_sentence)
        })
}

pub(super) fn detail(body: &str) -> Option<String> {
    if body.len() > MAX_BODY_BYTES {
        return None;
    }
    let value: Value = serde_json::from_str(body).ok()?;
    let error = value.get("error");
    error
        .and_then(extract)
        .or_else(|| extract(&value))
        .or_else(|| error?.as_str().and_then(safe_sentence))
}

pub(super) fn describe(status: u16, body: &str) -> String {
    let mut message = format!("HTTP {status}");
    if let Some(detail) = detail(body) {
        message.push_str("，远端说明=");
        message.push_str(&detail);
    }
    message
}

/// 认证初始化也供其他操作复用。仅注册协议把终态说明拆到失败进度中。
pub(super) fn auth_failure(stage: &str, response: &super::http::HttpResponse) -> String {
    if crate::protocol::enabled()
        && std::env::var("SENTINEL_REGISTRATION_CHECKPOINTS").as_deref() == Ok("1")
    {
        report_failure(stage, response);
        return format!("HTTP {}", response.status);
    }
    describe(response.status, &response.body)
}

/// 远端说明只用于步骤展示，最终错误保持固定格式，避免触发按文本推断的重试条件。
pub(super) fn report_failure(stage: &str, response: &super::http::HttpResponse) {
    let message = describe(response.status, &response.body);
    if crate::protocol::enabled() {
        crate::protocol::progress(stage, "failed", Some(&message));
    } else {
        tracing::warn!("{stage} {message}");
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn extracts_only_structured_explanations() {
        for value in [
            json!({"error":{"message":"Too many requests. Please try again later."}}),
            json!({"detail":{"message":"Too many requests. Please try again later."}}),
            json!({"error":"invalid_request","error_description":"Too many requests. Please try again later."}),
            json!({"error":{"code":"access_denied"},"detail":"Too many requests. Please try again later."}),
        ] {
            assert_eq!(
                describe(429, &value.to_string()),
                "HTTP 429，远端说明=Too many requests. Please try again later."
            );
        }
        assert_eq!(
            detail(r#"{"error":{"detail":"会话已过期，请重新登录。"}} "#).as_deref(),
            Some("会话已过期，请重新登录。")
        );
        assert_eq!(detail("<html>bad gateway</html>"), None);
        assert_eq!(detail("unsupported request"), None);
        for raw in [
            "密码错误。",
            "Incorrect email or password.",
            "Token expired.",
            "Your code does not match.",
        ] {
            assert_eq!(safe_sentence(raw).as_deref(), Some(raw));
        }
    }

    #[test]
    fn rejects_sensitive_and_forged_text() {
        for raw in [
            "otp 123456",
            "验证码 123 456",
            "a@example.test",
            "session_id=thing",
            "Bearer key",
            "cookie: x",
            "token: abc",
            "Token : abcdefghijklmnop",
            "Token：abcdefghijklmnop",
            "Authorization : Basic abcdefghijklmnop",
            "ABCD EFGH IJKL MNOP",
            "abcd efgh ijkl mnop",
            "密码错误：abcdef",
            "Incorrect password abc",
            "https://example.test/",
            "host 127.0.0.1",
            "text\nforged",
            "<script>bad</script>",
            "value ABCDEFGHJKLMNPQR",
            "abcdefghijklmno.",
            "session: abc",
            "OTP: 123456",
            "sensitive aBcDefGh",
            "abc.def.ghi",
            "value abcdefghijklmnopqrstuvwxyz",
            "PRIVATE",
            "otp: 1-2-3-4",
        ] {
            assert_eq!(detail(&json!({"error":{"message":raw}}).to_string()), None);
        }
        assert_eq!(
            detail(&json!({"message":"error ".repeat(31)}).to_string()),
            None
        );
        assert_eq!(
            detail(&json!({"message":"Invalid code", "extra":"x".repeat(65536)}).to_string()),
            None
        );
    }
}
