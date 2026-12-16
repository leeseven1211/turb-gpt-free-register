import type { AccountActionContext } from './useAccounts';
import { confirmDialog } from '../../shared/dialogService';
import { createQueuedAccountActions, type AccountQueuedDependencies } from './queuedActions';
import type { AccountOperationReceiptsView } from './operationReceipts';
import { createAccountSetupActions, type AccountSetupDependencies } from './setupActions';
import { createLocalAccountMutations, type LocalAccountMutationDependencies } from './localMutations';
import {
  actionErrorMessage,
  ownProperty,
  parseAccountResponseRecord,
  parseStrictAccountIds,
  splitActionDescriptor,
} from './accountActionShared';
import {
  bulkCopies,
  downloadErrors,
  downloadReference,
  isDirectAccountActionSupported,
  nonNegativeIntegerCount,
  secretLabels,
  secretValue,
} from './actionSupport';

/** UI/browser capabilities are injected; this owner never reads legacy selection or row secrets. */
export interface AccountActionDependencies {
  queued?: AccountQueuedDependencies;
  setup?: AccountSetupDependencies;
  local?: Omit<
    LocalAccountMutationDependencies,
    'request' | 'notify' | 'confirm' | 'canInvoke' | 'beginBusy'
  >;
  request(path: string, options?: RequestInit): Promise<unknown>;
  notify(message: string): void;
  confirm?(message: string): boolean | Promise<boolean>;
  clipboard(text: string, showFeedback?: boolean): Promise<boolean>;
  downloadBlob(blob: Blob, filename: string): void | Promise<void>;
  downloadUrl(url: string, filename: string): void | Promise<void>;
  now(): Date;
  schedule(callback: () => void, delay: number): unknown;
  reloadCodex(): void | Promise<unknown>;
  /** The integration owns capability/disabled checks without exposing DOM state to the action. */
  canInvoke?(descriptor: string, trigger: HTMLElement | null): boolean;
  /** Returns an idempotent restorer that re-evaluates current UI eligibility, including empty selection. */
  beginBusy?(descriptor: string, trigger: HTMLElement | null, label?: string): (() => void) | void;
}
export interface AccountActionDispatcher {
  receipts?: AccountOperationReceiptsView;
  setVisible(visible: boolean): void;
  dispose(): void;
  isSupported(descriptor: string): boolean;
  isPending(descriptor: string, context: AccountActionContext): boolean;
  invoke(descriptor: string, context: AccountActionContext, trigger?: HTMLElement | null): Promise<void>;
}

