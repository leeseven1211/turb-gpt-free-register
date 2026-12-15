import type { AccountActionContext, AccountViewRow } from './useAccounts';
import { confirmDialog, promptDialog } from '../../shared/dialogService';
import { accountScopeLabel, accountScopePayload } from './queryAdapter';
import {
  acceptedMutationIds,
  mutationIntegerCount,
  type LocalAccountMutationDependencies,
} from './localMutationSupport';

export interface LocalMutationAttemptState {
  prefix: string;
  restore: (() => void) | undefined;
  attempted: boolean;
  accepted: boolean;
  refreshSummary: boolean;
}

export interface LocalMutationHandlerEnv {
  deps: LocalAccountMutationDependencies;
  post: (path: string, body: object, timeout?: boolean) => Promise<Record<string, unknown>>;
  descriptor: string;
  name: string;
  value: string | undefined;
  context: AccountActionContext;
  trigger: HTMLElement | null;
  ids: (number | string)[];
  id: number | string | undefined;
  row: AccountViewRow | undefined;
  email: string;
  state: LocalMutationAttemptState;
}

export async function executeEmailInvalidMutation(env: LocalMutationHandlerEnv): Promise<void> {
  const { deps, post, descriptor, value, context, trigger, ids, state } = env;
  if (ids.length > 500) {
    deps.notify('单次最多操作 500 个账号');
    return;
  }
  const expectedEmails: Record<string, string> = {};
  for (const accountId of ids) {
    const captured = context.expectedEmails[String(accountId)];
    if (!captured) {
      deps.notify('部分账号缺少邮箱快照，请重新勾选后操作');
      return;
    }
    expectedEmails[String(accountId)] = captured;
  }
  const invalid = value !== '0';
  let reason = '';
  if (invalid) {
    const input = await (deps.prompt ?? promptDialog)(
      `为 ${ids.length} 个账号标记邮箱失效，请填写原因（最多 300 字）`,
      '用户确认邮箱失效',
    );
    if (input === null) return;
    reason = input.trim() || '用户确认邮箱失效';
    if (reason.length > 300) {
      deps.notify('邮箱失效原因最多 300 字');
      return;
    }
  } else if (
    !(await (deps.confirm ?? confirmDialog)(
      `确定解除 ${ids.length} 个账号的邮箱失效标记？\n\n仅清除本地标记，邮箱可用性仍需确认。`,
    ))
  )
    return;
  state.restore = deps.beginBusy?.(descriptor, trigger, '更新中…') || undefined;
  state.attempted = true;
  const result = await post('/api/accounts/email-invalid-bulk', {
    account_ids: ids,
    invalid,
    reason,
    expected_emails: expectedEmails,
  });
  const updated = mutationIntegerCount(result.updated_count),
    skipped = Array.isArray(result.skipped) ? result.skipped.length : 0;
  state.accepted = true;
  if (Array.isArray(result.items)) {
    const acknowledged = acceptedMutationIds(result.updated, ids);
    if (acknowledged.length) deps.removeAcknowledgedSelection(acknowledged, context);
  }
  deps.notify(
    `${invalid ? '已标记邮箱失效' : '已清除本地邮箱失效标记'} ${updated} 个${skipped ? `，跳过 ${skipped} 个（邮箱可能已变更）` : ''}`,
  );
}

export async function executeDeleteDeactivatedMutation(env: LocalMutationHandlerEnv): Promise<void> {
  const { deps, post, descriptor, context, trigger, state } = env;
  const archived = context.archived;
  if (!['0', 'only', 'all'].includes(archived)) throw new Error('归档范围无效');
  const { plus_scope, team_scope } = context.querySnapshot;
  const scope = accountScopePayload(archived, plus_scope, team_scope);
  if (
    !(await (deps.confirm ?? confirmDialog)(
      `确定删除「${accountScopeLabel(archived, plus_scope, team_scope)}」范围内全部已废账号？\n\n不限当前页，不受勾选、搜索或其他筛选影响。仅删除本地账号记录，保留邮箱池和操作历史。此操作不可撤销。`,
    ))
  )
    return;
  state.restore = deps.beginBusy?.(descriptor, trigger) || undefined;
  state.attempted = true;
  state.refreshSummary = true;
  const result = await post('/api/accounts/delete-deactivated', scope, true),
    count = mutationIntegerCount(result.deleted_count);
  state.accepted = true;
  deps.clearSelection(context);
  deps.notify(`已删除 ${count} 个已废账号`);
}

