# 存储边界契约

`reviewed_api.json` 保存已审查的模块和符号；`public_api.json` 是可重复生成产物，按模块和符号登记当前领域查询、命令及返回值辅助函数，不授予底层连接、SQL、模型、行表能力。新增公开业务 API 必须审阅其输入输出与实现归属，再登记符号。受信任旧算法读取当前公开登记，并核对每个符号确实在对应存储模块定义或从非底层存储模块显式重导出；不得登记驱动、行表和不存在的符号。登记不影响驱动、通用行表、SQL 和句柄规则。

必要兼容符号为 `core.db`、`core.operation_task_store`、`core.account_task_store` 等现存模块转发。只保留历史领域符号和模块身份，调用旧兼容模块也产生精确历史命中，新增调用禁止，`record_store`、`records`、`postgres` 等兼容名不豁免底层能力。`contracts.py` 保存兼容模块和底层符号分类。

内部专用实现归 `core/storage/`（池、迁移、原生 PG 查询、事务锁）、`tests/storage_support/`（隔离测试准备和断言）、`native/sentinel-rs/src/flow/store.rs`（原生本地交付 SQLite）。后者仅为交付库；禁止作为业务事实来源。工具和普通测试目录没有文件级豁免。迁移期的历史违规逐项保存在 `baseline.json`，不是公开契约。

`baseline.json` 仅含位置、函数、分类、SHA-256 语法指纹和次数，不保存源码、SQL 或实参。首次基线须独立逐项复审；正常 CLI 不提供初始化或扩大选项。清理后从仓库根运行：

```bash
python tools/ci/check_storage_access.py --root . --shrink-baseline
python tools/ci/check_storage_access.py --root .
```

缩减以当前精确命中为依据，遇到新增、移动、改写、复制先失败且不写文件。保留清理条目也失败，避免复发宽限。跨步骤在每批业务迁移完成后执行该命令并提交差异。清零后基线保留空 `entries` 作为迁移完成证明；经独立审查后删除历史文件并使用 `--strict`，保留扫描器且以零命中作为门禁。受信任版本已经没有基线时，CI 自动显式进入严格零命中模式；普通命令丢失基线依旧失败。

首次分支 push 的全零 before 和手动运行都使用远端默认分支提交，PR 使用目标分支 SHA，普通 push 使用有效 before。CI 从事件的受信任前置提交导出原检查器，对完整当前工作区扫描，并禁止当前基线相对受信任版本扩大。首次引入须独立审阅基线和检查器；受信任提交尚无门禁时，用新检查器扫描 Git 对象中的该版旧源码重建命中上限，当前基线只能为其子集，不能以工作树或总数初始化。检查器变更需先由旧检查器通过，再独立审阅新正反例及命中差异；新规则额外识别的存量不得借普通缩减初始化。

静态分析无法证明任意动态 Python 的运行语义。动态插件加载本身不等于数据库能力；动态模块随后 connect/Session/execute 等数据库能力及数据库对象动态属性访问明确报错；变更还须审阅返回对象与集成回归。诊断不输出源码或实参。

## 公开目录维护

从仓库根运行 `python tools/ci/generate_storage_api.py --root .` 核对确定性产物；审阅 `reviewed_api.json` 的新增业务接口后运行 `python tools/ci/generate_storage_api.py --root . --write`。新增接口按业务参数、已加载返回值和实际会话归属审阅，不能把原始连接工厂改名登记。已删除或暴露能力的旧符号可用 `--prune --write` 逐项报告并剔除产物，再审阅并同步源目录；不自动发现或接受所有存储函数。扫描器核对源目录与生成产物，错误包含模块/符号/原因，禁止仅回显不透明 ValueError。

唯一测试启动特例是 `tools/test_isolated.py` 对 `tests.storage_support.isolated_probe.probe_database` 的精确调用。其他生产或工具模块不得导入支撑层，也不能经 `tools.test_isolated._probe_database` 旧入口绕行；无数据库能力的隔离参数校验与启动编排可复用；测试启动器中的其他访问仍受全部规则约束。
