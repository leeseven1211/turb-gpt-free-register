//! 本地 HTTP 测试服务。运行到调用者结束测试，避免按预期请求数提前停服漏记额外请求。
use std::io::{Read, Write};
use std::net::TcpListener;
use std::sync::mpsc;
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

// 各测试按需断言请求方法、路径、头部或请求体。
#[allow(dead_code)]
pub struct RecordedRequest {
    pub method: String,
    pub target: String,
    pub headers: Vec<(String, String)>,
    pub body: String,
}

fn read_http_request(stream: &mut std::net::TcpStream) -> Option<RecordedRequest> {
    stream
        .set_read_timeout(Some(Duration::from_millis(500)))
        .ok()?;
    let mut buf = Vec::new();
    let mut chunk = [0u8; 4096];
    let header_end = loop {
        if let Some(pos) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
            break pos + 4;
        }
        let n = stream.read(&mut chunk).ok()?;
        if n == 0 {
            return None;
        }
        buf.extend_from_slice(&chunk[..n]);
    };
    let head = String::from_utf8_lossy(&buf[..header_end]).to_string();
    let mut lines = head.split("\r\n");
    let first = lines.next()?;
    let mut parts = first.split_whitespace();
    let method = parts.next()?.to_string();
    let target = parts.next()?.to_string();
    let mut headers = Vec::new();
    let mut content_len = 0usize;
    for line in lines {
        if let Some((k, v)) = line.split_once(':') {
            let key = k.trim().to_ascii_lowercase();
            let val = v.trim().to_string();
            if key == "content-length" {
                content_len = val.parse().unwrap_or(0);
            }
            headers.push((key, val));
        }
    }
    while buf.len() < header_end + content_len {
        let n = stream.read(&mut chunk).ok()?;
        if n == 0 {
            break;
        }
        buf.extend_from_slice(&chunk[..n]);
    }
    let body = String::from_utf8_lossy(&buf[header_end..(header_end + content_len).min(buf.len())])
        .to_string();
    Some(RecordedRequest {
        method,
        target,
        headers,
        body,
    })
}

pub struct Server {
    stop: mpsc::Sender<()>,
    thread: JoinHandle<Vec<RecordedRequest>>,
}

impl Server {
    pub fn finish(self) -> Vec<RecordedRequest> {
        self.stop.send(()).unwrap();
        self.thread.join().unwrap()
    }
}

pub fn spawn_mock_server<F>(responder: F) -> (String, Server)
where
    F: Fn(&RecordedRequest, usize) -> (u16, String) + Send + 'static,
{
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let addr = listener.local_addr().unwrap();
    listener.set_nonblocking(true).unwrap();
    let (stop, done) = mpsc::channel();
    let thread = std::thread::spawn(move || {
        let deadline = Instant::now() + Duration::from_secs(15);
        let mut log = Vec::new();
        while matches!(done.try_recv(), Err(mpsc::TryRecvError::Empty)) {
            assert!(Instant::now() < deadline, "本地模拟服务等待超时");
            match listener.accept() {
                Ok((mut stream, _)) => {
                    stream.set_nonblocking(false).unwrap();
                    if let Some(req) = read_http_request(&mut stream) {
                        let count = log.len() + 1;
                        let (status, body) = responder(&req, count);
                        log.push(req);
                        // 状态码 0 表示服务端收到请求后立即断开，不写入响应。
                        if status == 0 {
                            continue;
                        }
                        let resp = format!(
                            "HTTP/1.1 {status} OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                            body.len()
                        );
                        let _ = stream.write_all(resp.as_bytes());
                    }
                }
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                    std::thread::sleep(Duration::from_millis(2));
                }
                Err(e) => panic!("{e}"),
            }
        }

        log
    });
    (
        format!("http://{addr}/backend-api"),
        Server { stop, thread },
    )
}
