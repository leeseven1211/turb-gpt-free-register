# 控制台前端

控制台采用单一 Vue 3 + TypeScript SPA 入口（`index.html`、`src/app/main.ts`、`src/app/ConsoleShell.vue`），11 个业务领域模块按需懒加载，覆盖总览、注册、账号、Team、贩卖区、任务中心、批量任务、邮箱、代理、Codex 凭证和配置。[构建入口](index.html) · [Vite 配置](vite.config.ts) · [应用壳层](src/app/) · [页面模块](src/features/) · [API 客户端](src/api/)

## 本地开发与构建

以下 npm 命令在 `frontend/` 目录执行，要求 Node.js 22.12 或更高版本。首次安装依赖后，按用途运行命令。[工程脚本](package.json)

| 用途 | 命令 |
| --- | --- |
| 按锁文件安装依赖 | `npm ci` |
| 启动 Vite，代理 `/api`、`/login`、`/logout`、`/static`、`/favicon.ico` 到本机 8000 端口 | `npm run dev` |
| 校验契约生成物和类型，构建标准 SPA 与 `manifest.json` 到 `webui/static/console/` | `npm run build` |
| 运行单个行为测试文件 | `npm test -- <测试文件路径>` |

## 共用筛选和列表

- [ChoiceSurface](src/components/ChoiceSurface.vue) 在触屏或窄屏上使用底部对话框，在桌面上使用锚定浮层。[FilterPopover](src/components/FilterPopover.vue) 负责列筛选标题、触发器和关闭。业务页持有已提交查询、草稿和选中范围。需要显式应用的筛选只在用户确认时提交，关闭和点遮罩不代替应用。
- [FilterCheckbox](src/components/FilterCheckbox.vue) 让文字、数量和复选框共用同一条选择事件，多选时面板保持打开。[FilterRadio](src/components/FilterRadio.vue) 在指针选择时先发出值变更，再请求收起。键盘切换沿用原生 change。接入时不要在外层重复绑定点选或失焦关闭。
- [配置选择器](src/features/config/ConfigChoicePicker.vue) 用 `keepInput` 预先挂载搜索框。触摸打开时在同一次点击里显示对话框并聚焦输入框。验证时分别检查首次输入、选中后继续搜索、短视口和真实设备的软键盘。
- [MobileListTools](src/components/MobileListTools.vue) 在卡片布局下承接全选本页和列筛选。断点与表头保持一致。全选、半选、禁用及权限由列表提供。Team 的三个列表复用原筛选入口，随断点切换挂载位置。
- [页码分页](src/components/ListPagination.vue) 和 [游标分页](src/components/CursorPagination.vue) 通过 [usePageScroll](src/shared/usePageScroll.ts) 回到所属列表顶部。列表滚动区域使用 `.ui-table-scroll` 或 `data-list-scroll`，短屏外层可标记 `data-list-outer`。同页刷新保留阅读位置。

## 更新生成文件

- OpenAPI 契约变更后运行 `npm run generate:api`，生成 `src/api/*schema.d.ts`。[生成脚本](scripts/generate-api.mjs)
- 错误标签变更后运行 `npm run generate:labels`，更新前端错误与诊断标签 JSON。[标签源](../core/operations/error_labels.py)
- 账号筛选定义变更后运行 `npm run generate:account-filters`，更新 `src/generated/account-filter-metadata.json`。[字段源](../contracts/account_filters.py)

## 样式与设计令牌

全局设计令牌定义于 [tokens.css](src/styles/tokens.css)，壳层和基础样式位于 [src/styles/shell/](src/styles/shell.css) 与 [src/styles/foundation/](src/styles/foundation.css)，由 [styles/index.css](src/styles/index.css) 统一接入 Vite 打包；`config` 与 `bulk` 等领域样式随各自懒加载模块按需分块。字体文件由 [静态字体](../webui/static/fonts/archivo-variable.woff2) 以 `/static/fonts/archivo-variable.woff2` 根相对路径提供。

## 任务中心合成预览

从项目根目录运行 `python tools/diagnostics/preview_task_center.py --port 8017`，然后打开 [本机预览](http://127.0.0.1:8017)。预览使用内存任务数据和已构建的 `webui/static/console/` 页面资源。[预览脚本](../tools/diagnostics/preview_task_center.py)

项目开发和选测规则见[根目录 AGENTS.md](../AGENTS.md)。
