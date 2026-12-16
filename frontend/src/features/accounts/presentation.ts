import type { DeepReadonly } from 'vue';
import type { NotifyFn } from '../../shared/toast';
import type { AccountActionContext, AccountViewRow, useAccounts } from './useAccounts';
import { type AccountFacetLabel, type AccountFilterKey } from './filterDefinitions';
import {
  accountAtRefreshUiSettings,
  accountFacetLabel,
  accountRegistrationDriverLabel,
  type AccountConfigField,
} from './accountFilterLabels';
import {
  buildPlanCellModel,
  buildQuotaCellModel,
  type PlanCellModel,
  type QuotaCellModel,
} from './accountPlanQuotaPresentation';
import { buildPromotionCellModel, type PromotionCellModel } from './accountPromotionDisplay';
import {
  accountCodexDisplay,
  accountHealthDisplay,
  accountPasswordAuthDisplay,
  type AccountCompactDisplay,
  type AccountPasswordAuthDisplay,
} from './accountStatusPresentation';
import {
  buildEmailInvalidBadgeModel,
  buildTimesCellModel,
  buildTokenCellModel,
  buildTotpCellModel,
  type EmailInvalidBadgeModel,
  type StatusLinesCellModel,
  type TimesCellModel,
  type TokenCellModel,
  type TotpCellModel,
} from './accountCellModels';
import { buildAccountMoreMenuModel, type AccountMoreMenuModel } from './accountMoreMenuModel';
import type { AccountToolbarCapabilities } from './accountToolbar';

export type {
  AccountCompactDisplay,
  AccountPasswordAuthDisplay,
  EmailInvalidBadgeModel,
  AccountMoreMenuModel,
};
export type AccountRenderRow = DeepReadonly<AccountViewRow>;
export type AccountCellKey =
  'token' | 'account_status' | 'password' | 'plan' | 'quota' | 'promotion' | 'totp' | 'codex' | 'time';
export type AccountHtmlCellKey = Exclude<AccountCellKey, 'password'>;
export type AccountCellModel =
  | TokenCellModel
  | StatusLinesCellModel
  | PlanCellModel
  | QuotaCellModel
  | PromotionCellModel
  | TotpCellModel
  | TimesCellModel;

export interface AccountTableColumn {
  key: string;
  label: string;
  className: string;
  filter?: AccountFilterKey;
  cell?: AccountCellKey;
}

export const accountColumns: readonly AccountTableColumn[] = [
  { key: 'selection', label: '选择', className: 'col-check' },
  { key: 'id', label: 'ID', className: 'col-id', filter: 'id' },
  { key: 'email', label: '邮箱 / 姓名', className: 'col-email', filter: 'email' },
  { key: 'source', label: '来源', className: 'col-source', filter: 'source' },
  {
    key: 'registration_driver',
    label: '注册驱动',
    className: 'col-registration-driver',
    filter: 'registration_driver',
  },
  { key: 'token', label: 'Token', className: 'col-token', filter: 'token', cell: 'token' },
  {
    key: 'account_status',
    label: '账号状态',
    className: 'col-account-status',
    filter: 'account_status',
    cell: 'account_status',
  },
  {
    key: 'password',
    label: '账号密码',
    className: 'col-small col-password',
    filter: 'password',
    cell: 'password',
  },
  { key: 'plan', label: '套餐', className: 'col-plan', filter: 'plan', cell: 'plan' },
  { key: 'quota', label: '额度', className: 'col-quota', filter: 'quota', cell: 'quota' },
  { key: 'promotion', label: '套餐优惠', className: 'col-trial', filter: 'promotion', cell: 'promotion' },
  { key: 'totp', label: '2FA', className: 'col-small col-2fa', filter: 'totp', cell: 'totp' },
  { key: 'codex', label: 'Codex', className: 'col-status', filter: 'codex', cell: 'codex' },
  { key: 'time', label: '创建 / 更新', className: 'col-time', filter: 'date', cell: 'time' },
  { key: 'actions', label: '操作', className: 'col-actions' },
];
export const accountColumnWeights = [36, 72, 160, 80, 104, 84, 88, 72, 88, 88, 192, 72, 72, 96, 108];
export const accountColumnWidths = accountColumnWeights.map(
  (width) => (width / accountColumnWeights.reduce((sum, value) => sum + value, 0)) * 1500,
);
export type AccountActionDescriptor = string;

