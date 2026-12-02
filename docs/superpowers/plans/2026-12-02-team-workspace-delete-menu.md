# Team 工作区删除与操作菜单修复实施计划

**目标**：Team 管理提供手动删除工作区入口，修复三个点菜单被后续表格行遮挡的问题，合并 main 并部署本地。

**设计**：删除仅移除本系统中的工作区及其管理关联，保留托管账号、远端工作区和通用任务历史。现有 Team 写接口统一幂等约定继续适用；删除采用当前 revision，活跃任务不能在删除过程中继续写回失效关联。菜单使用现有 Reka PopoverPortal，保留固定操作列和横向滚动。

**技术栈**：PostgreSQL、Flask、Vue 3、TypeScript、Reka UI。

## 全局约束

- 不修改注册主链路，不推送远端、不部署 Oracle。
- 存储变更在本隔离 worktree 内实现，测试使用独立测试库及 test_ schema。
- 中文界面及错误文案；不执行 rm -r 或 rm -rf；保留已有修改。
- 发布前 review 并提交构建产物，部署使用 tools/deploy.py local。

## 任务 1：本地删除接口

**文件**：core/storage/teams/、core/teams/、webui/routes/teams.py、contracts/teams.openapi.json、tests/teams/。

**接口**：DELETE /api/teams/{team_id}，JSON {expected_revision: number}，沿用 Idempotency-Key；返回 {ok:true,data:{team_id:string,deleted:true}}。

- [x] 先补隔离测试并确认失败：级联清理仅当前工作区、账号与其他工作区保留、未知 Team、版本冲突、活跃任务、幂等重发。
- [x] 在现有事务边界实现关联清理与受理并发保护，不调用远端；任务中心重跑已删除 Team 返回明确 team_not_found。
- [x] 更新严格输入校验、OpenAPI 与接口测试，重新生成 Team 类型。
- [x] 直接相关 Python 测试通过：194 passed，15 subtests passed。

## 任务 2：前端入口及浮层

**文件**：frontend/src/api/teams.ts、frontend/src/features/teams/TeamsListView.vue、TeamDeleteModal.vue、teams.css 及对应测试。

**接口**：TeamsApi.deleteTeam(teamId, {expected_revision}, signal?) 返回 {team_id,deleted:true}；列表内部管理删除弹窗，成功后清除该项选择并刷新列表、修正空页。

- [x] 先补 API 和组件回归测试，确认缺失入口及能力导致失败。
- [x] 菜单改为 PopoverPortal，保留已有动作；支持关闭、Escape、键盘聚焦和视口避让。
- [x] 增加红色删除入口、工作区名称和影响范围确认、提交防重入、失败保留确认框、旧回包隔离。
- [x] 删除成功后通知并刷新；菜单在翻页、滚动、隐藏及目标消失时关闭。
- [x] 运行直接相关前端测试并执行 npm --prefix frontend run build。

## 任务 3：review、合并、部署验收

- [ ] 独立 review 已完成，复审确认三项重要问题及危险色样式均已修复；测试完成后提交并合并 main。
- [ ] 只读核对活跃任务与资源，使用统一 local 入口预览、部署、核验。
- [ ] 核对双角色 PID、cwd、SHA、健康和本次日志。
- [ ] 在真实浏览器验收菜单跨行、末行与窄屏避让，验收删除确认及取消；实际删除仅操作隔离测试数据。

## Review 重点

1. 删除与受理或人工重跑同时发生时，不出现失效写入或死锁。
2. 删除关联不波及账号、其他 Team、通用任务历史。
3. 网络重发复用原回执，revision 冲突显示具体原因。
4. 页末删除后分页与跨页选择保持一致。
5. Portal 样式与交互不依赖原表格祖先节点。

## 发布前验证记录

- 前端：5 个测试文件共 64 项通过，类型检查与本地构建成功。
- 后端：6 个相关测试文件共 194 项及 15 项子测试通过；新增删除、幂等、保留任务历史、恢复与删除并发回归通过。
- Ruff 与 diff 空白检查通过；独立 review 的 3 项重要问题及 1 项样式问题均已修复并通过复审。
