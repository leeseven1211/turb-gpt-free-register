import {
  accountAtRefreshUiSettings,
  accountIsDeactivated,
  asAccountRecord,
  type AccountConfigField,
  type AccountRecord,
} from './accountFilterLabels';

import type { AccountToolbarCapabilities } from './accountToolbar';

export interface AccountMenuItem {
  label: string;
  title?: string;
  disabled?: boolean;
  unavailable?: boolean;
  danger?: boolean;
  attrs: Record<string, string>;
}

export interface AccountMenuSection {
  title: string;
  items: AccountMenuItem[];
}

export interface AccountMoreMenuModel {
  sections: AccountMenuSection[];
  footer: AccountMenuItem[];
}

function buildPlanMenuItem(r: AccountRecord, id: string): AccountMenuItem | null {
  if (accountIsDeactivated(r)) return null;
  if (['queued', 'running'].includes(String(r.plan_check_status ?? ''))) {
    const automatic = r.plan_check_trigger === 'registration_auto';
    const queued = r.plan_check_status === 'queued';
    const label = automatic
      ? queued
        ? '自动查询排队中…'
        : '自动查询中…'
      : queued
        ? '查询排队中…'
        : '查询中…';
    return {
      label,
      disabled: true,
      title: '套餐查询正在执行，完成后可再次查询',
      attrs: { 'data-plan-check': id },
    };
  }
  return {
    label: '查套餐',
    title: '查询当前套餐以及 Go、Plus 免费试用或折扣优惠',
    attrs: { 'data-plan-check': id },
  };
}

function buildCodexMenuItem(r: AccountRecord): AccountMenuItem | null {
  if (accountIsDeactivated(r)) return null;
  const status = String(r.codex_status ?? '');
  const execution = String(r.codex_execution_status ?? '');
  const email = String(r.email ?? '');
  if (['queued', 'running', 'cancelling'].includes(execution) || status === 'retrying') {
    return {
      label: execution === 'cancelling' ? '停止中…' : '停止补跑',
      danger: true,
      title: '协作式停止该账号正在进行的 Codex 补跑',
      attrs: { 'data-codex-stop': email },
    };
  }
  if (status === 'deactivated') return null;
  return {
    label: status === 'success' ? '重新补跑 Codex' : '补跑 Codex',
    title: '重新跑一次 Codex 授权；按实际验证要求使用邮箱 OTP 和手机接码',
    attrs: { 'data-codex-retry': email },
  };
}

function buildRegistrationRetryMenuItem(
  r: AccountRecord,
  id: string,
  deactivated: boolean,
): AccountMenuItem | null {
  const retry =
    r.registration_retry && typeof r.registration_retry === 'object'
      ? (r.registration_retry as AccountRecord)
      : null;
  if (!retry) return null;
  if (retry.active && Number(retry.source_job_id) > 0) {
    return {
      label: '查看进行中的注册任务',
      title: String(retry.reason || '原注册任务正在执行'),
      attrs: { 'data-account-registration-task': String(retry.source_job_id), 'data-account-id': id },
    };
  }
  if (retry.available && !deactivated) {
    return {
      label: String(retry.label || '重跑注册'),
      title: String(retry.reason || '复用原注册记录，继续未完成步骤'),
      attrs: { 'data-account-registration-retry': id },
    };
  }
  return {
    label: '重跑注册',
    disabled: true,
    title: String(retry.reason || '当前没有可重跑的原注册任务'),
    attrs: {},
  };
}

function featureKeyForItem(item: AccountMenuItem): string {
  const attrs = item.attrs;
  if ('data-account-live-check' in attrs) return 'live_check';
  if ('data-account-token-refresh' in attrs) return 'token_refresh';
  if (attrs['data-account-action'] === 'password' || attrs['data-account-action'] === 'password_change') {
    return 'password_setup';
  }
  if (attrs['data-account-action'] === 'twofa_change') return 'twofa_change';
  if ('data-plan-check' in attrs) return 'plan_check';
  if ('data-codex-retry' in attrs) return 'codex_retry';
  return '';
}

function applyCapabilityGate(
  item: AccountMenuItem | null,
  capabilities: AccountToolbarCapabilities,
): AccountMenuItem | null {
  if (!item) return null;
  const feature = featureKeyForItem(item);
  const gate = feature ? capabilities[feature] : undefined;
  if (!gate || gate.enabled !== false) return item;
  return {
    ...item,
    unavailable: true,
    title: `不可用：${gate.reason || '缺少必要配置'}`,
    attrs: {
      ...item.attrs,
      'data-feature': feature,
      'aria-disabled': 'true',
    },
  };
}