export interface AccountPresentation {
  cell(key: AccountHtmlCellKey, row: AccountRenderRow): AccountCellModel;
  passwordAuthDisplay(row: AccountRenderRow): AccountPasswordAuthDisplay;
  menu(row: AccountRenderRow): AccountMoreMenuModel;
  emailInvalidBadge(row: AccountRenderRow): EmailInvalidBadgeModel | null;
  registrationDriverLabel(value: unknown): string;
  facetLabel: AccountFacetLabel;
  mobileSummary(row: AccountRenderRow): string;
  rowTone(row: AccountRenderRow): 'bad' | 'warn' | 'ok';
}

export function createAccountPresentation(
  options: {
    getConfigFields?: () => readonly AccountConfigField[];
    getCapabilities?: () => AccountToolbarCapabilities;
  } = {},
): AccountPresentation {
  return {
    cell(key, row) {
      switch (key) {
        case 'token':
          return buildTokenCellModel(row);
        case 'account_status':
          return {
            kind: 'status_lines',
            className: 'acc-v2-account-status',
            display: accountHealthDisplay(row),
          };
        case 'plan':
          return buildPlanCellModel(row);
        case 'quota':
          return buildQuotaCellModel(row);
        case 'promotion':
          return buildPromotionCellModel(row);
        case 'totp':
          return buildTotpCellModel(row);
        case 'codex':
          return {
            kind: 'status_lines',
            className: 'acc-v2-codex',
            display: accountCodexDisplay(row),
          };
        case 'time':
          return buildTimesCellModel(row);
      }
    },
    passwordAuthDisplay: accountPasswordAuthDisplay,
    menu: (row) =>
      buildAccountMoreMenuModel(row, options.getConfigFields?.() ?? [], options.getCapabilities?.() ?? {}),
    emailInvalidBadge: buildEmailInvalidBadgeModel,
    registrationDriverLabel: accountRegistrationDriverLabel,
    facetLabel: accountFacetLabel,
    mobileSummary(row) {
      const plan = buildPlanCellModel(row).text;
      const codex = accountCodexDisplay(row).label;
      return [
        row.email_source,
        plan,
        row.totp_enabled ? '2FA 已验证' : '2FA 未验证',
        codex && codex !== '-' ? `Codex ${codex}` : '',
      ]
        .filter((value) => value && value !== '-')
        .join(' · ');
    },
    rowTone(row) {
      const style = accountHealthDisplay(row).style;
      return style === 'fail' ? 'bad' : ['mute', 'run'].includes(style) ? 'warn' : 'ok';
    },
  };
}

export { accountAtRefreshUiSettings };

const actionAttributes = [
  'account-registration-retry',
  'account-registration-task',
  'account-email-change',
  'account-join-team',
  'account-totp-copy',
  'account-copy-secret',
  'account-action',
  'plan-check',
  'account-live-check',
  'account-refresh-token',
  'account-task-history',
  'account-delete',
  'account-archive',
  'account-restore',
  'account-email-invalid',
  'codex-stop',
  'codex-retry',
  'copy-id',
] as const;

export function actionFromTarget(
  target: EventTarget | null,
): { action: AccountActionDescriptor; trigger: HTMLElement } | undefined {
  if (!(target instanceof Element)) return;
  const trigger = target.closest<HTMLElement>('button,[data-copy-id]');
  if (
    !trigger ||
    trigger.hasAttribute('disabled') ||
    trigger.getAttribute('aria-disabled') === 'true' ||
    trigger.classList.contains('feature-unavailable')
  )
    return;
  const found = actionAttributes.find((attribute) => trigger.hasAttribute(`data-${attribute}`));
  if (!found) return;
  const dynamic = ['account-registration-task', 'account-copy-secret', 'account-action', 'copy-id'].includes(
    found,
  );
  const suffix =
    found === 'account-email-invalid'
      ? trigger.dataset.invalid
      : found === 'account-archive'
        ? trigger.dataset.archived
        : dynamic
          ? trigger.getAttribute(`data-${found}`)
          : undefined;
  return { action: suffix == null ? found : `${found}:${suffix}`, trigger };
}

export type AccountsController = ReturnType<typeof useAccounts>;
export interface AccountsLegacyState {
  selectedIds: readonly string[];
  selectedEmails: Readonly<Record<string, string>>;
  total: number;
  page: number;
  size: number;
  archived: string;
  loading: boolean;
  visible: boolean;
}

export interface AccountsCallbacks {
  openDetail(
    accountId: string,
    rowSnapshot: AccountViewRow,
    lease: ReturnType<AccountsController['openPlanDetailsConsumer']>,
    trigger: HTMLElement | null,
  ): void;
  invoke(action: string, context: AccountActionContext, trigger: HTMLElement | null): void | Promise<void>;
  onStateChange?(state: AccountsLegacyState): void;
  closeConsumers?(restoreFocus?: boolean): void;
  notify?: NotifyFn;
}
