use super::*;
use crate::fingerprint::{DeviceFingerprint, COUNTRY_PROFILES};

fn header_val<'a>(headers: &'a [(String, String)], name: &str) -> Option<&'a str> {
    headers
        .iter()
        .find(|(k, _)| k.eq_ignore_ascii_case(name))
        .map(|(_, v)| v.as_str())
}

#[test]
fn observe_document_extracts_attrs_and_handles_utf8_boundary() {
    let ctx = ChatgptContext::new();
    assert!(!ctx.observe_document(r#"<div xdata-build="wrong" xdata-seq="999"></div>"#));
    assert_eq!(ctx.client_version(), DEFAULT_OAI_CLIENT_VERSION);
    let pad = "中".repeat(66_666); // 199_998 bytes，触发多字节边界回退
    assert!(!ctx.observe_document(&format!("{pad}<html data-build=\"late\">")));
    assert!(ctx.observe_document("<html data-build='prod-single' data-seq=\"778899\">"));
    assert_eq!(ctx.client_version(), "prod-single");
    assert_eq!(ctx.client_build_number(), "778899");
}

#[test]
fn api_headers_include_oai_context_hints_and_optional_auth() {
    let fp = DeviceFingerprint::generate_for_country(Some("seed-1"), Some("JP"));
    let builder = AuthRequestBuilder::new("ua", "en-US", "dev-1").with_fingerprint(&fp);
    let ctx = ChatgptContext::new();
    let headers = ctx.api_headers(
        &builder,
        CHATGPT_HOME_REFERER,
        Some("Bearer tok-1"),
        Some("acc-1"),
    );
    assert_eq!(header_val(&headers, "oai-device-id"), Some("dev-1"));
    assert_eq!(header_val(&headers, "oai-language"), Some(fp.lang.as_str()));
    assert_eq!(
        header_val(&headers, "oai-session-id"),
        Some(ctx.oai_session_id())
    );
    assert_eq!(header_val(&headers, "authorization"), Some("Bearer tok-1"));
    assert_eq!(header_val(&headers, "chatgpt-account-id"), Some("acc-1"));
    assert!(header_val(&headers, "sec-ch-ua").is_some());
    let h2 = ctx.api_headers(&builder, CHATGPT_HOME_REFERER, Some("tok-2"), None);
    assert_eq!(header_val(&h2, "authorization"), Some("Bearer tok-2"));
    assert!(header_val(&h2, "chatgpt-account-id").is_none());
}

#[test]
fn jwt_and_timezone_helpers_work_for_all_country_profiles() {
    use base64::Engine as _;
    let payload = serde_json::json!({
        "https://api.openai.com/auth": {"chatgpt_account_id": "acct-nested"}
    });
    let seg = base64::engine::general_purpose::URL_SAFE_NO_PAD.encode(payload.to_string());
    assert_eq!(
        jwt_chatgpt_account_id(&format!("Bearer h.{seg}.s")).as_deref(),
        Some("acct-nested")
    );
    assert!(jwt_chatgpt_account_id("invalid-jwt").is_none());
    assert_eq!(js_timezone_offset_min("Asia/Tokyo"), -540);
    assert_eq!(js_timezone_offset_min("America/New_York"), 300);
    assert_eq!(js_timezone_offset_min("UTC"), 0);
    for profile in COUNTRY_PROFILES {
        for &(tz, _) in profile.timezones {
            assert!(crate::token::tz_table(tz).is_some(), "缺少时区表项: {tz}");
        }
    }
}
