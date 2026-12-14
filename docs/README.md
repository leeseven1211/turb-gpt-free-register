# 模块与运维文档

项目概览和首次运行见[项目 README](../README.md)。开发与重构规则见[根目录 AGENTS.md](../AGENTS.md)。

## 应用与数据

| 模块 | 查阅内容 |
| --- | --- |
| Web、Worker、CLI、WebUI | [运行入口与列表调用链](architecture/current-architecture.md) · [前端构建与本地预览](../frontend/README.md) |
| 账号、Team 与贩卖区 | [账号与贩卖区范围](architecture/business-logic.md#账号与贩卖区) · [ChatGPT Token 保存与状态](architecture/business-logic.md#chatgpt-token-保存与当前状态) · [Codex 授权与同步](architecture/business-logic.md#codex-授权与远端同步) · [Team 成员与邀请](architecture/business-logic.md#team-成员与邀请) |
| 邮箱、批量任务与任务中心 | [邮箱库存与服务归属](architecture/business-logic.md#邮箱库存与服务归属) · [批量任务与报告](architecture/business-logic.md#批量任务与报告) · [任务观测与错误分类](architecture/business-logic.md#任务观测与错误分类) |
| PostgreSQL 与功能入口 | [存储模型](architecture/storage-architecture.md) · [功能链路与测试地图](architecture/functional-map.md) · [结构化地图](architecture/functional-map.json) |

## 验证、部署与排查

| 用途 | 手册 |
| --- | --- |
| 执行测试、核验发布结果 | [验证命令与运行时验收](development/release-verification.md) |
| 本地与 Oracle 部署、回退、索引维护 | [部署与运维](deployment/operations.md) · [数据库索引](deployment/database-indexes.md) |
| 核对协议会话与浏览器记录 | [HAR 排查参考](reference/protocol-fingerprint-har-analysis.md) |

历史方案和报告可用 `git ls-tree -r --name-only 25bfc30d docs/` 查找，再用 `git show 25bfc30d:<原路径>` 读取。
