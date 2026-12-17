# 部署与运维

本机由 launchd 从固定 release 启动，Oracle 由 systemd 从 checkout 启动。两端分别使用自己的 PostgreSQL、配置、主密钥和邮箱消费者身份，生产服务均为 Waitress web + worker。不得在托管服务旁另起手动进程。

## 统一部署入口

在仓库根目录为本次部署选择一个目标。先预览 `action`、源码提交和现役版本，确认后再执行。[部署脚本](../../tools/deploy.py)

```bash
target=local  # Oracle 改为 oracle
python3 tools/deploy.py "$target"
python3 tools/deploy.py "$target" --apply
python3 tools/deploy.py "$target" --check
```

- 本地只部署指定源码目录已提交的 HEAD，可用 `--source` 指向目标 checkout。依赖变化时用 `--interpreter` 指向已准备的包外 venv 的 `bin/python`，保留旧环境。Oracle 的 `--revision` 填远端 checkout 已有、可快进的提交。脚本不 fetch。在本地构建并提交前端产物，Oracle 不运行 npm。
- 预览通常将纯文档归为 `noop`。只有静态产物变化时，Oracle 可热更新，本地需要换固定包并重启。Oracle 无法确认现役版本时会计划重启。需显式重启启动环境时加 `--restart --apply`。支持热编辑的运行配置由 observer 加载。
- 重启由部署程序在现役进程的数据库与 schema 核对注册/操作任务及其 Run、permits、leases 和 resources。存在活跃执行或租约则等待排空。超时保留现场，不强杀。停机先 web 后 worker，启动先等 worker 就绪再起 web。[本机执行](../../tools/deploy_local.py) · [Oracle 执行](../../tools/deploy_oracle.py)

## 部署后验收与回退

1. 查看目标端 `logs/run/deploy/<目标>/<时间戳>/deployment.json` 以及同目录的执行回执。用 launchd 或 systemd 核对双角色 PID、工作目录和本次启动日志，核对实际加载的提交、Web 监听端口及本次涉及的页面或 API。`--check` 检查 `/healthz`、`/readyz`、`/login`。独立 worker 可在实例服务环境中用[只读探针](../../tools/check_runtime.py)核对身份、配置版本和组件就绪。
2. 切换失败先查看回执记录的恢复结果。本机执行器尝试恢复原 plist、固定 release 与角色。Oracle 执行器按已完成的步骤尝试恢复旧代码和服务。核对旧角色和接口就绪后再确认恢复。`tools/release.py rollback` 只切本地 release 链接和状态，不能代替托管进程回退。
3. 数据库或配置迁移前备份同一实例的 PostgreSQL、启动 `.env`、加密主密钥和邮箱消费者身份。Oracle 备份应有 `COMPLETE`。恢复先在独立库验证，再在目标服务已排空、停止后切换连接。代码回退不会还原已写入的数据。[备份脚本](../../tools/maintenance/backup_oracle.sh) · [备份定时器](../../deploy/systemd/turb-backup.timer)

核对 Oracle 两个 PID 可在目标机执行 `systemctl show turb-oracle-web.service turb-oracle-worker.service -p Id -p MainPID -p WorkingDirectory`。启动日志按本次启动时间从对应单元的 journal 读取。本机用 `launchctl list com.leeseven.turb-console-webui` 和 `launchctl list com.leeseven.turb-console-worker` 核对 PID。

### 注册投影升级与恢复

注册事实 v3 增加来源待办表及事实的 Job、Run 索引，任务 v8 在 v7 队列基础上增加汇总请求表、任务 Attempt 索引和批次项 Run 索引，基础行表 v13 增加两处批次邮箱索引。核对队列上已有等价唯一约束后，才尝试在独占锁内清理无依赖的旧重复索引。队列忙时迁移会回滚。初始化沿用原存储迁移入口。升级前备份并排空活动任务，预留建索引时间。索引创建在迁移事务内执行，遇到锁超时应保留旧进程和数据，核对数据库等待后重新预览部署。已有大表需要在线预建时，先依照[数据库索引维护](database-indexes.md)的方法核对对象及目标 schema，再安排维护窗口。

