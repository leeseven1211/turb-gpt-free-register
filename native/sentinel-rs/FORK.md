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
   - 已实现：`ready/start` 握手、`landing` 事实、`checkpoint_prepare`/`checkpoint_ack` 密码落库闸门、`submission` 回执。
2. `src/lib.rs`：导出 `protocol` 模块。
3. `src/main.rs`：`register` 子命令在协议模式下先握手（报告能力并等待 `start`）。
4. `src/flow/mod.rs`：
   - authorize 落地判定后发 `landing`（`new|existing|unknown`）；
   - 发 `user/register` 前调用 `checkpoint_password`，Python 未确认落库时拒绝发送；
   - `user/register` 返回后发 `submission`。

## 本项目构建与部署

- macOS / Linux 在本目录执行 `cargo build --locked --release --bin sentinel-rs`，按目标系统和 CPU 架构分别构建。需 Rust 工具链、C/C++ 编译工具、CMake、Clang/libclang、nasm、Perl 和 pkg-config；上游 README 的 `build.ps1` 要求适用于 Windows。
- 二进制优先取部署环境 `TURB_SENTINEL_RS_BIN`，其次取运行配置 `SENTINEL_RS_BIN`，未显式指定时才按默认路径和 PATH 查找。[查找实现](../../core/kernels/rust/sentinel_rs/bridge.py)
- 普通 Rust 刷新可配置专用产物 `TURB_SENTINEL_RS_REFRESH_BIN` / `SENTINEL_RS_REFRESH_BIN`；注册、改密和严格回放继续使用原产物。[刷新选择](../../core/kernels/rust/sentinel_rs/bridge.py)
- 本地托管切换从项目根目录运行 `python3 tools/deploy.py local --sentinel-binary <包外绝对路径>` 预览，核对后沿用参数加 `--apply`，再运行 `--check`。[部署与回退](../../docs/deployment/operations.md)

`build.rs` 按有序的 Cargo 文件、构建脚本和 `src/` 中源码与 JSON 的路径及内容生成 `device-build.txt`。严格回放会核对这份构建指纹，内核文件的路径调整也会改变该值。[指纹生成](build.rs) · [内核设备信息](src/device.rs)

## 验证入口

- 本目录的 `target/release/sentinel-rs register -n 1` 默认输出 dry-run 请求计划；版本及离线检查不能替代真实业务验收。
- Python 假内核契约用例位于 [tests/rust](../../tests/rust/)，覆盖托管注册取码、设备探针、刷新及改密桥接，按改动选择对应文件运行。
