# 发布与验证

先执行[存储边界检查](#存储边界检查)，通过后按[项目选测规则](../../AGENTS.md#按影响选测)选择受影响的用例。以下命令从仓库根目录执行。

## 本地命令

| 用途 | 例子 |
| --- | --- |
| Python 定向测试 | `python tools/test_isolated.py --profile all -- tests/config/test_config_schema.py -q` |
| Vue 组件测试 | `npm --prefix frontend test -- src/features/bulk/BulkPageShell.test.ts` |
| 页面入口测试 | `npm --prefix frontend test -- src/features/bulk/bulkEntry.test.ts` |
| 前端构建 | `npm --prefix frontend run build` |
| 存储边界（无项目依赖） | `python -B tools/ci/check_storage_access.py --root . --strict` |
| 文档标题、链接与锚点 | `python tools/ci/check_docs.py` |
| 检查待提交内容 | `git status --short`、`git diff --check`、`git diff --cached --check` |

Python 入口从进程环境读取独立测试库 `DATABASE_URL`，验证回环地址、库名与 `test_` schema，禁用项目 dotenv。未指定 schema 时自动生成。`default` 只选普通用例，`extended` 只选扩展用例，`all` 包含指定范围内的两类用例。路径、用例节点和 `-k` 继续生效。[隔离入口](../../tools/test_isolated.py) · [profile 定义](../../tools/test_profiles.py)

先用路径或节点限定范围，再用 profile 选其中的用例。两类都需要时只执行一次 `--profile all`。例如查询类的 `test_lookup_by_email_is_case_insensitive` 属于扩展用例，单独指定节点但沿用 `default` 仍会被过滤。可用下面的命令验证这个节点。

```sh
python tools/test_isolated.py --profile all -- tests/storage/test_record_store.py::QueryTests::test_lookup_by_email_is_case_insensitive -q
```

需要定位启动耗时时，在 `--` 前加 `--timing`。例如 `python tools/test_isolated.py --timing --profile all -- tests/tools/test_test_profiles.py -q`。每次会在本工作树的 `logs/run/diagnostics/validation/<run_id>.json` 写入一份私有回执，默认不写。标准输出和退出码沿用原命令。写入失败只在标准错误提示。

回执的 `scan_ms`、`probe_ms` 和 `pytest_process_ms` 分别记录环境键扫描、探库和 pytest 子进程耗时。未执行的阶段为 `null`，未启用排队时 `queue_ms` 为 0。`total_ms` 已包含各阶段，不能重复相加。用 `status` 和 `exit_code` 区分仅校验、拒绝连接、执行失败与完成。回执不保存环境值、连接或原始命令。

### 重复测试报告

加上 `--timing` 后，回执还会记录起止毫秒、Git 提交、脏状态，以及按顺序生成的测试节点与筛选条件摘要。下面的命令只读取回执。默认读取本工作树，也可以在命令后传入多个工作树的回执目录。

```sh
python -m tools.local_validation.overlap
```

- `starts` 按运行标识去重，只统计进入 pytest 阶段的请求。`timed` 是有可靠时间区间的条数。`concurrent_ms` 是至少两个入口同时运行的时间并集，含准备和排队时间。`blocking_ms` 保持未知，回执无法证明主线等待或可节省时长。
- 只在起止均干净且 Git 提交相同、profile 与过滤条件相同时比较。筛选摘要包含 `SETTLEMENT_DB_TESTS` 是否启用。明确文件和节点按前缀判交集，顺序不同只报范围重叠。旧回执、脏工作树、未知参数、空收集和中断等计入 `unknown`，损坏的回执单列 `invalid`。
- 每次发起至多关联一条前次运行。优先比较最近的同序同范围请求，区分重复成功 `repeat`、先绿后红 `green_then_red`、失败复测 `retry` 和并发启动 `concurrent`，其余有交集的记为 `scope_overlap`。报告没有核对依赖、实际收集结果或运行中的文件变化，不能据此复用成功、自动合并或跳测。停止分析时直接停用报告命令。

### 本地环境键扫描

在 `--` 前加 `--env-index compare`，对照原始扫描与索引的完整键集合，实际隔离仍采用原结果。比对结果写入标准错误。确认一致后，可在同一工作树使用 `--env-index use`。省略选项或指定 `--env-index off` 会直接全扫。示例命令如下。

```sh
python tools/test_isolated.py --timing --env-index compare --profile all -- tests/tools/test_test_profiles.py -q
python tools/test_isolated.py --timing --env-index use --profile all -- tests/tools/test_test_profiles.py -q
```

本机私有索引位于 `~/.cache/turb-validation/`，按工作树分区，记录源码相对路径、摘要、规则版本和变量名，不保存环境值或测试结果。每次重新枚举、核对内容并按当前进程环境构建隔离环境。索引不可用时退回完整扫描。源码解析失败仍中止。若比对不一致，保留诊断信息，改回 off 重新验证相关范围。

### 本机 PostgreSQL 测试调度

在 macOS 等支持文件锁的本机系统上，按需添加 `--local-schedule`。同一系统用户的各个工作树按测试库端口共用名额，只管理显式启用该选项的命令。默认关闭，`--dry-run` 不排队。试行时可配合 `--timing` 查看 `resource` 和 `queue_ms`。

```sh
python tools/test_isolated.py --local-schedule --timing --profile all -- tests/storage/test_record_store.py::QueryTests tests/storage/test_record_store.py::PartialUpdateTests -q
```

| 资源类型 | 试行范围 | 并发约束 |
| --- | --- | --- |
| offline | 已确认的隔离替身和 profile 规则测试 | 保留探库，运行时不占数据库名额 |
| normal | 上例两个测试类及其节点 | 最多 3 组，含重型组 |
| heavy | `tests/storage/test_orm_transactions.py` | 最多 2 组，同时占用普通名额 |
| exclusive | 在线索引、结算恢复、未知范围、目录或不明插件 | 等其他受管数据库组退出，独占 3 个名额 |

连接端口优先取显式值，其次取 `PGPORT`，最后使用 5432。受管命令拒绝无法确认目标的 libpq service。混合范围取最严格级别，不因 `-k` 或 profile 放宽。排队先到先服务，等待期间可取消。测试进程继承名额，父进程异常退出也不会让尚在运行的 pytest 提前释放名额。禁止嵌套启动受管测试。锁目录 `~/.turb-validation-locks` 必须由本人私有，运行中不要移动或删除锁文件。若无法安全加锁，先核对权限和正在运行的进程。回退时等受管测试全部结束，再省略该选项并手工串行安排重测。

### PostgreSQL 夹具试验

`tests/storage/test_fixture_trial.py` 只在本测试类新建的独立 schema 中对照普通行读写。先执行正式初始化。对照轮沿用全表清空、缓存复位和强制初始化，试验轮校验表清单与迁移版本，保留迁移记录，清空其余表并复位所属序列和独立观测序列。两条路径都隔离导出，检查进度和集合缓存、异常重跑及后台写入。用下面的命令查看逐轮清理、初始化和整轮耗时。

```sh
python tools/test_isolated.py --local-schedule --profile all -- tests/storage/test_fixture_trial.py -q -s
```

计时只覆盖该场景，首次建表准备及测试类退出不计入逐轮时间。试验仅协调自己持有的后台写入，不能据此放宽通用夹具、迁移、并发、结算恢复或显式初始化用例的重置要求。停止试验时沿用原有用例即可。独占核对结算恢复时，确认其他未受管测试已经结束，再单独运行下列命令，并核对实际收集数。

```sh
SETTLEMENT_DB_TESTS=1 python tools/test_isolated.py --local-schedule --profile all -- tests/operations/test_settlement_recovery_postgres.py -q
```

### 隔离环境与前端依赖

数据库用例复用 `PostgresTestCase`：每个类使用临时 schema，逐用例清表时同步复位行表、注册迁移和任务进度缓存。真实建数、锁、SQL 观测及独立数据库断言归 `tests/storage_support/`，普通测试通过有限场景接口编排；详见[测试数据归属](../architecture/storage-architecture.md#工具ci-与测试数据归属)。创建后台许可释放器的 CLI 用例须在退出前通过已有 `LegacyReleaseFixture` 等待自己创建的许可与线程归零，不能依靠后续用例清理。拆分测试文件时保留原用例与 profile；继承 PostgreSQL 基类的用例自动归入 `extended`，按路径分类的离线用例须同步登记。

正式前端产物在工作副本自身安装的 `frontend/node_modules` 下构建，依赖使用 `npm --prefix frontend ci` 准备。当前为标准 Vite SPA 构建，输出带有内容哈希的产物与 `webui/static/console/manifest.json`；跨工作副本复用的依赖软链接可能改变产物哈希，导致 CI 重建校验失败。

## 存储边界检查

所有变更（含纯文档）在选测前执行标准库存储检查器，扫描当前工作区新增源码及嵌入命令，工具与普通测试同样受约束。运行 `python -B tools/ci/check_storage_access.py --root . --strict`，要求零命中，不使用历史基线或缩减模式。诊断只给文件、行号、限定函数、规则和不可逆指纹。

公开领域API、纯元数据、有限工作单元和兼容模块同一函数的准确映射见[边界契约](../../tools/ci/storage_access/README.md)。用 `python -B tools/ci/generate_storage_api.py --root .` 核对已审查目录与生成产物。新增接口必须先核验业务参数、返回值、回调和会话归属，再登记并生成；不能将原始连接包装或泛化SQL能力登记为普通接口。

CI的 `plan/storage` 无条件从可信Git版本取检查器：PR取目标分支，普通push取有效before，新分支全零before与手动运行取远端默认分支；首次引入直接严格检查当前完整工作区。初次规则、公开目录和算法调整均须独立复核。测试中的纯内存替身、mock和离线断言按来源证据识别，真实数据库准备和独立断言仍限 `tests/storage_support/`。静态检查不能替代隔离集成回归和真实业务验收。

专用 SQL 登记更新采用两次提交、独立审查的流程，不能在待审工作树中自行批准新登记：

1. 先审查拟变更的源码、登记内容与回归证据。第一提交只加入 `tools/ci/storage_access/next_registry.sha256`，单行内容为当前 `special_sql_operations.json` 原始字节的 SHA256、一个空格、拟采用登记原始字节的 SHA256，可带一个末尾换行；该提交保持源码和现有登记不变，并先通过独立审查进入可信基准。
2. 第二提交提交已审查的源码和新登记。门禁只从 `--trusted-ref` 读取上述摘要文件，要求可信现有登记和工作树新登记的原始字节分别精确匹配两个摘要，才把新登记复制到临时检查器目录。扫描器源码仍来自可信旧版，并继续校验登记格式、操作指纹、拥有函数、遗漏登记与全部存储边界；摘要匹配本身不能放行源码缺陷。
3. 第二提交同时删除已用的摘要文件；本轮门禁仍从第一提交读取预审摘要。后续可信基准已包含新登记，旧摘要的起始摘要不能授权下一次迁移；下一次登记变更重新独立预审。仓库默认不保留授权文件。

本地复核可从仓库根目录执行 `python -B tools/ci/run_storage_guard.py --root . --trusted-ref <独立审查后的第一提交>`。工作树自行新增或修改摘要文件不会获得授权，登记字节、源码指纹或旧登记不匹配均失败；首次引入检查器仍要求完整工作树零命中。

## 当前 CI 策略

[工作流](../../.github/workflows/ci.yml)保留 push 和 pull request，新增无输入项的 `workflow_dispatch`，手动运行始终检查完整 Python、前端与文档。计划作业获取完整 Git 历史，通过事件参数区分差异策略：push 使用推送前后提交，非快进推送保守回退完整检查；PR 使用目标分支与来源提交的共同祖先计算差异。实际测试库存、文档检查、构建与测试目录统一检出 `github.sha`；PR 上该值是 GitHub 合并提交，保留对合并结果的集成覆盖。选择与执行只需仓库只读权限，不触发发版或部署。

[选择器](../../tools/ci/select_tests.py)和[影响映射](../../tools/ci/policy.py)使用标准库生成 `mode`、原因、三个检查开关、Python 矩阵、前端目标及受影响文档路径。规则如下：

| 变更范围 | 检查范围 |
| --- | --- |
| 仅 Markdown | 核对全部已跟踪 Markdown 的本地链接、锚点与空标题；不安装 Python 或前端依赖 |
| 已登记的前端领域或入口 | 对应领域及已查证的跨领域调用方、API 导出消费者的现存 Vitest 用例，加完整前端构建一次 |
| 已登记的后端领域 | 本领域、相邻调用方及架构/契约目录的 Python 用例；具体关系以影响映射为准 |
| Python `test_*.py` 文件 | 该测试所属目录中的普通与扩展用例；静态导入链显示跨领域复用时回退完整检查，共享测试辅助与分类入口同样扩大范围 |
| 共享接口、后端配置、依赖锁、CI 自身或其他未登记路径 | 完整 Python、前端与文档检查 |
| 基线缺失、历史不可用、空差异或无法找到有效领域目标 | 保守回退完整检查；完整范围仍无有效目标时明确失败 |

重命名同时纳入旧、新路径，删除使用旧路径判断影响；执行目标取当前仍有效的测试路径。账号与任务领域还覆盖批量、注册等已查证的运行时消费者；账号动作、配置样式和已识别页面产物同时覆盖读取其源码或产物的 Python 用例。前端同时执行现有源码分层门禁，已登记 `core` 领域同时执行历史根文件引用守卫。必需的消费者或源码门禁缺失、为空时回退完整检查。Vitest 目标按当前 `src/**/*.test.ts` 核对。领域映射不意味着任意单页都可缩小范围，未登记路径会扩大检查。

| 作业 | 执行条件与职责 |
| --- | --- |
| `plan` | 每次先执行无条件存储边界检查，再输出选择结果；`docs_enabled` 为真时执行无依赖文档检查器，不访问网络，并以 `docs_checked` 输出该步骤的实际结果 |
| `checks` | `python_enabled` 为真时安装已审查依赖锁，单次核对锁元数据、`pip check` 和 Ruff |
| `postgres-extended` | `python_enabled` 为真时展开动态矩阵，保留原作业 ID；每组使用 PostgreSQL 16 独立 CI 库与 `test_ci` schema，经隔离入口以 `all` 一次覆盖目标内的普通、扩展用例 |
| `frontend` | `frontend_enabled` 为真时只运行选中的 Vitest 目标，再完整 `build` 一次；构建包含生成契约、元数据与类型核对，随后核对已提交页面产物、未跟踪产物及既有生成契约差异 |
| `test` | 保留稳定的汇总检查名，并使用 `always()` 等待上游；验证模式、三类布尔开关及至少一类检查被选中，文档模式只含文档、完整模式须全选；计划失败、选中文档未实际成功、必需作业失败或被跳过均失败，只有未选中的作业允许跳过 |

前端不再串联 `npm run check` 与 `build` 重复执行生成检查和类型检查，也不运行零匹配的 `tests/*/test_*.cjs` 命令。页面桥接由现存 Vitest 用例承接；选中全套时覆盖整个 `frontend/src` 测试树。

`registration-codex` 分组在测试前安装 Playwright Chromium 及系统依赖，供真实 DOM 用例使用；其他分组不重复安装。

以上是当前源码定义的策略。远端 CI 是否通过及实际耗时，须以推送或手动运行后的 GitHub Actions 回执确认；本地选测或构建结果不能代替远端执行记录。

### 本地预览与执行选择结果

以下命令从仓库根目录执行，使用项目 Python 环境；`BASE_SHA`、`HEAD_SHA` 为待比较的已提交版本。预览不执行测试，也不读取未提交改动；加 `--full` 可强制完整选择。

```bash
python tools/ci/select_tests.py --root . --base "$BASE_SHA" --head "$HEAD_SHA" --event push --output /tmp/turb-ci-selection.json
python tools/ci/run_tests.py --suite python --targets '["tests/config"]'
python tools/ci/run_tests.py --suite frontend --targets '["src/features/bulk"]'
```

执行器接收 JSON 路径数组，不通过 shell 拆词；空数组、越界、不存在或零匹配路径会失败，测试子进程的失败退出码保留。Python 执行仍须提供前述安全测试库环境。选择器的 `--event` 默认为 `push`，复现 PR 差异时改用 `pull_request`；此参数只决定比较方式，测试库存仍取当前检出目录。工作流的比较提交、事件、手动标志和目标 JSON 均通过环境变量传递。

## 部署后

服务 PID、Git SHA、端口、就绪检查和回退按[部署后验收与回退](../deployment/operations.md#部署后验收与回退)执行。