export function buildAccountMoreMenuModel(
  row: object,
  configFields: readonly AccountConfigField[] = [],
  capabilities: AccountToolbarCapabilities = {},
): AccountMoreMenuModel {
  const r = asAccountRecord(row);
  const id = String(r.id ?? '');
  const email = String(r.email ?? '');
  const deactivated = accountIsDeactivated(r);
  const refreshSettings = accountAtRefreshUiSettings(configFields);
  const registrationRetry = buildRegistrationRetryMenuItem(r, id, deactivated);
  const planItem = buildPlanMenuItem(r, id);
  const codexItem = buildCodexMenuItem(r);

  const rawSections: { title: string; items: (AccountMenuItem | null)[] }[] = [
    {
      title: '凭据与查看',
      items: [
        { label: '复制整行', attrs: { 'data-account-copy-secret': 'copy_line', 'data-account-id': id } },
        r.has_account_password
          ? {
              label: '复制账号密码',
              attrs: { 'data-account-copy-secret': 'account_password', 'data-account-id': id },
            }
          : null,
        {
          label: '复制 Session',
          title: '复制已保存的浏览器 session JSON',
          attrs: { 'data-account-copy-secret': 'chatgpt_session', 'data-account-id': id },
        },
        {
          label: '任务记录',
          title: '在任务实例中查看该账号的 Codex 补跑、查活、AT 刷新和套餐历史',
          attrs: { 'data-account-task-history': email },
        },
      ],
    },
    {
      title: '认证与补全',
      items: [
        deactivated
          ? null
          : { label: '补密码', attrs: { 'data-account-action': 'password', 'data-account-id': id } },
        deactivated
          ? null
          : { label: '补 2FA', attrs: { 'data-account-action': 'twofa', 'data-account-id': id } },
        deactivated
          ? null
          : { label: '修改密码', attrs: { 'data-account-action': 'password_change', 'data-account-id': id } },
        deactivated
          ? null
          : { label: '修改 2FA', attrs: { 'data-account-action': 'twofa_change', 'data-account-id': id } },
        deactivated
          ? null
          : { label: '补全账号', attrs: { 'data-account-action': 'complete', 'data-account-id': id } },
        deactivated
          ? null
          : {
              label: '换绑邮箱',
              title: '协议自动领取新邮箱并换绑；不会启动浏览器',
              attrs: { 'data-account-email-change': id },
            },
        deactivated
          ? null
          : {
              label: '加入 Team',
              title: '将该账号加入指定 Team 工作区',
              attrs: { 'data-account-join-team': id },
            },
        registrationRetry,
      ],
    },
    {
      title: '检测与同步',
      items: [
        deactivated
          ? null
          : {
              label: '查活',
              title: '只在线验证现有 Token；不会发送邮箱验证码或刷新 AT',
              attrs: { 'data-account-live-check': id },
            },
        deactivated
          ? null
          : {
              label: '刷新AT',
              title: refreshSettings.title,
              attrs: { 'data-account-refresh-token': id, 'data-account-token-refresh': id },
            },
        planItem,
        codexItem,
        {
          label: r.email_invalid === true ? '解除邮箱失效' : '标记邮箱失效',
          title: '仅更新独立邮箱失效标记，不修改 OpenAI 账号状态',
          attrs: { 'data-account-email-invalid': id, 'data-invalid': r.email_invalid === true ? '0' : '1' },
        },
        {
          label: r.archived ? '恢复' : '归档',
          title: r.archived ? '解除账号的归档标记' : '给账号加上归档标记',
          attrs: { 'data-account-archive': id, 'data-archived': r.archived ? '0' : '1' },
        },
      ],
    },
  ];

  const sections = rawSections
    .map((group) => ({
      title: group.title,
      items: group.items
        .map((item) => applyCapabilityGate(item, capabilities))
        .filter((item): item is AccountMenuItem => item !== null),
    }))
    .filter((group) => group.items.length > 0);

  const footer: AccountMenuItem[] = [
    ...(deactivated
      ? [
          {
            label: '已解封，恢复账号',
            title: '已确认 OpenAI 恢复访问权限后，解除本地停用标记',
            attrs: { 'data-account-restore': id },
          },
        ]
      : []),
    {
      label: '删除账号',
      danger: true,
      title: '删除该账号本地记录；不可撤销',
      attrs: { 'data-account-delete': id, 'data-email': email },
    },
  ];

  return { sections, footer };
}
