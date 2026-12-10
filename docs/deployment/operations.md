# 部署与运维

本文保留可重复执行的升级、配置迁移和回滚步骤。安装与启动见[README](../../README.md)，验证范围见[发布与验证](../development/release-verification.md)，邮箱库存与收件规则见[邮箱资源](../workflows/email-resources.md)。历史发布记录、版本和验收数字通过 Git 历史回查，不作为当前服务状态。

本机与 Oracle 当前采用同代码、独立数据库和配置的部署方式，不做业务数据同步。新实例初始化、目录和服务模板见[Oracle 独立实例](oracle-independent.md)。下文“保留原身份与密钥”适用于迁移或恢复同一实例；新建空库必须创建独立身份与主密钥。

## 升级与服务切换

1. 核对目标提交、实际工作目录、已有用户修改和进程管理方式；保存 PostgreSQL、启动配置、配置加密主密钥及相关迁移回执的备份。
2. 只读检查排队、执行中的任务和有效资源租约，在空闲窗口重复确认。`request_unknown` 和未确认远端 checkpoint 应单独保留身份与证据，不能当作失败清理或为了部署重跑。
3. 暂停原进程管理器的自动拉起，停止旧服务，确认监听端口关闭后再切换文件或执行迁移。保留用户未提交修改，不让两个实例同时加载不同版本。
4. 恢复原托管配置，核对新进程 PID、工作目录、监听端口和本次启动后的新增日志，再检查健康、就绪和登录。若切换失败，应先恢复完整的代码与配置，再恢复服务。

### 统一部署入口

[`tools/deploy.py`](../../tools/deploy.py) 复用本机 launchd 固定 release 和 Oracle systemd checkout 的现役布局，两端分别执行。两端标准生产架构均为 `web (Waitress) + worker` 双进程；Oracle 部署工具同时支持已切分的双进程（`turb-oracle-web.service` + `turb-oracle-worker.service`）及尚未切换的旧单进程 `combined`（`turb-gpt-free-register.service`）。默认只读预览；加 `--apply` 才执行计划中的切换或重启：

```bash
python3 tools/deploy.py local
python3 tools/deploy.py oracle
python3 tools/deploy.py local --apply
python3 tools/deploy.py oracle --apply
```

### Oracle 从 combined 切换为 Web + Worker 双进程

Oracle 现网目录为 `/srv/apps/turb-gpt-free-register`，用户为 `ubuntu:ubuntu`，反向代理指向 `127.0.0.1:8000`。在空闲窗口按以下顺序切换（切勿在有活跃任务时强杀旧服务）：

1. **备份数据库与启动配置**：确认 `turb-backup.service` 最近备份完整，或先手工备份 `.env` 与 PostgreSQL `turb_console`。
2. **核对虚拟环境与 `waitress==3.0.2`**：确认 `/srv/apps/turb-gpt-free-register/.venv/bin/python` 与 `requirements.txt` 一致；若缺少 `waitress==3.0.2`，先保留原 `.venv` 备份或准备匹配环境并执行 `python -m pip check` 校验。
3. **准备包外运行与日志目录，安装双进程服务单元与迁移 drop-in**：
   - 执行 `sudo install -d -o ubuntu -g ubuntu -m 0700 /var/lib/turb/oracle/runtime` 与 `sudo install -d -o ubuntu -g ubuntu -m 0750 /var/log/turb/oracle/tasks`（分进程要求 `TURB_RUNTIME_DIR` 与 `TASK_RUN_LOG_ROOT` 必须位于代码目录外，历史任务日志通过 `TURB_LEGACY_LOG_ROOTS` 白名单继承只读读取）。
   - 将 [`deploy/systemd/turb-oracle-web.service`](../../deploy/systemd/turb-oracle-web.service) 与 [`deploy/systemd/turb-oracle-worker.service`](../../deploy/systemd/turb-oracle-worker.service) 复制到 `/etc/systemd/system/`。
   - 将原 `/etc/systemd/system/turb-gpt-free-register.service.d/` 下的 `90-sentinel-artifact.conf` 与 `protocol.conf` 同步复制到 `/etc/systemd/system/turb-oracle-worker.service.d/`（若 Web 角色需要同样变量一并复制到 `turb-oracle-web.service.d/`）。
   - 执行 `sudo systemctl daemon-reload`，保留 `turb-backup.service` / `turb-backup.timer` 与 Nginx 配置不动。