export function createAccountActions(deps: AccountActionDependencies): AccountActionDispatcher {
  const confirmAction = deps.confirm ?? confirmDialog;
  const queued = deps.queued ? createQueuedAccountActions(deps, deps.queued) : undefined;
  const setup = deps.setup ? createAccountSetupActions(deps, deps.setup) : undefined;
  const local = deps.local
    ? createLocalAccountMutations({
        ...deps.local,
        request: deps.request,
        notify: deps.notify,
        confirm: confirmAction,
        canInvoke: deps.canInvoke,
        beginBusy: deps.beginBusy,
      })
    : undefined;
  const pending = new Set<string>();
  const keyFor = (descriptor: string, ids: readonly (string | number)[]) =>
    descriptor.startsWith('account-') ? JSON.stringify([descriptor, ...ids.map(String)]) : descriptor;
  const post = async (path: string, body: object) =>
    parseAccountResponseRecord(
      await deps.request(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }),
    );

  async function secrets(ids: readonly number[], field: string): Promise<string[]> {
    const result = await post('/api/accounts/secret-bulk', { account_ids: ids, field });
    if (!Array.isArray(result.values)) throw new Error('服务端响应格式无效');
    return result.values.map((item) => secretValue(parseAccountResponseRecord(item).value)).filter(Boolean);
  }

  async function invoke(
    descriptor: string,
    context: AccountActionContext,
    trigger: HTMLElement | null = null,
  ): Promise<void> {
    if (queued?.isSupported(descriptor)) return queued.invoke(descriptor, context, trigger);
    if (setup?.isSupported(descriptor)) return setup.invoke(descriptor, context, trigger);
    if (local?.isSupported(descriptor)) return local.invoke(descriptor, context, trigger);
    // Root uses isSupported to route not-yet-migrated actions. There is deliberately no legacy fallback here.
    if (!isDirectAccountActionSupported(descriptor))
      throw new Error(`未支持的账号动作：${splitActionDescriptor(descriptor).name}`);
    if (deps.canInvoke?.(descriptor, trigger) === false) return;
    const { name, value } = splitActionDescriptor(descriptor),
      copy = ownProperty(bulkCopies, name) ? bulkCopies[name]! : undefined;
    const errorPrefix =
      copy?.error ??
      downloadErrors[name] ??
      (name === 'account-totp-copy' ? '复制验证码失败: ' : '复制失败: ');
    let key: string | undefined,
      restore: (() => void) | undefined,
      deferredRelease = false;
    const release = () => {
      if (key) pending.delete(key);
      const callback = restore;
      restore = undefined;
      callback?.();
    };
    try {
      // Snapshot before confirmation, API, clipboard or download awaits. No other context field is needed.
      const ids = Object.freeze(parseStrictAccountIds(context).map(Number));
      if (!ids.length) {
        deps.notify('请先选择账号');
        return;
      }
      if (name.startsWith('account-') && ids.length !== 1) throw new Error('此操作只能选择一个账号');
      key = keyFor(descriptor, ids);
      if (pending.has(key)) {
        key = undefined;
        return;
      }
      pending.add(key);
      if (
        name === 'downloadSelectedCpa' &&
        !(await confirmAction(
          `确定从 CPA 下载选中的 ${ids.length} 个账号的 CPA/Codex JSON 吗？\n\n会按账号邮箱匹配 CPA auth-files，成功的文件会打包成 ZIP，缺失文件会写入 manifest 错误清单。`,
        ))
      )
        return;
      const label =
        name === 'account-totp-copy'
          ? '查询中…'
          : name === 'downloadSelectedAccountSessions'
            ? '打包中…'
            : name === 'downloadSelectedCpa'
              ? '下载中…'
              : undefined;
      restore = deps.beginBusy?.(descriptor, trigger, label) || undefined;
      deferredRelease = name === 'downloadSelectedCpa';
      if (copy) {
        const values = await secrets(ids, copy.field);
        if (!values.length) {
          deps.notify(copy.empty);
          return;
        }
        const copied =
          copy.feedback === false
            ? await deps.clipboard(values.join('\n'), false)
            : await deps.clipboard(values.join('\n'));
        deps.notify(copy.copyFailed && !copied ? copy.copyFailed : copy.success(values.length));
      } else if (name === 'account-copy-secret') {
        const result = parseAccountResponseRecord(
          await deps.request(`/api/accounts/${ids[0]}/secret?field=${encodeURIComponent(value)}`),
        );
        const text = secretValue(result.value);
        if (!text) {
          deps.notify('可复制内容为空');
          return;
        }
        const copied = await deps.clipboard(text, false);
        deps.notify(copied ? secretLabels[value]! : '复制失败');
      } else if (name === 'account-totp-copy') {
        const result = parseAccountResponseRecord(await deps.request(`/api/accounts/${ids[0]}/totp-code`));
        const code = secretValue(result.code);
        if (!code) throw new Error('验证码为空');
        const remaining = nonNegativeIntegerCount(result.remaining_seconds),
          copied = await deps.clipboard(code, false);
        deps.notify(copied ? `验证码已复制，剩余 ${remaining} 秒` : '验证码已查询，但复制失败');
      } else if (name === 'downloadSelectedAccountTxt') {
        const lines = await secrets(ids, 'copy_line');
        if (!lines.length) {
          deps.notify('选中账号没有可下载整行');
          return;
        }
        const now = deps.now(),
          pad = (n: number) => String(n).padStart(2, '0');
        const filename = `accounts-selected-${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}-${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}.txt`;
        await deps.downloadBlob(
          new Blob(['\ufeff' + lines.join('\n') + '\n'], { type: 'text/plain;charset=utf-8' }),
          filename,
        );
        deps.notify(`已下载 ${lines.length} 个账号 TXT`);
      } else if (name === 'downloadSelectedAccountSessions') {
        const result = await post('/api/accounts/download-session-bulk', { account_ids: ids, prepare: true });
        const { url, filename } = downloadReference(result),
          added = nonNegativeIntegerCount(result.added_count),
          skipped = nonNegativeIntegerCount(result.skipped_count);
        await deps.downloadUrl(url, filename);
        deps.notify(
          added === 0
            ? `没有可下载的 Session，已生成结果清单，跳过 ${skipped} 个；开始下载，分类原因见 ZIP 内 manifest.json；Session 缺失或无效的账号请先刷新 AT，读取失败的账号请重试`
            : `已打包 ${added} 个账号 Session，跳过 ${skipped} 个；开始下载，结果见 ZIP 内 manifest.json`,
        );
      } else if (name === 'downloadSelectedCpa') {
        const result = await post('/api/accounts/download-cpa-bulk', { account_ids: ids, prepare: true });
        const { url, filename } = downloadReference(result),
          failed = nonNegativeIntegerCount(result.error_count);
        await deps.downloadUrl(url, filename);
        deps.notify(`已生成 ZIP，开始下载${failed ? `（${failed} 个失败见 manifest）` : ''}`);
        deps.schedule(() => {
          void Promise.resolve()
            .then(() => deps.reloadCodex())
            .catch((error) => deps.notify(`下载已开始，但 Codex 列表刷新失败: ${actionErrorMessage(error)}`));
        }, 1200);
      }
    } catch (error) {
      deps.notify(errorPrefix + actionErrorMessage(error));
    } finally {
      if (deferredRelease) deps.schedule(release, 1200);
      else release();
    }
  }

  return {
    isSupported: (descriptor) =>
      isDirectAccountActionSupported(descriptor) ||
      queued?.isSupported(descriptor) === true ||
      setup?.isSupported(descriptor) === true ||
      local?.isSupported(descriptor) === true,
    invoke,
    isPending: (descriptor, context) =>
      pending.has(keyFor(descriptor, context.accountIds)) ||
      queued?.isPending(descriptor, context) === true ||
      setup?.isPending(descriptor, context) === true ||
      local?.isPending(descriptor, context) === true,
    receipts: queued?.receipts,
    setVisible: (visible) => queued?.setVisible(visible),
    dispose: () => queued?.dispose(),
  };
}
