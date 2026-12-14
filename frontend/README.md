# 控制台前端

控制台使用 Vue 3、TypeScript 和 Vite。11 个入口覆盖总览、注册、账号、Team、贩卖区、任务中心、批量任务、邮箱、代理、Codex 凭证和配置。[入口与输出目录](vite.config.ts) · [页面模块](src/features/) · [API 客户端](src/api/)

## 本地开发与构建

以下 npm 命令在 `frontend/` 目录执行，要求 Node.js 22.12 或更高版本。首次安装依赖后，按用途运行命令。[工程脚本](package.json)

| 用途 | 命令 |
| --- | --- |
| 按锁文件安装依赖 | `npm ci` |
| 启动 Vite，代理 `/api` 和 `/static` 到本机 8000 端口 | `npm run dev` |
| 校验契约生成物、经典宿主资源和类型，构建到 `webui/static/task-center/` | `npm run build` |
| 运行单个行为测试文件 | `npm test -- <测试文件路径>` |

## 共用筛选和列表

- [ChoiceSurface](src/components/ChoiceSurface.vue) 在触屏或窄屏上使用底部对话框，在桌面上使用锚定浮层。[FilterPopover](src/components/FilterPopover.vue) 负责列筛选标题、触发器和关闭。业务页持有已提交查询、草稿和选中范围。需要显式应用的筛选只在用户确认时提交，关闭和点遮罩不代替应用。
- [FilterCheckbox](src/components/FilterCheckbox.vue) 让文字、数量和复选框共用同一条选择事件，多选时面板保持打开。[FilterRadio](src/components/FilterRadio.vue) 在指针选择时先发出值变更，再请求收起。键盘切换沿用原生 change。接入时不要在外层重复绑定点选或失焦关闭。
- [配置选择器](src/features/config/ConfigChoicePicker.vue) 用 `keepInput` 预先挂载搜索框。触摸打开时在同一次点击里显示对话框并聚焦输入框。验证时分别检查首次输入、选中后继续搜索、短视口和真实设备的软键盘。
- [MobileListTools](src/components/MobileListTools.vue) 在卡片布局下承接全选本页和列筛选。断点与表头保持一致。全选、半选、禁用及权限由列表提供。Team 的三个列表复用原筛选入口，随断点切换挂载位置。
- [页码分页](src/components/ListPagination.vue) 和 [游标分页](src/components/CursorPagination.vue) 通过 [usePageScroll](src/shared/usePageScroll.ts) 回到所属列表顶部。列表滚动区域使用 `.ui-table-scroll` 或 `data-list-scroll`，短屏外层可标记 `data-list-outer`。同页刷新保留阅读位置。

## 更新生成文件

- OpenAPI 契约变更后运行 `npm run generate:api`，生成 `src/api/*schema.d.ts`。[生成脚本](scripts/generate-api.mjs)
- 错误标签变更后运行 `npm run generate:labels`，更新前端错误标签 JSON。[标签源](../core/operations/error_labels.py)
- 账号筛选定义变更后运行 `npm run generate:account-filters`，更新 Vue 与外壳查询适配器共用的元数据。[字段源](../contracts/account_filters.py)

## 经典宿主样式

经典宿主样式按清单顺序拼接。清单键列出 `webui/static/css/` 下提交的生成产物。修改 `asset_sources/css/` 分片后，从 `frontend/` 运行 `npm run generate:classic-assets` 并提交分片和产物。资源中的相对 URL 以产物所在目录为基准。 `npm run build` 和 `npm run check` 都核对产物与分片的一致性。 [拼接清单](asset_sources/manifest.json) · [生成脚本](scripts/generate_classic_assets.py)

## 任务中心合成预览

从项目根目录运行 `python tools/diagnostics/preview_task_center.py --port 8017`，然后打开 [本机预览](http://127.0.0.1:8017)。预览使用内存任务数据和已构建的页面资源。[预览脚本](../tools/diagnostics/preview_task_center.py)

项目开发和选测规则见[根目录 AGENTS.md](../AGENTS.md)。
