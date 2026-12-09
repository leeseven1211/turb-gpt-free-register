# 任务记录、日志与总览数据日实施计划

**目标：** 实施已确认的[设计](../specs/2026-12-09-task-observation-design.md)，完成定向验证后将本轮差异合回原工作区。

## 全局约束

- 独立工作区 /Users/lihongwei/.codex/worktrees/task-observation-20261209/turb-gpt-free-register。
- 基线树 f9d63d153ff6355df8a0ab13280f544f3fd07db8 包含上轮及用户已有改动；本轮 review 以它为基准。
- 中文文案；禁止 rm -r；不泄露凭据；仅独立 turb_test / test_ schema。
- 不修改注册执行行为，不提交、推送、部署。各任务文件所有权分开，共享 OpenAPI、生成类型、README 和构建由主代理处理。

## Task 1 总览数据日

拥有 core/storage/registration/analytics.py、webui/routes/dashboard.py、frontend/src/api/dashboard.ts、frontend/src/features/dashboard/ 及对应测试。
实现 recent_data_days 模式、动态轮询和实际日期集合汇总。验证稀疏跨月/跨年、空库、不足 N 天、北京跨日、归档/无优惠/待确认、自定义区间、迟到响应。

## Task 2 阶段投影与展示

拥有 core/operations/progress.py、stages.py、frontend/src/features/tasks/detail/TaskProgress.vue、flowPresentation.ts 及阶段纯函数测试。
纠正巡检模板和销售适用节点；用同执行证据区分业务完成与记录缺口，新增可选 record_status / record_gaps（步骤 ID、中文原因）并在卡片显示。保留原子阶段状态/事件/时间，不扩大历史推断。给出全部模板覆盖清单。

## Task 3 诊断上报

拥有各业务执行器中的诊断上报（巡检、销售、Team 等），及对应 handler 回归；不改 Task 2 文件。
逐类检查真实入口，修复实际函数返回/回执确认边界的漏开始/漏结束。涉及注册仅增诊断信息，主流程受保护。每项修改证明请求、分支与业务结果不变。

## Task 4 日志后端

拥有 core/operations/run_log.py、新日志辅助模块、core/storage/operations/store.py 的日志读取/导出段、webui/routes/operations.py 的日志路由段及相关测试。
API: logs 支持 cursor（向后）或 before（向前）、stage、q、limit；返回原 items/next_cursor/has_more/available 加 start_cursor/end_cursor/has_before/has_after/size/unavailable_reason。新增 /logs/download?format=text|jsonl，支持同样 stage/q。先跑长行/尾页/前页/过滤/长正文失败回归，再实现；只在完整换行边界推进游标，保持有界内存。

## Task 5 日志归档

拥有 core/storage/operations/history.py、core/operations/retention.py、可选独立归档日志辅助模块与对应测试；不改 run_log.py。
在现有 gzip 归档内流式保留日志正文与 manifest，校验归档和文件版本后删除；明确缺失状态；部分事件归档不重复打包全文。保持旧回执/归档结构兼容。

## Task 6 日志前端与整合

主代理拥有 TaskDetail.vue、useTaskDetail.ts、detail.css、api/tasks.ts、OpenAPI、生成类型、README 和预览夹具。
实现文本/完整原始记录、服务端 q/stage、向前/向后加载、范围/截断提示及下载。同步 Task 2/4 契约，逐项独立 review 后集成。

## 验证与交付

- [x] 各任务先验证有效失败，再实施并通过直接相关回归。
- [x] 每个独立部分 review，修复问题后全局 review。
- [x] 生成 API 类型、npm --prefix frontend run build、文档链接与 diff 检查。
- [x] 使用内存合成预览进行真实浏览器桌面/窄屏交互验收，不连接生产业务。
- [x] 仅把基线树之后的本轮差异合回原工作区；保留原目录并行修改。

## 执行记录

- 日志前端：两个详情文件 46 项回归及类型检查通过；独立 review 发现的请求状态、前插 key、旧滚动和不可用原因问题已修复。
- 集成约定：日志消息先完整脱敏再以 8000 字符分段，包含 capture_id/part/parts；字段裁剪返回 truncations。
- 归档约定：日志正文流式分块进入原 gzip，附 Run 关联与校验凭证；旧回执不再授权删除没有正文归档的在线日志。

- 最终阶段投影定向回归 312 项、36 个子用例通过；终态没有开始证据时不补造开始时间与 0ms。
- 前端整合 122 项通过，构建通过；各分项及最终独立 review 无剩余阻断。
