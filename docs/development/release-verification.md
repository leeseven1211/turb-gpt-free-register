# 发布与验证

先按[项目选测规则](../../AGENTS.md#按影响选测)选择受影响的用例。以下命令从仓库根目录执行。

## 本地命令

| 用途 | 例子 |
| --- | --- |
| Python 定向测试 | `python tools/test_isolated.py --profile all -- tests/config/test_config_schema.py -q` |
| Vue 组件测试 | `npm --prefix frontend test -- src/features/bulk/BulkPageShell.test.ts` |
| 页面入口测试 | `npm --prefix frontend test -- src/features/bulk/bulkEntry.test.ts` |
| 前端构建 | `npm --prefix frontend run build` |
| 检查待提交内容 | `git status --short`、`git diff --check`、`git diff --cached --check` |

Python 入口从进程环境读取独立测试库 `DATABASE_URL`，验证回环地址、库名与 `test_` schema，禁用项目 dotenv。未指定 schema 时自动生成。`default` 只选普通用例，`extended` 只选扩展用例，`all` 包含指定范围内的两类用例。路径、用例节点和 `-k` 继续生效。[隔离入口](../../tools/test_isolated.py) · [profile 定义](../../tools/test_profiles.py)

## 当前 CI

push 和 pull request 触发下列作业。[工作流配置](../../.github/workflows/ci.yml)

| 作业 | 实际执行范围 |
| --- | --- |
| `test` | 依赖锁和 `pip check`、Ruff、无指定路径的 `default`、以 `all` 单独运行的发布内容、页面产物、账号统计和任务查询契约测试 |
| `postgres-extended` | PostgreSQL 16 隔离库，分四组指定路径执行 `extended` |
| `frontend` | 配置了错误标签用例、`npm run check`、Node 桥接命令、`npm run build` 及产物核对。当前 `tests/*/test_*.cjs` 匹配 0 个仓库文件，不能据此记为桥接测试已执行 |

## 部署后

服务 PID、Git SHA、端口、就绪检查和回退按[部署后验收与回退](../deployment/operations.md#部署后验收与回退)执行。
