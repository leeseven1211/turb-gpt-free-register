# sentinel-rs（内置 fork）

本目录是 `sentinel-rs` 内核的内置源码，来自上游
`https://github.com/wangshen233/sentinel-rs`，基线提交
`f222371c7960be490baf4ab1a2873da900506f2a`。

- 使用授权：仓库作者已明确允许本项目使用（2026-11-23，由项目负责人直接确认）。
  上游自身未附 LICENSE 文件；保留本说明和提交来源用于追溯，不对外再分发。
- 原生二进制的名称和入口由 [Cargo.toml](Cargo.toml) 声明。本项目历史补丁已应用于内置源码，见[补丁文件](patches/sentinel-rs-otp-direct.patch)，无需再次应用。
- 本 fork 只做增量补丁，不改动注册请求构造、指纹、sentinel token 与代理逻辑。

## 初始协议补丁

1. `src/protocol.rs`（新增）：可选的双向 JSON Lines 协议层。
   - `SENTINEL_PROTOCOL=1` 时启用；未设置时为完全空操作，CLI 行为不变。
   - 已实现：`ready/start` 握手、`landing` 事实、`checkpoint_prepare`/`checkpoint_ack`（密码与 TOTP 密钥落库闸门）、`submission` 回执，以及注册内同会话上报 `session` / `bootstrap` / `plan_check` / `twofa` 事件。
2. `src/lib.rs`：导出 `protocol` 模块。
3. `src/main.rs`：`register` 子命令在协议模式下先握手（报告能力并等待 `start`）。
4. `src/flow/mod.rs` 及独立封装后处理模块（供注册及后续单独操作复用）：
   - `src/flow/chatgpt.rs` / `src/flow/session.rs`：ChatGPT 前端请求头、`data-build`/`data-seq` 解析与完整 `/api/auth/session` 快照采集；
   - [首屏预热](src/flow/bootstrap.rs) 由 `SENTINEL_ENABLE_BOOTSTRAP`（对应 Python `CHATGPT_AUTH_BOOTSTRAP_ENABLED`）和 `SENTINEL_BOOTSTRAP_STRICT` 控制，单请求超时默认 10 秒。预热保留 `/accounts/optimized/check`，不再请求套餐接口 `/accounts/check`。
   - [套餐查询](src/flow/plan.rs) 由 `SENTINEL_ENABLE_PLAN_CHECK`（对应 `REGISTRATION_PLAN_CHECK_ENABLED`）和 `SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS`（对应 `PLAN_CHECK_REGISTRATION_RECHECK_DELAY`，0 表示不等待）控制。启用时，Rust 在预热之后先等待该延迟，再申请一次限速名额并执行单轮 `/accounts/check` 查询，成功后另查 `/wham/usage` 额度；临时错误按原配置重试，不再额外复查。关闭时两项均跳过。Python 协议注册仍按 `PLAN_CHECK_REGISTRATION_RECHECK_DELAY` 控制复查。
   - `src/flow/twofa_flow.rs` / `src/flow/register_postprocess.rs`：使用完整 ChatGPT 前端头的 TOTP enroll → `totp` 检查点确认 → TOTP 窗口保护 → activate 校验，注册场景 401/失败只记录诊断并保留核心账号（不做重登）。
   - authorize 落地判定后发 `landing`（`new|existing|unknown`）；发 `user/register` 前调用 `checkpoint_password`，Python 未确认落库时拒绝发送；`user/register` 返回后发 `submission`。

## 注册交付与诊断

Rust 在密码注册完成、登录结果返回和后处理收尾时更新临时交付库。Python 在预热前确认核心账号写入 PostgreSQL，收到套餐结果时保存。2FA 激活前有独立检查点。首尾两次会话事件从当前 HTTP 客户端读取 Cookie，后一次反映后处理期间的更新或清除，不额外登录或查询账号。

Rust 子进程意外退出时，存活的 Python 任务可尝试读取本次交付记录。Python 在退出注册桥接时逐项清理临时目录，部分异常路径会先读入内存，再由外层补写。若 Python 也被强杀，清理不保证执行，重启后不会自动导入遗留的临时库。业务结果以 PostgreSQL 的已提交记录为准。

