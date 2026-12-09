# 项目瘦身与扩展边界交付报告

本轮基于 `main@3b5986f8`，在独立分支 `codex/project-slimming` 收口账号筛选、任务装配和单批受理，并清理退役执行器与前端实现。工作覆盖列表、compact 状态读取、批量固定名单和 Web/Worker 装配。注册请求、导航、重试和状态流转沿用原路径。 [规格](../superpowers/specs/2026-12-10-project-slimming.md) · [实施计划](../superpowers/plans/2026-12-10-project-slimming.md)

## 结构变化与扩展入口

| 原问题 | 本轮变化 | 后续扩展 |
| --- | --- | --- |
| 密码和额度筛选反复处理账号 JSON，查询编译依附后台管理仓储 | 本地密码存在性沿用原布尔列，远端需改密和额度组合使用 PostgreSQL 存储生成列。分页先选 ID 再读展示字段，列表、分面与批量固定名单共用查询编译。列内 OR、列间 AND、分面自排除及历史状态语义保留。 | 在 [账号筛选契约](../../contracts/account_filters.py) 定义字段、允许值、标签和顺序，在 [账号查询编译](../../core/storage/accounts/query.py) 补谓词和投影，必要时同时核对存储迁移和旧数据。运行 `npm --prefix frontend run generate:account-filters` 同步现代和经典脚本的元数据，随后检查列表、分面与固定名单的一致性。 |
| 扫描等待反复拉取完整列表与分面 | 封号邮件等待复用账号列表的 compact 状态读取及合并机制。在已观察到风险终态分类变化时，由列表统一补读分面。任务受理、取消和迟到响应围栏沿用现有路径。 | 新增状态展示时同步维护 compact 投影、`status_fields` 和 [OpenAPI](../../contracts/accounts.openapi.json)，在 [列表读取](../../frontend/src/features/accounts/useAccounts.ts) 验证字段合并、翻页和分面更新。 |
| 新任务需要同步维护多份装配表 | `OperationDefinition` 表达持久任务类型、动作安装入口、早期 Worker handler、并发额度归属和诊断领域，步骤模板继续以任务类型为键。Web 和 Worker 分别消费声明，延后登记、历史类型和注册调度沿用已有阶段。 | 在 [操作声明](../../contracts/operation_definitions.py) 登记非注册任务及归属，由领域实现动作与 handler，在 [步骤目录](../../core/operations/stages.py) 定义步骤，用 [操作定义回归](../../tests/operations/test_operation_definitions.py) 和 [运行时装配回归](../../tests/runtime/test_runtime_composition.py) 核对覆盖和冷启动。 |
| 查活、刷新 AT、套餐的单批规则容易漂移 | 对应领域提供载荷、资格和阶段占用规则。批量先冻结实际驱动再检查能力和入队。集合新建与重跑沿用调用者连接，账号排队标记和 Task/Run 在同一事务落库。 | 优先扩展 [查活与刷新 AT 受理](../../core/accounts/liveness/submission.py) 或 [套餐受理](../../core/accounts/plans/submission.py)。[批量适配层](../../core/bulk_operations/adapters.py) 继续管理名单、幂等、轮次与回执。用 [领域受理回归](../../tests/bulk/test_domain_submission.py) 检查驱动冻结、整个事务回滚和集合 SQL 次数。 |

## 删减与读取观察

- 逐文件移除 Browser Use、Skyvern、CloakBrowser 的 14 个无现行执行入口文件，保留历史驱动别名和三套旧配置读取。Outlook 统一用现有 `cryptography` 实现 AES-GCM，运行依赖锁从 53 项降到 35 项，含运行依赖的开发锁从 63 项降到 48 项，Playwright 保留在开发依赖。 [运行依赖](../../requirements.txt) · [开发依赖](../../requirements-dev.txt)
- 移除旧账号筛选脚本、重复弹窗测试和未调用的封号邮件回执函数。账号密码列由 Vue 直接渲染，与详情共用远端状态映射，复制沿用统一账号动作和按行在途状态。 [密码组件](../../frontend/src/features/accounts/AccountPasswordCell.vue) · [账号展示适配](../../frontend/src/features/accounts/presentation.ts)
- 最终源码统计以 `3b5986f8` 为基线，覆盖 `config/`、`contracts/`、`core/`、`frontend/src/`、`webui/` 下的 Python、TypeScript、Vue、JavaScript、CSS、HTML、MJS 文件，排除测试及测试助手、生成和构建产物、upstream/vendor。文件数 882 → 875，行数 290,529 → 288,020，净减 2,509 行。该数包含本次增加的声明、投影、领域受理及 Vue 组件。

隔离 PostgreSQL schema 使用 128 条合成账号，每条含 32 KiB 历史资料。5 个查询形状各做 3 对 A/B，共 15 对完整列表 JSON 一致。查询计划核对了分页和分面使用窄投影。下表是每组 3 个样本的耗时中位数，样本受本机并行检查影响，无法据此估算 p95 或生产容量。

| 查询形状 | 基线中位数（ms） | 当前中位数（ms） |
| --- | ---: | ---: |
| 默认列表，冷统计 | 295.66 | 242.15 |
| 本地有密码 | 283.14 | 196.32 |
| 需要改密 | 114.84 | 76.86 |
| 改密、来源和额度组合 | 141.76 | 73.22 |
| 日期和搜索组合 | 262.18 | 141.72 |

