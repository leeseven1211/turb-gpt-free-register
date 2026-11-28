# 密码重置冷却详情与任务展示

日期：2026-11-28

本次收尾修复冷却原因在 Python、Rust、公共结果和持久化 Run 之间丢失或错配的问题。注册请求、设备生成器、依赖、原始快照、严格来源门禁与密码候选恢复规则均未修改。当前真实严格改密业务验收仍未完成。

## 根因与修复

- 两套内核的原因码来自有界错误选择，但冷却详情没有绑定同一个错误对象。Rust 会丢失 `errors[]` 中的字段；Python 会把无关兄弟对象的冷却字段合并进来。现在详情来自实际选中的原因对象，根字段仅补缺项，保留原有优先级、深度 3 和数组前 8 项边界。
- Rust 失败分支丢弃了 native 的详情，公共结果和存储各有一份会再次过滤这些字段的白名单。现在两层调用同一个安全清洗器，保留 HTTP 状态、固定远端类别和 8 个 camel/snake 冷却字段。原生详情按导航、发码、验码和最终重置区分阶段；Python 原有异常详情也可直接保留，不补造发码端点。
- 公共冷却动作只接受明确类别；时间和等待时长必须通过类型、有限数值或 ISO 时间检查。异常类型、循环结构、私有正文和非设备凭据字段不会进入公共结果或持久化 Run。
- 新增独立显示码 `AUTH-PWD-RESET-013`，统一两内核的明确冷却原因，普通 429 保留原限流分类。冷却原因本身不证明远端未变；只有明确 `not_submitted/rejected` 回执才标记未变。未知结果仍由既有回执规则覆盖为待核验，保留原候选。
- 同时补齐既有 `auth_page_response_headers_invalid` 和 `sentinel_rs_email_source_unsupported` 的短标签，并重新生成目录和前端产物。

## 验证

已实际复现并修正三类反例：Rust 数组详情丢失、Python 兄弟详情污染、仅凭冷却原因错误展示远端未变。公共投影和存储清洗覆盖恶意类型、负数、非有限数值、异常日期、循环结构和私有字段。

本轮 Python 11 个直接相关文件通过 `321 tests / 2,881 subtests`，默认 profile 明确排除 8 项扩展数据库测试。随后在独立 `turb_test` 的 extended profile 单独通过全部 8 项（另有 8 个 subtests），覆盖真实 Run 持久化读回、部分成功、执行租约、终态只读复验和未知回执保护。Rust 完整离线套件 `145 passed`；前端 API 生成检查、标签检查、类型检查和构建通过。独立复核已关闭冷却远端状态展示问题，未发现其余阻断问题。

原始 argv、profile、日志和退出码保存在私有运行目录中。最初 Rust 检查误用了系统 CMake 3.16.2，依赖构建因此失败；切换到本机已有的 CMake 3.31.10 后完整离线套件通过，没有升级项目依赖。

## 发布与来源边界

发布以 `logs/run/deploy/local/last-success.json` 和对应 deployment receipt 为准；当前报告的测试不能单独证明已切换运行进程。没有数据库结构变更。新 Rust 构建包含本次改密模块，必须保留旧快照与旧固定 artifact，不能修改旧快照指纹或放宽严格校验来迁就新二进制。

真实来源重放及浏览器补验见[当前构建验收报告](2026-11-28-current-build-password-reset-acceptance.md)。Python/Rust 均仍需实际完成同源严格改密、新密码登录、凭据读回、业务身份核验与终态只读复验。仅部署本地，不推送或部署 Oracle。

## 私有证据

以下文件位于 `logs/run/diagnostics/device-profiles-p3-20261128/otp-investigation/`，权限 0600：

- `rust-cooldown-errors-array-tdd-evidence.json`
- `python-cooldown-selected-error-tdd-evidence.json`
- `root-cooldown-classifier-state-red.log`
- `root-cooldown-python-isolated-regression-green.json`
- `root-cooldown-python-pg-durable-regression.json`
- `root-cooldown-python-pg-receipt-regression.json`
- `root-cooldown-full-rust-tests-toolchain.json`
- `root-cooldown-frontend-build.json`
