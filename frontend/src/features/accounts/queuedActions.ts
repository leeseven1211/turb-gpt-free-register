import type { AccountActionContext } from './useAccounts';
import type { AccountActionDependencies } from './actions';
import { confirmDialog } from '../../shared/dialogService';
import { accountRequestKeyHeader, createAccountOperationReceipts } from './operationReceipts';
import { openAccountOperationTasks } from './taskNavigation';
import { actionErrorMessage, parseAccountResponseRecord, parseStrictAccountIds } from './accountActionShared';
import {
  contextForQueuedReads,
  hasAcceptedQueuedTask,
  isQueuedActionSupported,
  queuedActions,
  queuedOperationTypes,
  queuedQueueReasons,
  queuedReceiptLabels,
  queuedResponseCount,
  queuedResponseRows,
  queuedTargetFor,
  tokenRefreshSettings,
  type AccountQueuedDependencies,
  type QueuedActionSpec,
} from './queuedActionSupport';

export type { AccountQueuedDependencies } from './queuedActionSupport';

export function createQueuedAccountActions(base: AccountActionDependencies, deps: AccountQueuedDependencies) {
  const confirmAction = base.confirm ?? confirmDialog;
  const pending = new Set<string>();
  const receipts = createAccountOperationReceipts(base, deps.openReceiptTask ?? deps.openAccountTaskLog);
  let visible = true,
    disposed = false,
    readGeneration = 0;
  const keyFor = (name: string, ids: readonly (string | number)[]) =>
    queuedActions[name]?.single ? JSON.stringify([name, ...ids.map(String)]) : name;
  const active = (generation: number) =>
    !disposed && visible && generation === readGeneration && deps.isOwnerActive();

  function stopReads() {
    ++readGeneration;
  }

  async function updateAfterAccepted(
    update: () => unknown,
    current: () => boolean = () => true,
  ): Promise<void> {
    try {
      if (current()) await update();
    } catch (cause) {
      if (current()) base.notify(`请求已处理，但页面更新失败: ${actionErrorMessage(cause)}`);
    }
  }

  function openAcceptedTasks(
    action: QueuedActionSpec,
    singleTarget: string,
    result: Record<string, unknown>,
    current: () => boolean,
  ) {
    if (!hasAcceptedQueuedTask(result, action.single)) return;
    void updateAfterAccepted(
      () =>
        openAccountOperationTasks(
          { openTasks: deps.openTasks, openTask: deps.openAccountTaskLog },
          {
            single: action.single,
            type: queuedOperationTypes[action.kind],
            target: singleTarget || undefined,
            result,
          },
        ),
      current,
    );
  }

  async function invoke(
    name: string,
    supplied: AccountActionContext,
    trigger: HTMLElement | null = null,
  ): Promise<void> {
    if (!isQueuedActionSupported(name)) throw new Error(`未支持的账号动作：${name}`);
    if (disposed || !visible || base.canInvoke?.(name, trigger) === false) return;
    const action = queuedActions[name]!;
    let key: string | undefined, restore: (() => void) | undefined;
    const generation = readGeneration;
    const current = () => active(generation);
    try {
      const ids = parseStrictAccountIds(supplied).map(Number);
      if (!ids.length) {
        base.notify('请先选择账号');
        return;
      }
      if (action.single && ids.length !== 1) throw new Error('此操作只能选择一个账号');
      const singleTarget = ids.length === 1 ? queuedTargetFor(supplied, ids[0]!) : '';
      key = keyFor(name, ids);
      if (pending.has(key)) {
        key = undefined;
        return;
      }
      pending.add(key);
      const context = contextForQueuedReads(supplied, ids);
      const busy = (label: string) => {
        restore = base.beginBusy?.(name, trigger, label) || undefined;
      };
      const post = async (path: string, body?: object, requestKey?: string) => {
        const headers: Record<string, string> = {};
        const options: RequestInit = { method: 'POST' };
        if (requestKey) headers[accountRequestKeyHeader] = requestKey;
        if (body !== undefined) {
          headers['Content-Type'] = 'application/json';
          options.body = JSON.stringify(body);
        }
        if (requestKey || body !== undefined) options.headers = headers;
        const result = parseAccountResponseRecord(await base.request(path, options));
        if (requestKey && result.ok !== true) throw new Error('服务端响应格式无效');
        return result;
      };
      const submit = (kind: keyof typeof queuedReceiptLabels, path: string, body?: object) =>
        receipts.submit(queuedReceiptLabels[kind], ids.length, (requestKey) => post(path, body, requestKey));

      if (action.kind === 'plan') {
        busy('查询中…');
        let result: Record<string, unknown> | undefined;
        try {
          result = await submit(
            'plan',
            action.single ? '/api/accounts/check-plan' : '/api/accounts/check-plan-bulk',
            action.single ? { account_id: ids[0] } : { account_ids: ids },
          );
        } catch (cause) {
          base.notify(action.error + actionErrorMessage(cause));
          if (action.single && current()) {
            void deps.pollStatuses(context).catch((readError) => {
              if (current()) base.notify(`套餐状态读取失败: ${actionErrorMessage(readError)}`);
            });
          }
          return;
        }
        if (!result) return;
        const planFailed = queuedResponseCount(result.failed_count);
        base.notify(
          action.single
            ? String(result.message || '套餐查询已加入后台队列')
            : `已入队 ${queuedResponseCount(result.started_count)} 个，查询中跳过 ${queuedResponseCount(result.busy_count)} 个${planFailed ? `，入队失败 ${planFailed} 个` : ''}${queuedResponseRows(result.skipped).length ? `，跳过 ${queuedResponseRows(result.skipped).length} 个` : ''}${queuedQueueReasons(result)}`,
        );
        openAcceptedTasks(action, singleTarget, result, current);
        void updateAfterAccepted(() => deps.pollStatuses(context), current);
      } else if (action.kind === 'live') {
        const workers = deps.operationWorkers();
        const note = action.single
          ? '确定查活这个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。'
          : `确定查活选中的 ${ids.length} 个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。\n\n并发线程数：${workers}`;
        if (!(await confirmAction(note))) return;
        busy('查活中…');
        const result = await submit('live', '/api/accounts/check-live-bulk', {
          account_ids: ids,
          driver: deps.configuredLiveCheckDriver(),
        });
        if (!result) return;
        const skipped = queuedResponseRows(result.skipped).length;
        const liveFailed = queuedResponseCount(result.failed_count);
        base.notify(
          `查活已入队 ${queuedResponseCount(result.started_count)} 个，忙碌 ${queuedResponseCount(result.busy_count)} 个${liveFailed ? `，失败 ${liveFailed}` : ''}${skipped ? `，跳过 ${skipped}` : ''}（配置驱动：${deps.configuredLiveCheckDriver() || '默认'}，实际驱动：${result.live_check_driver || '未知'}）${queuedQueueReasons(result)}`,
        );
        openAcceptedTasks(action, singleTarget, result, current);
        void updateAfterAccepted(() => deps.refresh(context), current);
        void updateAfterAccepted(() => deps.refreshSummary(), current);
      } else if (action.kind === 'token') {
        const workers = deps.operationWorkers();
        let config = deps.fallbackConfig();
        const hasRefreshDriver =
          Array.isArray(config) && config.some((field) => field?.key === 'ACCOUNT_AT_REFRESH_DRIVER');
        busy(hasRefreshDriver ? '刷新 AT…' : '读取配置…');
        if (!hasRefreshDriver) {
          try {
            config = await deps.readConfig();
          } catch {
            config = deps.fallbackConfig();
          }
        }
        const settings = tokenRefreshSettings(config),
          scope = ids.length === 1 ? '这个账号' : `选中的 ${ids.length} 个账号`;
        if (
          !(await confirmAction(
            `确定刷新${scope}的 AT 吗？\n\n${settings.description}${settings.debugDescription ? `\n\n${settings.debugDescription}` : ''}${ids.length > 1 ? `\n\n并发线程数：${workers}` : ''}`,
          ))
        )
          return;
        deps.updateBusyLabel?.(name, trigger, '刷新中…');
        const result = await submit('token', '/api/accounts/refresh-token-bulk', { account_ids: ids });
        if (!result) return;
        const skipped = queuedResponseRows(result.skipped).length;
        const tokenFailed = queuedResponseCount(result.failed_count);
        base.notify(
          `刷新AT已入队 ${queuedResponseCount(result.started_count)} 个，忙碌 ${queuedResponseCount(result.busy_count)} 个${tokenFailed ? `，失败 ${tokenFailed}` : ''}${skipped ? `，跳过 ${skipped}` : ''}${queuedQueueReasons(result)}`,
        );
        openAcceptedTasks(action, singleTarget, result, current);
        void updateAfterAccepted(() => deps.refresh(context), current);
        void updateAfterAccepted(() => deps.refreshSummary(), current);
      }
    } catch (cause) {
      base.notify(action.error + actionErrorMessage(cause));
    } finally {
      if (key) pending.delete(key);
      restore?.();
    }
  }

  return {
    isSupported: isQueuedActionSupported,
    invoke,
    receipts: receipts.view,
    isPending: (name: string, context: AccountActionContext) => pending.has(keyFor(name, context.accountIds)),
    setVisible(value: boolean) {
      visible = value;
      if (!value) stopReads();
    },
    dispose() {
      disposed = true;
      stopReads();
    },
  };
}
