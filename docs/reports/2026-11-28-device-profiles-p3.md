# 设备画像 P2/P3 技术交付报告（草案）

日期：2026-11-28

状态：代码与本机受控证据已整理，本地版本 `0b89ee49` 已发布，Rust 二进制 SHA256 为 `7bbc1794db6a44499299739c0f89d671005f02393558d8b3d14ef8a093cefd56`。真实账号业务验收仍未完成；本文只记录有证据的任务、快照和导入结果，不填写未取得的 PID、端口或健康检查结论。

## 交付范围

本轮已落地以下 P2/P3 能力：

- 独立 `account_device_snapshots` 注册表，注册快照不可变，设备载荷加密保存，摘要、账号和规范化邮箱绑定校验。
- Python 协议、Node VM、Roxy 和 Rust native 的设备事实采集与统一 envelope；采集失败只记录诊断，不改变注册步骤、重试、密码或邮箱租约。
- Rust JSONL/sidecar → Python bridge → PostgreSQL 的设备快照链路。真实 native probe 的结果可经 bridge 读回并保存，再从 PostgreSQL 读回原始设备字段、VM、HTTP 观测、构建信息、时间、device ID 和 emulation。
- Python 原注册内核的严格重放适配，以及 Rust 同源设备、VM、HTTP、Sentinel 和改密 bridge/reset 的受管接口。
- 改密入口的 `auto`、`strict`、`compatible` 路由，单账号 durable data 固化 `replay_mode`；严格路径绑定注册来源、原内核、构建、设备 ID、原始 fingerprint 和账号/邮箱来源。
- 部署工具的 native artifact 校验与本地重启保护；本地已发布版本 `0b89ee49` 及对应 Rust 二进制。该发布不代表真实业务验收完成，也不代表已部署 Oracle。

## 证据

Rust 完整离线套件 136 项通过；Python、隔离 PostgreSQL 和本机协议链路另行验证，覆盖快照契约、来源绑定、严格重放条件、Rust bridge/reset、设备 Cookie、失败回收、入口路由和普通路径隔离。相关工作区审查记录位于：

- `.superpowers/sdd/2026-11-28-device-profiles-p3/capture-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/python-replay-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/rust-bridge-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/rust-reset-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/operation-entry-report.md`
- `.superpowers/sdd/2026-11-28-device-profiles-p3/deploy-binary-report.md`

已明确的本机证据包括：

- Python/VM/Roxy 采集相关回归：采集报告记录 112 项组合回归通过，另有 Roxy 相关 73 tests、7 subtests 通过。
- Python 严格重放：最终相关套件 135 tests、33 subtests 通过。
- Python Rust bridge/reset：最终 bridge 相关 39 tests 通过，清理与注册 bridge 追加 17 tests 通过。
- Rust reset/device：报告记录 `cargo test --lib` 50/50 通过；Rust reset loopback 覆盖 400、429、401、503 和断连分类及单次请求边界。
- Rust 最终 `cargo test --offline` 为 136/136 通过；release 二进制 SHA256 为 `7bbc1794db6a44499299739c0f89d671005f02393558d8b3d14ef8a093cefd56`，33 项源码、锁文件及构建文件摘要与构建清单一致。
- 集成回归先发现并修复检查点只读探针行字段和普通 Roxy 隔离问题；冻结后的改密来源、P1 恢复、凭据仓储、受管入口和持久回执五组复验为 88 tests、5 subtests 通过。
- 本地发布记录：版本 `0b89ee49` 已发布，使用上述 Rust 二进制；数据库备份已完成，历史资料导入已完成 4,597 条 `legacy_import` 操作证据写入，另有 3,199 个账号没有可用 legacy device profile，未伪造注册快照。
- 本地真实验收补充：协议任务 `18967` 关联账号 `#8716`，注册快照 `#4598` 已可读回，但任务停在等待邮箱验证码，报告为“无邮件”而非注册或业务成功；Rust 任务 `18968` 被旧 guard 阻断，流程未启动，补丁待发布后重试。
- 真实 native → bridge → PostgreSQL：隔离测试启动真实 `sentinel-rs device-probe --protocol`，读取 JSONL/sidecar，经 bridge 读回后写入隔离 PostgreSQL，再通过快照仓储读回并逐字段比较。该证据是本机链路证据，不是生产部署或真实账号业务证据。
- Python/Rust 本机 TLS 条件结构与 VM：受控 ClientHello 结构、动态/随机字段分类、显式 HTTP 设备头边界和实际 VM 观测均有测试与诊断工具覆盖。证据只支持条件结构和观测范围，不能推出完整 TLS 会话等价。