4. **只读核对空闲**：通过 `tools/deploy_oracle.py` 的 `_active_counts` 确认 `registration_jobs`、`registration_runs`、`operation_tasks`、`operation_runs` 均无运行中记录且 `permits`、`leases`、`resources` 均归零。
5. **停用旧单进程服务**：`sudo systemctl stop turb-gpt-free-register.service && sudo systemctl disable turb-gpt-free-register.service`，确认旧进程完全退出且 `127.0.0.1:8000` 端口已关闭。
6. **先 Worker 后 Web 启动**：
   - `sudo systemctl enable --now turb-oracle-worker.service`，等待 `tools/check_runtime.py --instance-id oracle --release <HEAD> --runtime-dir /var/lib/turb/oracle/runtime` 返回 `ok: true`。
   - `sudo systemctl enable --now turb-oracle-web.service`。
7. **核验**：核对双角色 PID、`cwd`、日志，以及 `python3 tools/deploy.py oracle --check`（校验 `/healthz`、`/readyz`、`/login`）。
8. **回退方案**：若新服务未就绪，先 `sudo systemctl stop turb-oracle-web.service`，再排空停止 `turb-oracle-worker.service`，确认任务锁与 8000 端口释放后重新 `sudo systemctl enable --now turb-gpt-free-register.service`。

本地只部署源码 `HEAD`。Oracle 默认使用远端 checkout 的 `HEAD`，`--revision` 可指定目标端已有提交且只允许快进；脚本不会自动拉取、推送或合并分叉，本地代码需先按既有发布流程提交、推送并核对远端版本。`--host` 可指定 Oracle SSH 别名，`--source` 指向对应目标端的源码目录。

可热编辑运行配置由现有 observer 应用，无需重启；`python3 tools/deploy.py local --check` 或 `oracle --check` 只检查 `/healthz`、`/readyz`、`/login`。启动环境或需重启字段变化时，使用 `--restart --apply`。Python 代码和模板变化需要重启；Oracle 可变 checkout 仅有 `webui/static/` 产物变化时免重启，本地固定 release 的静态资源变化仍须切换 release 并重启。文档、测试、这三个部署入口脚本及尚未构建的 `frontend/` 源码变化不触发重启；前端产物应在开发阶段构建并提交，部署时不重复运行 npm。

本地默认保留现役启动参数；需要调整 Web HTTP 线程数时，使用 `python3 tools/deploy.py local --http-threads 16 --apply` 显式设置并重启，Worker 参数与其他环境覆盖保持原值。

依赖未变时复用现役环境；本地依赖变化时，通过 `--interpreter` 指定已准备好的包外 Python 环境。Oracle 依赖变化时，先按原服务准备匹配环境，脚本核对现役 `.venv` 的已安装版本是否符合目标提交的 `requirements.txt`，不匹配则返回 `deployment_dependency_environment_mismatch`；脚本不原地安装依赖，准备新环境时保留现役环境用于回退。脚本不运行测试；非重大架构变动在开发阶段只做少量、直接相关的回归测试。

执行后，在目标端 `logs/run/deploy/<target>/<时间戳>/deployment.json` 保存结果，成功时更新 `logs/run/deploy/<target>/last-success.json`。Oracle 优先通过持久运行记录或部署回执核对当前进程版本；两者均无法核对时，才重启建立版本基线。预览和健康检查不代表已部署；页面交互仍按本次改动范围验收。数据库迁移及相应备份继续按下文维护流程执行。

### 启动方式

已有 `launchd` / `systemd` 托管时，以该服务实际的工作目录、启动参数和环境为准。先查看对应服务的配置与状态；维护期间暂停自动拉起，完成后恢复同一个服务。仅停止子进程可能被托管器立即拉起，不能保证已停机。不要在托管服务旁另行执行手动 `start` 或 `restart`。

手动管理的实例使用项目入口，端口按实际部署指定：

```bash
PORT=8000 ./webui.sh status
PORT=8000 ./webui.sh check
PORT=8000 ./webui.sh start
PORT=8000 ./webui.sh stop
```

`webui.sh` 不加载 `.env`；`HOST`、`PORT`、`TASK_RUN_LOG_ROOT` 等启动覆盖由服务环境或命令行提供。运行配置和 API Key 在 WebUI 配置页管理。

### 启动后的核验

- 实际 PID、cwd 和监听端口对应目标部署；保存提交与是否推送的事实。
- 检查本次启动后的日志段，避免把旧错误当作本次启动失败；输出仅保留排障必要字段。
- `GET /healthz` 检查进程存活，`GET /readyz` 检查数据库和必需 worker；前者成功不能代替后者。
- `GET /login` 及授权后的相关页面正常。WebUI 资源变更后强制刷新，核对资源版本、请求和浏览器控制台。
- 业务状态需另按 PostgreSQL 中的任务、run、事件和远端回执核对；健康检查通过不代表真实注册、收码或账号操作已经成功。