注册失败时，在任务详情的失败步骤查看 HTTP 状态和远端说明。密码注册、邮件发码、验证码校验与资料提交的解释只用于步骤展示，避免远端文案干扰按错误文本判断的重试。预热、套餐和额度错误也经过[原生过滤](src/flow/remote_error.rs)。2FA 通过可选字段 `error_detail` 上报说明，[Python 桥接](../../core/kernels/rust/sentinel_rs/remote_error.py) 再次过滤，进度和最终结果使用相同的诊断。

只摘取结构化错误中的中英文短句，包含邮箱、验证码、疑似凭据、网址、控制字符或过长的说明会被丢弃。没有可展示说明时，保留已确认的状态、允许的错误码或本地失败原因。传输失败时不会虚构远端解释。2FA 激活请求传输失败、返回 408 或 5xx、缺少明确成功回执时，不自动重发，也不把 2FA 标为已启用。

## 失败重试与严格设备回放

新 Python 通过[注册握手](../../core/kernels/rust/sentinel_rs/registration_stream.py)核对内核能力，旧内核若只声明 `checkpoint` 和 `landing`，会在下发 `start` 前被拒绝。注册时需要配套更新 Rust 程序。

[自动重试](../../core/registration/auto_retry.py)沿用普通重跑入口。启用后只扫描 24 小时内已过等待时间、没有子任务且未禁用的失败注册或继续注册任务。上限为 2 时，根任务为第 0 轮，同一链最多自动建到第 2 轮，手动重跑也会增加轮次。每次仍须满足原身份等[重跑条件](../../core/registration/retry_policy.py)。已保存核心账号的部分成功任务按缺项补跑。

Rust 注册的[继续注册任务或已有保存密码的普通重跑](../../core/registration/retry_submission.py)交给 `protocol_oss_2`。没有已保存密码的早期失败可继续走 Rust。两者都不启用 Rust 严格设备回放。预热开关 `CHATGPT_BOOTSTRAP_STRICT` 只影响预热出错后的处理。

## 本项目构建与部署

- macOS / Linux 在本目录执行 `cargo build --locked --release --bin sentinel-rs`，按目标系统和 CPU 架构分别构建。需 Rust 工具链、C/C++ 编译工具、CMake、Clang/libclang、nasm、Perl 和 pkg-config；上游 README 的 `build.ps1` 要求适用于 Windows。
- 二进制优先取部署环境 `TURB_SENTINEL_RS_BIN`，其次取运行配置 `SENTINEL_RS_BIN`，未显式指定时才按默认路径和 PATH 查找。[查找实现](../../core/kernels/rust/sentinel_rs/bridge.py)
- 普通 Rust 刷新可配置专用产物 `TURB_SENTINEL_RS_REFRESH_BIN` / `SENTINEL_RS_REFRESH_BIN`；注册、改密和严格回放继续使用原产物。[刷新选择](../../core/kernels/rust/sentinel_rs/bridge.py)
- 本地托管切换从项目根目录运行 `python3 tools/deploy.py local --sentinel-binary <包外绝对路径>` 预览，核对后沿用参数加 `--apply`，再运行 `--check`。[部署与回退](../../docs/deployment/operations.md)

[构建脚本](build.rs) 根据 Cargo 文件、构建脚本和 `src/` 中源码及 JSON 的路径与内容生成构建指纹。快照与审计仍会记录该构建指纹；后续操作选用注册设备快照并启用[严格回放](src/device.rs)时，内核严格校验设备 ID、浏览器指纹、仿真参数与 VM 观测，不再因内核版本迭代后的 `kernel_build.fingerprint` 变化而拒绝回放历史快照。新注册默认关闭严格回放，任务重跑与此开关独立。

## 验证入口

- 本目录的 `target/release/sentinel-rs register -n 1` 默认输出 dry-run 请求计划；版本及离线检查不能替代真实业务验收。
- Python 假内核契约用例位于 [tests/rust](../../tests/rust/)，覆盖托管注册取码、设备探针、刷新及改密桥接，按改动选择对应文件运行。