export async function executeRestoreAccountMutation(env: LocalMutationHandlerEnv): Promise<void> {
  const { deps, post, descriptor, trigger, id, row, state } = env;
  if (
    !['account_status', 'codex_status', 'codex_credential_state'].some(
      (field) => String(row?.[field as keyof typeof row] || '').toLowerCase() === 'deactivated',
    )
  ) {
    deps.notify('当前账号没有本地停用标记，无需恢复');
    return;
  }
  if (
    !(await (deps.confirm ?? confirmDialog)(
      `确定恢复账号 #${id}？\n\n已确认 OpenAI 恢复访问权限后，解除本地停用标记；历史封禁记录保留，AT 和 Codex 凭证需要重新验证。`,
    ))
  )
    return;
  state.restore = deps.beginBusy?.(descriptor, trigger, '恢复中…') || undefined;
  state.attempted = true;
  const result = await post(`/api/accounts/${id}/restore`, { reason: '已收到 OpenAI 恢复访问通知' });
  if (String(result.id) !== String(id)) throw new Error('服务端未确认账号恢复结果');
  state.accepted = true;
  state.refreshSummary = true;
  deps.notify(
    typeof result.message === 'string' && result.message
      ? result.message
      : '已解除本地停用标记，请刷新 AT 重新验证',
  );
}

export async function executeArchiveOrDeleteMutation(env: LocalMutationHandlerEnv): Promise<void> {
  const { deps, post, descriptor, name, value, context, trigger, ids, id, email, state } = env;
  const bulk = !name.startsWith('account-');
  const archive = ['account-archive', 'archiveSelectedAccounts', 'restoreSelectedAccounts'].includes(name);
  const targetArchived = bulk
    ? name === 'archiveSelectedAccounts' && context.archived !== 'only'
    : value === '1';
  const action = archive ? (targetArchived ? '归档' : '恢复') : '删除';
  state.prefix = `${bulk ? '批量' : ''}${action}失败: `;
  let note = '会从本地账号列表、注册成功邮箱和 token 文件中移除。';
  if (archive) {
    note = targetArchived ? '归档后可在「归档账号」查看。' : '恢复后会按当前套餐和 Team 归属显示。';
  }
  if (
    !(await (deps.confirm ?? confirmDialog)(
      bulk
        ? `确定${action}选中的 ${ids.length} 个账号吗？\n\n${note}`
        : `确定${action}账号 #${id}？\n\n${email}\n\n${note}`,
    ))
  )
    return;
  state.restore = deps.beginBusy?.(descriptor, trigger, archive ? `${action}中…` : undefined) || undefined;
  state.attempted = true;
  const result = await post(
    bulk
      ? `/api/accounts/${archive ? 'archive' : 'delete'}-bulk`
      : `/api/accounts/${id}/${archive ? 'archive' : 'delete'}`,
    bulk
      ? { account_ids: ids, ...(archive ? { archived: targetArchived } : {}) }
      : archive
        ? { archived: targetArchived }
        : {},
  );
  let acknowledged: string[], notice: string;
  if (bulk) {
    acknowledged = acceptedMutationIds(result[archive ? 'updated' : 'deleted'], ids);
    const count = mutationIntegerCount(result[archive ? 'updated_count' : 'deleted_count']),
      skipped = Array.isArray(result.skipped) ? result.skipped.length : 0;
    notice = `已${action} ${count} 个${skipped ? `，跳过 ${skipped} 个` : ''}`;
  } else {
    if (
      result[archive ? 'updated' : 'deleted'] !== true ||
      ((archive || result.id !== undefined) && String(result.id) !== String(id))
    )
      throw new Error('服务端未确认账号操作结果');
    acknowledged = [String(id)];
    notice = archive ? (targetArchived ? '账号已归档' : '账号已恢复') : '账号已删除';
  }
  state.accepted = true;
  state.refreshSummary = true;
  if (acknowledged.length) deps.removeAcknowledgedSelection(acknowledged, context);
  deps.notify(notice);
}