Codex 列表的账号邮箱表达式索引应在已有大表上先在线预建并采集统计，见
[索引发布与失败恢复](codex-email-index.md)。不要将 `CREATE INDEX CONCURRENTLY` 放入初始化事务。

## 配置备份与迁移

运行配置保存在 PostgreSQL 的加密配置表中，`.env` 保留数据库连接、WebUI 授权、稳定部署身份和加密主密钥。备份必须成套保留数据库、`.env`、`TURB_CONFIG_ENCRYPTION_KEY` 以及迁移前的原 `.env` 备份。保留原 `TURB_MAIL_CONSUMER_ID`，不能通过重建消费者改变既有邮箱归属。

旧部署需要显式迁入配置数据库时，先只读预览：

```bash
python tools/migrations/migrate_runtime_config.py --source-root . --dry-run
```

在业务空闲、托管已暂停、服务已停止且数据库完成备份后执行：

```bash
python tools/migrations/migrate_runtime_config.py --source-root . --apply
```

`--source-root` 指向实际部署目录，不应误指另一个工作树。也可用 `--backup-dir` 指定私有备份位置；默认在源目录的 `logs/run/runtime-config-backups/`。

- dry-run 不连接数据库、不建表、不生成主密钥，也不改源文件。
- apply 先以受限权限备份原 `.env`，保存或复用主密钥，再加密写入并核对全部显式值；成功后才精简 `.env`。
- 已有不同的数据库值不会被旧文件覆盖；冲突和失败保留原始资料，重复执行可完成中断后的文件精简。
- 主密钥缺失、错误或数据库不可用时明确失败，不回退到旧运行配置。不要重新生成主密钥来处理解密错误。

回退旧版代码前先停止服务，按同一备份恢复数据库与配置。密文数据库和主密钥不匹配时无法恢复配置；只回退代码可能让旧文件中的参数重新生效。存储模型与原子性见[运行配置与启动配置](../architecture/storage-architecture.md#运行配置与启动配置)。

## 历史设备资料补缺

历史账号设备资料的只读扫描、固定清单补缺与两端独立验收，见[历史设备资料补缺](device-profile-backfill.md)。设备资料缺失不直接禁止普通改密；不能用新画像冒充旧设备，也不能将最近画像补缺称为完整原始注册快照恢复。

## 历史 HME 固定路由迁移

已有 IMAP profile 需要切换为 Butler 时，使用显式迁移工具，不直接改表。迁移前备份数据库、固定 profile、对应凭据版本及配置，并确认目标 Butler 能力与最终收件箱；严格收件约束见[邮箱资源](../workflows/email-resources.md)。

```bash
# 默认只读预览
python tools/migrations/migrate_hme_inbox_to_butler.py

# 写入并保存回执：路径必须尚未存在，实际执行使用本次独立文件名
mkdir -p logs/run
python tools/migrations/migrate_hme_inbox_to_butler.py --apply --receipt logs/run/hme-butler-cutover.json

# 只读预览回滚
python tools/migrations/migrate_hme_inbox_to_butler.py --rollback logs/run/hme-butler-cutover.json

# 按同一回执执行回滚
python tools/migrations/migrate_hme_inbox_to_butler.py --apply --rollback logs/run/hme-butler-cutover.json
```

无固定 profile、仍依赖全局配置的旧母资源，可先显式加 `--include-unpinned-parents` 预览；执行时同样需要 `--apply --receipt`。工具保留已有其他连接器，不批量改写完整业务地址、历史归属或使用状态。

回执记录原路由映射，必须私有保存。回滚只恢复回执覆盖的路由引用，不回收 Butler 的永久交接归属。原 profile 和版本化 `credential_ref` 仍可能被历史任务、取码和待发送结果回执引用，不能随文档或旧代码一起清理。

## Oracle 邮箱服务的维护边界

Turb 是 Butler 的消费端；Oracle 上 Butler、mail-pipeline、iCloud sidecar 和补库任务的部署，应在对应仓库按现网版本核对。不要照搬本仓库旧准备文档的迁移序号、源码版本、服务状态或库存数量。

升级远端服务时，先备份其数据库、源码和配置，核对增量迁移依赖与现网差异，保留已有 MailCom、通知和 outbox 职责；不能以只写验证码缓存的新 worker 覆盖原入库链路。两个入库者不应未经核对争用同一游标或重复发送通知。

端到端验收应区分本地配置、HTTP 能力、原始邮件证据、固定收件匹配、到达时间及真实新邮件投递。旧缓存只读查询或合成 MIME 测试不能替代真实投递时延和母子地址隔离验收。凭据、邮件正文、OTP 和私有回执不进入文档或提交。
