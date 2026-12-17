//! 2FA 离线测试使用的本地客户端和零等待设置。
use sentinel_rs::fingerprint::DeviceFingerprint;
use sentinel_rs::flow::auth::AuthRequestBuilder;
use sentinel_rs::flow::chatgpt::ChatgptContext;
use sentinel_rs::flow::http::{Client, RetryPolicy};
use sentinel_rs::flow::twofa_flow::TwofaSetupConfig;

pub(super) fn fixtures() -> (Client, AuthRequestBuilder, ChatgptContext, TwofaSetupConfig) {
    let fp = DeviceFingerprint::generate_for_country(Some("twofa-seed"), Some("JP"));
    let client =
        Client::build_strict(&fp.user_agent, None, RetryPolicy::default(), &fp.emulation).unwrap();
    let builder =
        AuthRequestBuilder::new(&fp.user_agent, &fp.lang_full, "did-2fa-1").with_fingerprint(&fp);
    let ctx = ChatgptContext::new();
    let cfg = TwofaSetupConfig {
        retry_delay_ms: 1,
        window_guard_secs: 0,
        wait_next_window: false,
    };
    (client, builder, ctx, cfg)
}
