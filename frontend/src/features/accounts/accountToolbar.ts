import { ACCOUNT_TOOLBAR_PRIMARY_BUTTONS } from './accountToolbarPrimaryButtons';
import { ACCOUNT_TOOLBAR_SECONDARY_BUTTONS } from './accountToolbarSecondaryButtons';
import type { AccountToolbarButton } from './accountToolbarTypes';

export {
  ACCOUNT_GLOBAL_TOOL_SECTIONS,
  ACCOUNT_TOOLBAR_SECTIONS,
  type AccountToolbarButton,
  type AccountToolbarCapabilities,
  type AccountToolbarCapability,
  type AccountToolbarInvoke,
  type AccountToolbarState,
} from './accountToolbarTypes';

export const ACCOUNT_TOOLBAR_BUTTONS: readonly Readonly<AccountToolbarButton>[] = Object.freeze([
  ...ACCOUNT_TOOLBAR_PRIMARY_BUTTONS,
  ...ACCOUNT_TOOLBAR_SECONDARY_BUTTONS,
]);

const restoreSelected: AccountToolbarButton = {
  id: 'btnRestoreSelectedAccountsV2',
  label: '解除选中归档',
  section: '标记与高危',
  scope: 'batch',
  action: 'restoreSelectedAccounts',
  className: 'jobs-tb-btn',
  title: '解除选中账号的归档标记',
  selection: true,
};
const mixedArchiveButtons = ACCOUNT_TOOLBAR_BUTTONS.flatMap((button) =>
  button.action === 'archiveSelectedAccounts' ? [button, restoreSelected] : [button],
);

export function accountToolbarButtons(mixedArchive = false) {
  return mixedArchive ? mixedArchiveButtons : ACCOUNT_TOOLBAR_BUTTONS;
}

const buttonsByAction = new Map(mixedArchiveButtons.map((button) => [button.action, button]));
export const ACCOUNT_QUICK_ACTIONS = Object.freeze(
  [
    'copySelectedAccountTokens',
    'refreshSelectedToken',
    'copySelectedAccountLines',
    'retrySelectedCodex',
    'archiveSelectedAccounts',
  ].map((action) => buttonsByAction.get(action)!),
);

export function accountActionButton(action: string, trigger: HTMLElement | null = null) {
  if (trigger) return trigger;
  const item = buttonsByAction.get(action);
  return item ? document.getElementById(item.id) : null;
}
