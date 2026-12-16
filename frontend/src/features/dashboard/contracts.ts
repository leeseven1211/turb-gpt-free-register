import type {
  CapabilitiesResponse,
  DailyRegistrationQuery,
  DashboardApi,
  DashboardResponse,
  PendingCapabilities,
  RecentDataDays,
} from '../../api/dashboard';
import type { AccountQuerySpec } from '../accounts/queryAdapter';
export interface DashboardDeps {
  visible?: boolean;
  notify?(message: string): void;
  onNavigate?(tab: string): void;
  onConfig?(group: string): void;
  onCapabilities?(value: CapabilitiesResponse): void;
  onReady?(): void;
}
export interface DashboardMountDependencies extends DashboardDeps {
  api?: DashboardApi;
  pendingCapabilities?: PendingCapabilities;
}
export interface DashboardHandle {
  setVisible(value: boolean): void;
  load(): Promise<void>;
  openCustomizer(): void;
  closeCustomizer(): void;
  resetLayout(): void;
  destroy(): void;
}
export type DashboardRegion = 'metrics' | 'panels';
export interface DashboardCard {
  id: string;
  region: DashboardRegion;
  label: string;
  available: (data: DashboardResponse | null) => boolean;
}
export interface DashboardPreferences {
  order: Record<DashboardRegion, string[]>;
  hidden: string[];
  sizes: Record<string, string>;
  heights: Record<string, number>;
}

export interface DailyPromotionOffer {
  key: string;
  plan: string;
  label: string;
  count: number;
  stale_count: number;
}

export interface DailyRegistrationRow {
  date: string;
  total?: number | null;
  counts?: Record<string, number> | null;
  accounts_total?: number | null;
  promotion_presence?: { eligible: number; none: number; unknown: number } | null;
  promoted_accounts_total?: number | null;
  offers?: DailyPromotionOffer[] | null;
  plans?: Record<string, number> | null;
  unpromoted_count?: number | null;
  query?: AccountQuerySpec;
  [key: string]: unknown;
}

export type DailyRegistrationSummary = Omit<DailyRegistrationRow, 'date'>;

export interface DailyRegistrationData {
  ok?: boolean;
  timezone?: string;
  date_from?: string | null;
  date_to?: string | null;
  recent_data_days?: RecentDataDays | null;
  data_day_count?: number;
  cohort_basis_label?: string;
  updated_at?: string | null;
  rows?: DailyRegistrationRow[];
  summary?: DailyRegistrationSummary | null;
  [key: string]: unknown;
}

export interface DailyRegistrationStatsState {
  data: DailyRegistrationData | null;
  loading: boolean;
  error: string;
  updatedAt: string | null;
  requestedRange: DailyRegistrationQuery | null;
  displayedRange: { from?: string; to?: string; recentDataDays?: RecentDataDays } | null;
  scopeCurrent: boolean;
  load(query?: DailyRegistrationQuery): Promise<void>;
}
