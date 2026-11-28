# 密码重置发码判定修复

日期：2026-11-28

本次修复 Python/Rust 改密的响应判定、发码前实际页面落点和 Rust 隐式发码重试。注册请求序列、共享密码入口、设备生成器、依赖及快照校验规则保持原样。P3 完整业务验收仍未完成，代码测试和浏览器发码对照不能代替严格改密后重新登录。

## 依据与行为

[前一轮调查](2026-11-28-password-reset-otp-investigation.md) 发现，两种改密实现都允许 HTTP 200 错误对象进入等码。Python 仅记录重置页面状态，Rust 丢弃最终落点；Rust 发码的底层重试还会在上层解析冷却之前重新派发。

新增官方浏览器对照使用 P1 历史成功账号 `#8714`，沿页面实际提供的 `/log-in/password` 和忘记密码入口操作。上海 `18:38:25.660` 的 `POST /api/accounts/password/send-otp` 返回非空 HTTP 200，字段为 `continue_url`、`method`、`page`、`oai-client-auth-session`，页面类型为 `email_otp_verification`；请求带认证页面上下文、不带 Sentinel。本次未提交验证码或密码，未核验这封邮件的实际投递，也没有执行严格画像重放。

修复后的行为：

- HTTP 200 中明确的非空 `error/errors`、严格布尔 `success=false` 或已知冷却信号停止后续等码。错误子对象的码优先于顶层普通元数据。
- 保留 send/reset 的空 200、`{}` 和正常 JSON 对象兼容。没有正常契约证据时，不新增 challenge ID 或指定页面字段必填要求；响应接受仍不等于投递成功。
- 发码前要求实际响应为 HTTP 200、绝对 HTTPS、可信认证主机和精确 `/reset-password` 路径。该检查不能证明注册会话已转换为重置会话；共享入口的标准密码路由兜底本轮未改。
- Rust 每次显式发码使用单次传输，不在 429、5xx 或断连时进行底层自动重试。既有“明确无邮件后再发一次”的上层策略保留。
- 最终密码写请求收到相互冲突的 200 负正文时保留 unknown 和原候选，不确认密码，也不换候选立即重置。明确非 200 冷却的既有分类保留。
- Python 发码响应通过现有 Run 钩子记录有限形状、白名单类别及上下文存在性，不保存响应正文或会话值；日志不再把响应返回称为“已发送验证码”。

## 验证与构建边界

Python 在独立 `turb_test` 通过项目隔离入口验证，直接相关的 8 个测试文件共 `126 passed / 271 subtests passed`。Rust 完整离线测试 `144 passed`；本机 HTTP fixture 在修复前实测 429、503、断连各派发 3 次，修复后各为 1 次。负 200、最终 unknown、可信落点、正常浏览器结构和原有空 200 兼容均有定向反例与正例。

独立审查通过；`git diff --check` 通过。本轮没有数据库结构或迁移变更。发布结果以本地 `logs/run/deploy/local/last-success.json` 的精确提交、二进制 SHA256、进程身份及健康检查为准，不以本文的实现状态推断已经发布。

上海 `19:03:23` 发起的本地发布已成功：运行提交 `24491ba74b952f9d70f8951ac355f18401fe825c`，Web/Worker PID `70338/70306`，Rust SHA256 `b250d61d2ced19dc018d7e7f98fdc346fdf2b5cd6c97ebf6a429782c13dcdc89`。固定 release 的完整 manifest、实际进程 cwd/入口、仅 Web 监听 8000、两个启动配置的 native SHA、健康/就绪/登录均已独立核验。首次 180 秒总预算不足导致 `web_ready_timeout` 并成功回退；增加总预算后通过，失败回执保留，不计为成功发布。

发布前完成 8 张账号、凭据、设备和配置表的范围备份，`143,049,438` 字节，`pg_restore --list` 校验 60 项通过。先前全库备份尝试超时，其未完成文件保留且不作为有效备份。发布回执为 `logs/run/deploy/local/20261128-190323-602492/deployment.json`，运行态为私有 `otp-investigation/runtime-24491ba7-postdeploy.json`。未推送代码或部署 Oracle。

Rust 构建指纹按现有 `build.rs` 包含改密模块，因此新构建无法严格匹配旧注册快照 `#4599`。旧快照和原二进制保持有效，不修改其指纹或放宽 strict。新构建的完整严格验收需要由该构建实际完成注册并生成新的不可变注册快照；旧二进制结果不能证明新修复通过。

## 收件调查增量

用户确认这些地址转发至同一最终邮箱，并明确无需更新 Apple Cookie。后续不把管理会话恢复作为继续调查的前提。

截至上海 `18:45:35`，已核对的最终邮箱 INBOX、Junk、All Mail、Trash 和同母 family 原始缓存仍无 `#8717` 子地址或母地址邮件；同箱有其它 OpenAI 邮件新至 `18:40:21`。这排除了只检查 INBOX/Junk 所留下的标准文件夹遗漏，但仍不能区分 OpenAI 是否派发与邮件到达最终邮箱之前的转发、延迟或拦截。

## 私有证据

- `otp-investigation/browser-reset-positive-control-20261128T103825Z.json`
- `otp-investigation/delayed-folders-sanitized-20261128T104533Z.json`
- `python-reset-response-fix/implementation-summary.json`
- `python-reset-response-fix/root-targeted-regression.txt`
- Rust 定向 RED/GREEN、完整离线测试及 release 构建日志。

以上资料位于 `logs/run/diagnostics/device-profiles-p3-20261128/`，权限为 0600，不纳入 Git。密码、OTP、邮箱、Token 和 Cookie 不进入报告。