## 回归与合成浏览器验收

- 隔离 PostgreSQL 覆盖 v9 旧表升级、历史密码和额度值、混合筛选与分面、分页越界、批量固定名单、领域驱动冻结及同事务回滚。Web/Worker 定向回归覆盖装配顺序、额度、步骤、历史诊断与现有注册跟进载荷。独立运行锁和开发锁环境均通过 `pip check`，并验证现行入口导入和 AES-GCM 固定向量。 [存储投影回归](../../tests/accounts/test_account_filter_projections.py) · [加密回归](../../tests/email/test_outlook_client.py)
- 阶段性接口组合 62 项及 99 个子用例通过，另有 1 项路由基线断言失败。阶段性前端全量 1,627 项通过，另有 1 项基线断言失败。密码列修正的 6 个相关文件共 108 项通过，覆盖复制在途期间翻页、浏览器标签和账号页往返。最终修正后另行验证邮件动作与账号 owner 相关 4 个文件、173 项通过，前端契约校验、类型检查与 Vite 构建通过。各轮包含重叠用例，数字按对应轮次记录。 [账号页回归](../../frontend/src/features/accounts/AccountsPageShell.test.ts)
- 真实 Chromium 连接 125 行的内存合成预览。选择“需要修改密码”返回 11 行，对应状态和中文已选条件正确。普通账号的密码复制仅发出一次密钥读取，切换标签往返时复用同一个按钮并保持禁用，内存剪贴板 Promise 完成后启用，复制调用一次。单号扫描受理一次并打开任务详情，返回后账号显示“未发现高置信度封号通知”；风险筛选出现“未发现 1”，选中后实际请求 `risk=clear`，仅返回该账号。390 × 844 窄屏显示正确的筛选条件与单行结果。最终构建后重新加载资源，控制台报错 0 条，预览存在 CSS preload 未使用警告。手动导入三行在原有 46 px 限高下可见裁剪，本轮未做基线几何对照，未将该场景记作复制验收通过。

### 已在 main 基线复现的失败

| 范围 | 复现结果 |
| --- | --- |
| [注册目录与分页查询](../../tests/storage/test_admin_repository.py) | 目录运行中计数预期 1、实际 0。分页查询上界 8、实际 9。 |
| [运行时交接](../../tests/runtime/test_runtime_handoff.py)与[并发配置](../../tests/config/test_concurrency_config.py) | 13 项 Email Butler 夹具用字符串替代 `TableSpec`，3 项 Sentinel 夹具缺少 `diagnostic` 参数。另 2 项因旧 `ACCOUNT_BATCH_WORKERS` 未进入 schema 及预览回退默认值失败。 |
| [注册枚举](../../tests/registration/test_registration_driver_api.py)与 Codex 诊断 | 基线枚举断言缺少已有的 `sentinel_rs`，相应断言已按现行公开枚举校正并回归。未知 Codex 诊断原因写入 issue 的 `reason_code` 问题在两版均复现。 |
| [Flask 路由快照](../../tests/webui/test_route_contract.py) | 固定断言期待 163 条，当前和基线均为 210 条。 |
| [注册页手工验证码](../../frontend/src/features/registration/RegistrationPage.test.ts) | 旧断言只期待提示语，实际还附带 `tone: 'error'`，基线表现一致。 |

## 独立审查与发布状态

各切片独立审查后修正了查询编译器隐式探测、历史邮件布尔值、同源枚举消费、分面缓存、任务归属、集合重跑兼容签名及密码复制在途状态。整分支审查发现停留在其他页时，compact 无法观察目标的终态，全局风险分面可能长期缺少新选项。该 Important 已修正并独立复审关闭。真实动作与列表 owner 的 A/B 合成探针中，受理后一直停在第二页，两版均只提交一次、检查 30 轮，最终风险均为待处理 20、未发现 1；本次含分面的列表读取从基线 32 次降至 4 次（含初始读取），其余走 compact。整组目标在页外时每 10 轮合并补读一次，末轮兜底，单组最多 3 次。沿用 30 轮等待窗口，窗口后才完成的页外结果可在任务中心查看，或刷新列表取得最新分面，不增加常驻后台轮询。存储文档已区分标准启动时准备存储、列表 GET 的只读上下文及冷进程 compact 初始化边界。 [存储架构](../architecture/storage-architecture.md)

实现与最终本地构建产物已纳入本地提交 `faf18890`，交付记录与完成计划另行提交。工作保留在 `codex/project-slimming`；未合并 main、未推送远端、未部署或重启托管服务。浏览器验证使用合成账号、接口及剪贴板，真实注册、邮件扫描和线上业务尚未验收。本次临时预览及独立浏览器会话在验收后关闭。

v9 在旧表增加两列存储生成投影与索引，会重写账号表。当前仅在隔离 schema 验证，现役数据库未执行迁移。未来发布须通过现有双进程发布流程排空活动任务和资源，预留旧表重写窗口，再核验 Worker 和 Web 就绪。 [项目部署入口](../../README.md)