## 存储与来源边界

`account_device_snapshots` 独立于可变的 latest profile。注册快照按账号、邮箱和注册类型保持不可变；最近操作快照另行追加。密文解包时检查版本、账号、邮箱、digest、capture kind、registration driver 和 profile driver。快照内容移除密码、Token、Cookie、OTP、代理凭据和 React 私有数据。

历史 latest/JSON 资料只能作为 `legacy_import` 的操作证据。来源、构建、发送状态或真实运行环境未知时保留未知，不制造注册快照，不把历史回填标成可信注册来源。没有真实 application account ID 时，native 事实只保留在当前任务载荷或失败诊断中，不伪造持久化关联。

严格重放要求候选 source 一起绑定 device ID 和 raw fingerprint，禁止从两个来源拼接设备身份。严格模式拒绝缺失或冲突的注册快照、构建、档位、VM 事实和设备 Cookie；`auto` 与 `compatible` 保留各自的普通路径边界。内核档位必须是当前来源内核已安装且支持的档位，不能静默换内核或用版本字符串替代构建证据。

Rust 严格路径对 `oai-did` 做缺失、冲突、重复、域和响应后的边界检查。DID 校验只证明设备标识约束得到执行，不证明完整 VM、HTTP 或 TLS 等价。

## HTTP、Wreq、VM 与 TLS 结论

采集器只保存显式传给 native client 的设备相关头及发送状态；native 默认头仍为 `not_observed`。因此“显式构造对象相同”不能写成“wire 头相同”。Python Wreq 和 Rust Wreq 的本机证据分别记录条件结构、显式请求范围和 VM 事实。

Rust redirect 使用显式无自动重试/受控策略；当前证据可覆盖最终显式响应边界，不能据此声称每个 redirect hop 都执行了逐跳 DID、设备头或 TLS 校验。动态 random、GREASE、keyshare 和其他随机字段与稳定项分开比较，不能宣称 ClientHello 结构相同即完整 TLS 相同。

SDK challenge 的真实目标挑战、完整 TLS/HTTP wire、跨内核等价和服务器冷却行为尚未完成真实业务验收。离线 VM、loopback、模拟响应和本机 probe 不能替代这些验收。

失败任务也可能写入 `challenge_executed` 或 `collector_snapshot_executed`。这些标签只证明原挑战实例的来源 VM 可读环境被采到，不能单独证明 SDK challenge 程序执行成功、挑战通过、完整 TLS 等价或业务请求成功。

## 未完成事项

以下事项保持待验收：

- Python 与 Rust 分别对真实账号执行改密、新密码认证、AT/session/Cookie 完整写回和业务接口身份核验。
- 真实 SDK challenge、完整 TLS/HTTP wire 和跨内核等价证据。
- 真实账号冷却、错误分类、只读复验和失败恢复样本。
- 本地发布后的进程 PID、工作目录、监听端口、健康检查及受管 API 验收；版本 `0b89ee49` 和二进制 SHA 已有发布记录。
- Oracle 部署、远端推送和任何生产业务结论。

后续由负责验收的任务补充 Python/Rust 真实业务结果、进程和健康检查证据；在此之前不得把本报告中的本机受控证据写成完整业务成功。
