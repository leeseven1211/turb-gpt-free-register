# 控制台前端

控制台使用 Vue 3、TypeScript 和 Vite。11 个入口覆盖总览、注册、账号、Team、贩卖区、任务中心、批量任务、邮箱、代理、Codex 凭证和配置。[入口与输出目录](vite.config.ts) · [页面模块](src/features/) · [API 客户端](src/api/)

## 本地开发与构建

以下 npm 命令在 `frontend/` 目录执行，要求 Node.js 22.12 或更高版本。首次安装依赖后，按用途运行命令。[工程脚本](package.json)

| 用途 | 命令 |
| --- | --- |
| 按锁文件安装依赖 | `npm ci` |
| 启动 Vite，代理 `/api` 和 `/static` 到本机 8000 端口 | `npm run dev` |
| 校验契约生成物和类型，构建到 `webui/static/task-center/` | `npm run build` |
| 运行单个行为测试文件 | `npm test -- <测试文件路径>` |

## 更新生成文件

- OpenAPI 契约变更后运行 `npm run generate:api`，生成 `src/api/*schema.d.ts`。[生成脚本](scripts/generate-api.mjs)
- 错误标签变更后运行 `npm run generate:labels`，更新前端错误标签 JSON。[标签源](../core/operations/error_labels.py)
- 账号筛选定义变更后运行 `npm run generate:account-filters`，更新 Vue 与外壳查询适配器共用的元数据。[字段源](../contracts/account_filters.py)

## 任务中心合成预览

从项目根目录运行 `python tools/diagnostics/preview_task_center.py --port 8017`，然后打开 [本机预览](http://127.0.0.1:8017)。预览使用内存任务数据和已构建的页面资源。[预览脚本](../tools/diagnostics/preview_task_center.py)

项目开发和选测规则见[根目录 AGENTS.md](../AGENTS.md)。