现有投影 Worker 同时处理来源待办与批次汇总。正常阶段写入完成后应立即能读到对应 Run、Task 和事件。首次批次消费核对历史事实，尚无稳定映射的事实留在来源待办。验收应覆盖同批多任务的阶段耗时、队列等待、待办最早创建时间及最终计数。待办的内部只读仓储 `core.storage.registration.projection_pending.status()` 返回 `total`、`oldest_created_at`、`claimed` 和 `retrying`，只能在目标实例已有服务环境中调用，详见[投影契约](../architecture/storage-architecture.md#注册与历史账号事件投影)。读取不创建表或修复数据。

来源待办保存尚未确认的阶段转换。回退前先暂停新受理，排空业务执行，并分别确认来源待办和 `operation_projection_requests` 为零、批次队列已收敛。只看队列成功状态可能遗漏刚提交的汇总请求。退到不能消费待办的旧版本前，需要在兼容版本上完成补偿和对账。保留新增表、列及源证据，不手工删除待办或修改领取代次。源已提交但投影失败时由 Worker 重试，投影日志中的来源 ID 和异常分类用于定位，排障输出需脱敏。

### 认证画像模式回退前置（ACCOUNT_AUTH_PROFILE_MODE）

新版将 `ACCOUNT_AUTH_PROFILE_MODE` 默认设为 `device_profile`（保留 `current` 与 `account_stable`）。旧版两选项严格校验与 `resolve_config(strict=True)` 会拒绝已保存的 `device_profile`。回退到旧版代码前必须先完成以下步骤，全部工具见[回退预检脚本](../../tools/maintenance/auth_profile_mode_rollback.py)：

1. **留存与核对来源**：升级前与回退前执行 `python tools/maintenance/auth_profile_mode_rollback.py inspect`，记录当前 `configured_value`、`configured_source`、`persisted_db_revision`、是否有显式覆盖，以及已包含 `auth_profile_mode=device_profile` 快照的任务列表。禁止手工改写数据库配置行或任务冻结快照。
2. **暂停与隔离不兼容任务**：暂停新任务入队并排空全部在途任务。对含 `device_profile` 快照的终态或待重跑任务保持暂停/隔离，不在旧版上重跑；旧版任务详情与快照保持原样不改写。
3. **恢复兼容配置并做旧版严格预检**：仍在当前新版环境中按原记录选择其一执行（默认只读预览，确认后加 `--apply`）：
   - 原有兼容覆盖：`python tools/maintenance/auth_profile_mode_rollback.py restore --to current --expected-revision <ver> --apply`（或 `--to account_stable`）；
   - 原来无覆盖状态：`python tools/maintenance/auth_profile_mode_rollback.py restore --to default --expected-revision <ver> --apply`，保持默认解析而不写入新枚举。
   随后在当前环境执行 `python tools/maintenance/auth_profile_mode_rollback.py precheck --check-tasks`（执行两选项兼容模拟严格预检并扫描含顶层/嵌套 `child_execution` 的 `device_profile` 任务），再于目标旧版代码目录离线执行一次旧版 `config.schema.build_non_sensitive_snapshot(strict=True)` 确认无任何字段校验冲突。
4. **切回服务与后续重升**：预检全部通过后按上节部署回退切换服务并复核配置与接口。再次升级时先执行 `python tools/maintenance/auth_profile_mode_rollback.py reupgrade --expected-value <val> --expected-source <src> --expected-revision <ver>` 在同一事务锁内比对回退期间配置版本与覆盖来源；发现人工改动冲突时中止并人工确认，仅在其他配置项有合法变更时核对差异后加 `--allow-unrelated-revision-drift --apply` 恢复预期模式。

### 协议刷新 AT 合并切换

协议刷新只保留 `protocol`，密码、验证码、MFA 与登录预检使用共用步骤。Rust 与 Roxy 仍是独立驱动。旧 `v1/v2/v3` 任务、日志和配置历史保留原始记录；新请求的旧别名在受理边界规范化，新代码不执行旧冻结版本。

切换前暂停新任务，排空所有引用旧刷新选择或仍可派生旧刷新执行的非终态任务、批次与 Run，包含排队、等待、运行、取消及结算中的任务，以及套餐、补全、改密和批量任务。不能只检查正在运行的 `token_refresh`。未结束的旧任务应在旧版收尾，或通过现有取消入口结束后再新建 Run，不得直接改写冻结快照。新版遇到遗漏旧快照会在认证网络请求前返回退役诊断；重跑需生成使用统一入口的新 Run。

新版部署并核对双角色后，在部署目录使用该服务解释器和原 bootstrap 执行：

```bash
python tools/maintenance/retire_refresh_protocol_config.py
python tools/maintenance/retire_refresh_protocol_config.py --expected-revision <预览版本> --apply
```

默认预览只报告键名、版本和 bootstrap 摘要，不显示配置值。应用只退役 `OPENAI_PROTOCOL_VERSION`、`ACCOUNT_TOKEN_REFRESH_DRIVER`、`ACCOUNT_AUTH_V2_ENABLED`，保留 `ACCOUNT_AT_REFRESH_DRIVER`。配置仓储在现有锁序下核对版本和旧值，同一事务归档旧密文、写入带退役来源的加密标记、删除当前覆盖并增加一次版本；这些历史标记不是可重新加载的配置值。

bootstrap 仅删除这三个键的完整赋值，保留其他字节；有改动时先在原文件旁生成 `0600` 备份。数据库退役与文件替换不共用事务：若文件清理失败，回执明确报告数据库已提交，修复文件权限或冲突后重新预览再执行。重复执行不产生额外配置历史。回退旧代码前按私有备份及历史原值恢复所需旧配置，核对版本来源，不把退役标记当作旧值。代码回退不会自动恢复配置。

### Team 维护验收

核对 `runtime_workers.status.components.team_maintenance` 中的 `alive`、`listening`、`checks`、`idle_checks`、`processed`、`reconciled` 和 `failures`。计数随 Worker 重启重置。监听短时不可用时仍会定时核对。若失败数持续增长，检查本次 Worker 日志、数据库连通性和待投递事件的到期时间。不要在生产库手动改写租约、任务状态或历史回执。

切换时已排队的旧轮询任务允许正常收尾一次。确认其停止重新入队后，在无 Team 业务及恢复工作的窗口观察至少两个核对周期，空闲计数应增加，旧轮询任务的运行事件和执行许可数量应保持不变。真实业务验收分别核对新事件投递、终态同步和中断恢复。详见[后台投递与状态核对](../architecture/business-logic.md#team-后台投递与状态核对)。

## 新建实例或更换服务单元

- Oracle 从独立空库开始，使用独立 `TURB_MAIL_CONSUMER_ID` 和加密主密钥。仅使用协议驱动时设置 `TURB_BROWSER_ENABLED=false`。使用 711Proxy IP 白名单的实例还需登记新服务器出口。保留现有 [Nginx 站点](../../deploy/nginx/turb.leeseven.com.conf)及备份服务。
- 仍为旧 combined 的 Oracle 需要单独安装 [Web 单元](../../deploy/systemd/turb-oracle-web.service)和 [Worker 单元](../../deploy/systemd/turb-oracle-worker.service)。按模板准备 ubuntu 所有的包外运行与任务日志目录，保留实例启动文件，将 `90-sentinel-artifact.conf`、`protocol.conf` 迁到 worker 的 drop-in 目录，按需同步到 web。执行 `sudo systemctl daemon-reload`。空闲时停用旧单元，核对旧 PID 和 8000 端口已释放，再依序启用 worker 和 web。若需恢复旧单元，排空后先停新 web 再停新 worker，核对端口与任务锁已释放。
- 两个角色使用相同实例、提交、数据库和启动文件。历史日志通过 `TURB_LEGACY_LOG_ROOTS` 精确列出旧目录供只读接续，新日志进入 `TASK_RUN_LOG_ROOT`。固定包重建托管配置时用[模板渲染器](../../tools/render_release_manager.py)，保留原外置解释器路径。渲染后的配置须由对应托管器加载。
- Rust 配置的 `SENTINEL_RS_BIN`、`SENTINEL_RS_REFRESH_BIN`、`SENTINEL_RS_TIMEOUT_SECONDS` 和 `SENTINEL_RS_LOG_LEVEL` 随运行配置发布，供下一次原生调用使用。部署变量 `TURB_SENTINEL_RS_BIN` 和 `TURB_SENTINEL_RS_REFRESH_BIN` 优先决定各自的二进制路径。

## 专项维护

| 作业 | 入口与恢复要点 |
| --- | --- |
| 旧运行配置迁入数据库 | 在对应部署目录执行 `python tools/migrations/migrate_runtime_config.py --source-root . --dry-run`。备份并停机后用 `--apply`。恢复时使用匹配的数据库和原启动配置、密钥。[迁移脚本](../../tools/migrations/migrate_runtime_config.py) |
| 旧账号并发迁移 | 运行配置迁入数据库后，在「配置 → 系统与维护 → 并发控制」查看迁移预览。已保存的 `ACCOUNT_BATCH_WORKERS` 正整数用于账号类上限建议，全局上限请按部署资源独立确认。排空旧 worker 后一次保存完整策略。 |
| 历史 HME 固定收件路由 | 默认只读预览。迁移用 `--apply --receipt <新的私有回执>`。回滚先用 `--rollback <回执>` 预览，确认后加 `--apply`。保留旧 profile 和凭据版本。[路由迁移脚本](../../tools/migrations/migrate_hme_inbox_to_butler.py) |
| 账号设备资料补缺 | 先用[会话来源工具](../../tools/migrations/backfill_account_device_profiles.py)，再用[旧账号来源工具](../../tools/migrations/backfill_legacy_device_profiles.py)。每端、每个工具独立传 `--source-root`、`--source-instance`、`--manifest`、`--receipt` 生成私有清单和预览回执，备份后沿用原清单并换新回执加 `--apply`。复查新增及跳过数，保留已有设备行。 |
| 认证画像模式回退与重升 | 回退旧版前先执行 `python tools/maintenance/auth_profile_mode_rollback.py inspect` 与 `restore --to current\|account_stable\|default --apply`，通过 `precheck --check-tasks` 后切换服务；重升时用 `reupgrade` 核对版本与覆盖来源冲突。[回退预检脚本](../../tools/maintenance/auth_profile_mode_rollback.py) |
| 大表在线预建索引 | [Codex 账号邮箱索引](database-indexes.md#codex-账号邮箱索引)给出事务外建索引、统计及无效索引恢复步骤。[邮箱库存索引](database-indexes.md#邮箱库存资格索引)给出 v1/v2 迁移标记、在线预建锁与重试方法。 |
