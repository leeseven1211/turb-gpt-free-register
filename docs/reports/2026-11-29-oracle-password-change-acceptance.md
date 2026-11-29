# Oracle 协议改密真实验收（2026-11-29）

## 结论

- **compatible 模式真实改密成功**：账号 `#877`，Task `558461` / Run `558914`。邮箱验证码经 Email Butler 取得（OTP request `8674`，`candidate_message_key` 非空，`submission_state=offered`）；结果 `password_reset=confirmed`、`password_confirmed=true`、`credentials_saved=true`、`credential_writeback=confirmed`、`business_verified=true`、`completion_pending=false`，耗时约 `87.9s`。
- **strict 模式按预期拒绝**：同一账号 Task `558462` / Run `558915`，`registration_snapshot_missing`，约 `1.4s` 终态；未进入发码或密码提交。这是 P3 缺注册快照的预期门禁，不是改密失败。
- **P3 strict 补充验收成功**：新注册账号 `#12693`（`protocol_oss_2`，registration snapshot `5286`），Task `558499` / Run `558952`，`replay_mode=strict`，耗时 `46.9s`。结果 `password_reset=confirmed`、`password_confirmed=true`、`credentials_saved=true`、`local_business_writeback_confirmed=true`、`business_verified=true`、`completion_pending=false`。
- 因此：Oracle 上 P1/compatible 与 P3 strict 改密业务闭环均已完成；strict 证据为 `replay_status=source_bound` 且 `registration_snapshot_present=true`。

## 证据边界

- 运行环境：Oracle。compatible 验收时后端为 `da684cb0`（2026-11-28 22:54 UTC 启动）；strict 补充验收前已部署 MFA 修复 `acde588a` 并重启，服务 PID `2827926`，`/readyz` 200。
- 账号 `#877` 为 `email_butler` 来源，Butler 绑定 active；OTP 请求 `8674` 取得候选并完成提交。
- 账号 `#877` 只验证 `replay_mode=compatible`；`replay_evidence.registration_snapshot_present=false`，不能写成严格重放成功。
- 账号 `#877` 的密码已按验收流程变更；密码、OTP、Token、Cookie 不进入报告或 Git。
- 历史指纹补缺（strict 验收后）：设备画像 `5,288/12,508`（验收后从账号 `12693` 的完整 `extra_json` 补入 1 条），操作证据快照 `5,289`，registration 快照 `1`；`sentinel_rs` 缺口仍为 `7,205`，另有 `15` 个未知驱动账号无可信画像。旧 legacy 画像保留原值，未重写。

## 后续

P3 strict 样本与业务闭环已完成。剩余工作是历史指纹补缺：`sentinel_rs` 与未知驱动账号的可信画像仍待补齐；旧 legacy 画像保持原值，不用占位画像冒充真实指纹。

## P3 strict 补充验收（2026-11-29 10:43-10:44 UTC）

### 样本

- 账号 `#12693`，邮箱 `section_riposte2k+tgxgdi@icloud.com`，`account_registration_driver=protocol_oss_2`，`account_totp_enabled=true`。
- registration snapshot `5286`，digest `5599728a1ddbc1b8d7acf515dcbfd023746ce605251ba1bb85e5910c3462da8e`。
- 账号由 2026-11-29 10:05 UTC 的 P3 注册任务创建；OTP request `8677` confirmed/offered，注册阶段 `auth_redirect → password → email_otp → profile → token`，10:07:35 success。

### 执行与结果

- 触发：`POST /api/accounts/12693/action`，`action=password_change`，`replay_mode=strict`。
- Task `558499` / Run `558952`：10:43:53 开始，10:44:40 完成，耗时 `46,892ms`。
- 结果：`status=success`、`progress_stage=complete`、`password_reset=confirmed`、`password_confirmed=true`、`credentials_saved=true`、`business_verified=true`、`completion_pending=false`。
- 远端回执：`remote_intent.state=confirmed`、`remote_receipt.outcome=confirmed`、`local_readback_checks={session:true,password:true,protocol_session:true,business_verified:true,credentials_saved:true}`、`remote_result_confirmed=true`、`local_business_writeback_confirmed=true`。
- 重放证据：`replay_driver=protocol_oss_2`、`replay_status=source_bound`、`registration_snapshot_present=true`、`source_vm_observed=true`、`source_kernel_bound=true`、`source_http_explicit_headers_observed=true`。
- 密码恢复记录 `account_password_recoveries.id=660` 由 `unknown` 推进到 `confirmed`（version `7`，`operation_run_id=558952`，`confirmed_at=10:44:36 UTC`）。
- 账号 `registered_accounts.updated_at=10:44:36 UTC`，与回执时间一致。

### 修复的阻塞

strict 首次与重试均在 `mfa_issue_challenge` 收到 HTTP `409 invalid_state`（Task `558497`/`558498`，Run `558950`/`558951`）。直接复现确认密码认证通过、factor id 提取正确，问题在于 MFA 页面 URL 的 `auth_page` 上下文没有在挑战前推进，服务端仍携带密码页的旧 token。

修复（commit `acde588a`）：

- `core/kernels/protocol/local/refresh_at/v3.py`：进入 MFA 阶段时先从 `continue_url` 推进 `auth_page`，再调用 `issue_challenge` / `verify`。
- 同一文件：`_cookie_payload` 将原生 wreq 的 `datetime` cookie 过期时间转换为 epoch，避免认证成功后在会话持久化阶段抛 `TypeError`。
- 回归测试：`tests/accounts/test_protocol_v3_refresh.py` 增加 MFA 上下文推进与 datetime 过期时间两项覆盖。

### 证据边界

- 本次 strict 的 `source_vm_match_verified=false`、`source_http_match_verified=false`、`full_tls_equivalence_verified=false`；可以证明注册快照来源绑定与严格驱动路径成功，不能宣称 VM/HTTP/TLS 全等。
- 报告不记录密码、OTP、Token、Cookie 或可用会话内容。
