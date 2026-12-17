//! 注册后处理的离线回归。子进程隔离协议的全局输入管道和日志配置。
use sentinel_rs::flow::{
    auth::{AuthRequestBuilder, OAuthHandoff},
    chatgpt::ChatgptContext,
    http::{Client, HttpResponse, ProxyPool, RequestSpec, RetryPolicy},
    register_postprocess::run_registration_postprocess,
};
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Read, Write};
use std::process::{Command, Stdio};

#[path = "support/registration_http.rs"]
mod registration_http;

#[tokio::test]
async fn execute_once_does_not_retry_server_failure() {
    let client = Client::build_strict("test", None, RetryPolicy::default(), "Chrome149").unwrap();
    let (base, server) = registration_http::spawn_mock_server(|_, _| (503, String::new()));
    let response = client
        .execute_once(&RequestSpec::post_json(
            "device-test",
            base,
            None,
            Some(json!({"test": true})),
        ))
        .await
        .unwrap();
    let requests = server.finish();
    assert_eq!(response.status, 503);
    assert_eq!(requests.len(), 1);
    assert_eq!(requests[0].method, "POST");
    assert_eq!(requests[0].body, json!({"test": true}).to_string());
}

#[test]
fn response_and_proxy_errors_omit_private_values() {
    let response = HttpResponse {
        status: 400,
        headers: vec![("set-cookie".into(), "private-cookie".into())],
        body: r#""private-response""#.into(),
    };
    let error = response.json::<u64>().unwrap_err();
    let proxy = ProxyPool::parse_line("localhost:invalid:user:private-proxy").unwrap_err();
    let output = format!("{response:?} {error:#} {proxy:#}");
    assert!(output.contains("status=400"));
    assert!(!output.contains("private-"));
}

#[tokio::test]
async fn core_ack_gates_optional_steps_and_final_session() {
    if std::env::var("TEST_REGISTRATION_CHILD").as_deref() != Ok("1") {
        verify_session_events();
        return;
    }
    let client = Client::build("fixture", None, RetryPolicy::default()).unwrap();
    client
        .add_cookie("marker", "initial", "chatgpt.com", "/", true)
        .unwrap();
    let handoff = OAuthHandoff {
        access_token: "fixture-at".into(),
        ..Default::default()
    };
    let result = run_registration_postprocess(
        &client,
        &AuthRequestBuilder::new("fixture", "en", "fixture-device"),
        &ChatgptContext::new(),
        "fixture@example.test",
        &handoff,
        None,
        false,
    )
    .await;
    assert!(result.is_none());
}

fn verify_session_events() {
    for persisted in [false, true] {
        let mut child = Command::new(std::env::current_exe().unwrap())
            .args([
                "--exact",
                "core_ack_gates_optional_steps_and_final_session",
                "--nocapture",
                "--quiet",
            ])
            .env("TEST_REGISTRATION_CHILD", "1")
            .env("SENTINEL_PROTOCOL", "1")
            .env("SENTINEL_REGISTRATION_CHECKPOINTS", "1")
            .env("SENTINEL_CHECKPOINT_ACK_TIMEOUT_SECONDS", "3")
            .env("SENTINEL_ENABLE_BOOTSTRAP", "0")
            .env("SENTINEL_ENABLE_PLAN_CHECK", "0")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let mut events = Vec::new();
        for line in BufReader::new(child.stdout.take().unwrap()).lines() {
            let Ok(event) = serde_json::from_str::<Value>(&line.unwrap()) else {
                continue;
            };
            let kind = event["type"].as_str().unwrap();
            let data = &event["data"];
            if kind == "checkpoint_prepare" {
                assert_eq!(data["kind"], "core");
                let ack = json!({"type":"checkpoint_ack", "data":{
                    "persisted": persisted, "challenge_id": data["challenge_id"]
                }});
                writeln!(child.stdin.as_mut().unwrap(), "{ack}").unwrap();
            }
            if kind == "session" {
                assert_eq!(data["device_id"], "fixture-device");
                assert_eq!(data["cookies"][0]["value"], "initial");
            }
            events.push(kind.to_owned());
        }
        assert!(child.wait().unwrap().success());
        if persisted {
            assert_eq!(
                events,
                ["session", "checkpoint_prepare", "twofa", "session"]
            );
        } else {
            assert_eq!(events, ["session", "checkpoint_prepare"]);
        }
    }
}

#[tokio::test]
async fn diagnostic_transport_logs_exclude_query_and_response() {
    if std::env::var("TEST_HTTP_LOG_CHILD").as_deref() != Ok("1") {
        for level in ["debug", "trace"] {
            verify_transport_logs(level);
        }
        return;
    }
    tracing_subscriber::fmt()
        .with_max_level(
            std::env::var("SENTINEL_LOG")
                .unwrap()
                .parse::<tracing::Level>()
                .unwrap(),
        )
        .init();
    let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let address = listener.local_addr().unwrap();
    let server = std::thread::spawn(move || {
        let (mut stream, _) = listener.accept().unwrap();
        let mut buf = [0; 4096];
        assert!(stream.read(&mut buf).unwrap() > 0);
        let body = r#"{"secret":"private-response"}"#;
        write!(
            stream,
            "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
            body.len()
        )
        .unwrap();
    });
    let client = Client::build("fixture", None, RetryPolicy::default()).unwrap();
    let spec = RequestSpec::get(
        "fixture-http",
        format!("http://{address}/?code=private-query"),
    );
    let response = client.execute_once(&spec).await.unwrap();
    server.join().unwrap();
    assert!(response.body.contains("private-response"));
}

fn verify_transport_logs(level: &str) {
    let output = Command::new(std::env::current_exe().unwrap())
        .args([
            "--exact",
            "diagnostic_transport_logs_exclude_query_and_response",
            "--nocapture",
            "--quiet",
        ])
        .env("TEST_HTTP_LOG_CHILD", "1")
        .env("SENTINEL_LOG", level)
        .env("NO_PROXY", "127.0.0.1")
        .output()
        .unwrap();
    assert!(output.status.success());
    let logs = String::from_utf8([output.stdout, output.stderr].concat()).unwrap();
    assert!(logs.contains("fixture-http"));
    assert!(!logs.contains("private-"));
}
