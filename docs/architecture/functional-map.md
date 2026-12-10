# 功能链路与测试影响地图

按链路 ID 在 [functional-map.json](functional-map.json) 查找入口和已有验证材料。选测范围见[按影响选测](../../AGENTS.md#按影响选测)。

## 按链路查找

| 业务入口 | 地图 ID | 优先查看的实现 |
| --- | --- | --- |
| 提交注册任务 | `registration` | [作业路由](../../webui/routes/jobs.py) → [注册服务](../../core/registration/service.py) → [驱动派发](../../core/registration/dispatcher.py) |
| 注册任务续跑 | `registration_resume` | [作业路由](../../webui/routes/jobs.py) → [注册服务的重跑资格与提交](../../core/registration/service.py) |
| 账号查活 | `live_check` | [查活服务](../../core/accounts/liveness/service.py) → [驱动路由](../../core/accounts/liveness/router.py) |
| 账号 AT 自动刷新 | `at_refresh` | [定时扫描](../../core/accounts/token_refresh.py) → [查活任务受理](../../core/accounts/liveness/service.py) |
| Codex 凭证刷新 | `codex_token_refresh` | [凭证路由](../../webui/routes/codex.py) · [凭证刷新服务](../../core/codex/token_refresh_service.py) |
| 封号邮件扫描 | `deactivation_scan` | [账号路由](../../webui/routes/accounts.py) → [扫描服务](../../core/accounts/deactivation/mail_scan.py) |
| 邮箱资源与 OTP | `email_resources` | [邮箱来源](../../core/email/provider.py) · [邮箱库存接口](../../webui/routes/email_pool.py) · [总览与供应状态](../../webui/routes/dashboard.py) |
| 账号页与邮箱变更 | `account_page_operations` | [Vue 列表](../../frontend/src/features/accounts/AccountsList.vue) · [换绑兼容入口](../../webui/static/js/pages/accounts/email-change.js) · [换绑服务](../../core/accounts/email_change/service.py) |
| 任务中心 | `account_task_center` | [任务页面](../../frontend/src/features/tasks/TaskCenter.vue) → [操作路由](../../webui/routes/operations.py) → [任务查询](../../core/operations/query_service.py) |

认证执行另按 `core/kernels/<内核>/<实现>/<操作>` 定位。静态身份见[内核目录](../../contracts/kernel_catalog.py)，配置选项和别名见[驱动定义](../../contracts/operation_drivers.py)。

## 地图字段与测试参考

| JSON 字段 | 查找内容 |
| --- | --- |
| `entrypoints` | 承接请求或启动该业务的模块 |
| `shared_components` | 可按路径反查引用它的链路 |
| `config_keys` | 与该链路有关的可编辑配置键 |
| `tests` | 已覆盖该链路部分行为的测试文件 |
| `acceptance` | 角色分工、验收方法或相关说明 |

入口、配置键或测试路径变动时同步更新地图。[test_functional_map.py](../../tests/architecture/test_functional_map.py) 检查链路 ID、所引文件与配置键。指定路径的 `all` 不等于项目全量，命令和 profile 说明见[发布与验证](../development/release-verification.md)。
