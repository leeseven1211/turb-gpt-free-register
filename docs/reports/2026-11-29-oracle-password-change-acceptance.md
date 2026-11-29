# Oracle 协议改密真实验收（2026-11-29）

## 结论

- **compatible 模式真实改密成功**：账号 `#877`，Task `558461` / Run `558914`。邮箱验证码经 Email Butler 取得（OTP request `8674`，`candidate_message_key` 非空，`submission_state=offered`）；结果 `password_reset=confirmed`、`password_confirmed=true`、`credentials_saved=true`、`credential_writeback=confirmed`、`business_verified=true`、`completion_pending=false`，耗时约 `87.9s`。
- **strict 模式按预期拒绝**：同一账号 Task `558462` / Run `558915`，`registration_snapshot_missing`，约 `1.4s` 终态；未进入发码或密码提交。这是 P3 缺注册快照的预期门禁，不是改密失败。
- 因此：Oracle 上 P1/compatible 改密业务闭环已验证；**P3 strict 仍未完成**，Oracle 当前 `registration` 快照为 `0`。

## 证据边界

- 运行环境：Oracle，后端 `da684cb0`，服务启动于 2026-11-28 22:54 UTC。
- 账号 `#877` 为 `email_butler` 来源，Butler 绑定 active；OTP 请求 `8674` 取得候选并完成提交。
- 本次只验证 `replay_mode=compatible`；`replay_evidence.registration_snapshot_present=false`，不能写成严格重放成功。
- 账号 `#877` 的密码已按验收流程变更；密码、OTP、Token、Cookie 不进入报告或 Git。
- 历史指纹补缺：设备画像 `5,287/12,507`，操作证据快照 `5,284`（均为 operation，registration 为 0）；仍缺 `7,205` 个 `sentinel_rs` + `15` 个未知驱动账号的可信画像。旧 legacy 画像保留原值，未重写。

## 后续

P3 strict 需要一个 P3 之后成功注册、可收码并采到 `registration` 快照的账号；当前 Oracle 没有该样本。取得样本后再执行 strict 改密、新密码登录、凭据写回和业务接口核验。
