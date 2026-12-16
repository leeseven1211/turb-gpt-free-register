import type { CapabilitiesResponse } from '../api/dashboard';
import type {
  RegistrationActionResponse,
  RegistrationCreateResponse,
  RegistrationSummary,
} from '../api/registration';
import type { TaskFilters, TaskId } from '../api/tasks';
import type { AccountToolbarCapabilities } from '../features/accounts/accountToolbar';
import type {
  AccountActionContext,
  AccountSelectionSnapshot,
  AccountViewRow,
} from '../features/accounts/useAccounts';
import type { AccountListView, AccountQuerySpec } from '../features/accounts/queryAdapter';
import type { RegistrationRetryEntry, RegistrationRetryReceipt } from '../features/accounts/setupActions';
import type { BulkNavigation } from '../features/bulk/contracts';
import type { ProxyModuleView, ProxyRecordView } from '../features/proxy/contracts';
import type { RegistrationAction, RegistrationLoadOptions } from '../features/registration/contracts';
import type {
  AccountsJoinRequestPayload,
  TeamDialogCloseOptions,
  TeamsNavigationState,
} from '../features/teams/contracts';

export type DomainKey =
  | 'overview'
  | 'register'
  | 'accounts'
  | 'sales'
  | 'tasks'
  | 'teams'
  | 'bulk'
  | 'codex'
  | 'email'
  | 'proxy'
  | 'config';

export interface DashboardDomainHandle {
  setVisible(value: boolean): void;
  load(): Promise<void>;
}

export interface RegistrationDomainHandle {
  setVisible(value: boolean): void;
  load(extra?: RegistrationLoadOptions): Promise<void>;
  ensureMeta(force?: boolean): Promise<void>;
  loadSummary(): Promise<void>;
  renderEmailSupply(value: RegistrationSummary['email_supply']): void;
  applySummary(value: RegistrationSummary): void;
  setBatch(id: string): Promise<void>;
  create(payload: Record<string, unknown>): Promise<RegistrationCreateResponse>;
  action(path: string, payload?: unknown): Promise<RegistrationActionResponse>;
  runAction(
    kind: RegistrationAction,
    job?: Record<string, unknown>,
    ids?: Array<string | number>,
    debug?: boolean,
  ): Promise<RegistrationActionResponse | null>;
  openLog(id: string | number, stepId?: string | null): void;
  closeDetail(): void;
}

export interface AccountsDomainHandle {
  setVisible(value: boolean): void;
  setAccountView(view: AccountListView): void;
  enterTeamCandidateMode(team: { team_id: string; effective_name?: string }): void;
  clearTeamCandidateMode(): void;
  refresh(): Promise<void>;
  pollStatuses(): Promise<boolean>;
  getAccountSelectionSnapshot(options?: Record<string, unknown>): AccountSelectionSnapshot;
  getActionContext(overrides?: Partial<AccountActionContext>): AccountActionContext;
  getRowSnapshot(id: string): AccountViewRow | undefined;
  openPlanDetailsConsumer(id: string): void;
  removeAcknowledgedSelection(ids: string[]): void;
  clearSelection(): void;
  setPage(value: number): void;
  updateQuery(query: Partial<AccountQuerySpec>): void;
  openDetail(id: string, trigger?: HTMLElement | null): void;
  closeDetail(restoreFocus?: boolean): void;
  closeLiveLog(): void;
  syncToolbarPending(): void;
  setToolbarBusyLabel(action: string, label?: string): void;
  setCapabilities(value: AccountToolbarCapabilities): void;
  showRegistrationResult(
    result: Partial<RegistrationRetryReceipt>,
    context: AccountActionContext | null,
    open: (items: readonly RegistrationRetryEntry[]) => void | Promise<void>,
  ): void;
  closeEmailChange(options?: { restoreFocus?: boolean }): void;
}

export interface SalesDomainHandle {
  setVisible(value: boolean): void;
  refresh(): Promise<void>;
  addAccounts(sourceId: string, accountIds: number[]): void;
  closeDialogs(): void;
}

export interface TaskCenterDomainHandle {
  setVisible(value: boolean): void;
  open(options?: {
    filters?: Partial<TaskFilters>;
    taskId?: TaskId;
    runId?: TaskId | null;
    stepId?: string | null;
  }): Promise<void>;
  refresh(options?: { metadata?: boolean }): Promise<void>;
  closeDetail(): void;
}

export interface TeamsDomainHandle {
  setVisible(value: boolean): void;
  navigate(
    state: Partial<TeamsNavigationState>,
    mode?: 'push' | 'replace',
    options?: { emit?: boolean },
  ): void;
  navigationState(): TeamsNavigationState;
  openJoinFromAccounts(payload: AccountsJoinRequestPayload): void | Promise<void>;
  closeDialogs(options?: TeamDialogCloseOptions): void;
  refresh(): Promise<void>;
}

export interface BulkDomainHandle {
  setVisible(value: boolean): void;
  activate(): Promise<void>;
  navigationState(): BulkNavigation;
  restoreNavigation(nav: BulkNavigation): void;
  fromAccounts(
    selected?: boolean,
    operationKey?: string,
    snapshot?: AccountSelectionSnapshot,
  ): void | Promise<void>;
}

export interface CodexDomainHandle {
  setVisible(value: boolean): void;
  setArchived(value: boolean): void;
  refresh(): Promise<void>;
}

export interface EmailDomainHandle {
  setVisible(value: boolean): void;
  setView(view: string): void;
  refreshInventory(): Promise<void>;
  closeDialogs(): void;
}

export interface ProxyDomainHandle {
  setVisible(value: boolean): void;
  setView(view: ProxyModuleView): void;
  load(view?: ProxyRecordView | null): Promise<void>;
  closeDetail(options?: { restoreFocus?: boolean }): void;
}

export interface ConfigDomainHandle {
  setVisible(value: boolean): void;
  load(): Promise<void>;
  refresh(): Promise<void>;
  open(name: string): void;
}

export interface DomainHandleMap {
  overview: DashboardDomainHandle;
  register: RegistrationDomainHandle;
  accounts: AccountsDomainHandle;
  sales: SalesDomainHandle;
  tasks: TaskCenterDomainHandle;
  teams: TeamsDomainHandle;
  bulk: BulkDomainHandle;
  codex: CodexDomainHandle;
  email: EmailDomainHandle;
  proxy: ProxyDomainHandle;
  config: ConfigDomainHandle;
}

export type OnCapabilitiesUpdated = (value: CapabilitiesResponse) => void;
