import type {
  CapabilitiesResponse,
  DashboardEmailSource,
  DashboardProxyLease,
  DashboardResponse,
} from '../../api/dashboard';
import { proxyLabel } from './useDashboard';

type DashboardAccountsCardData = NonNullable<DashboardResponse['accounts']>;
type DashboardCodexCardData = NonNullable<DashboardResponse['codex']>;
type DashboardProxyCardData = NonNullable<DashboardResponse['proxy']>;
type DashboardJobsCardData = NonNullable<DashboardResponse['jobs']> & { total: number };

export interface DashboardViewModel {
  emailCard: {
    emailSources: DashboardEmailSource[];
    emailIdle: number;
    emailNumber: string;
    emailTotal: number;
    emailUsed: number;
    emailBroken: number;
    emailTone: string;
    emailChip: string;
  };
  inventoryCards: {
    accounts: DashboardAccountsCardData;
    codex: DashboardCodexCardData;
    codexTone: string;
    plans: Array<{ key: string; label: string; count: number }>;
    planMax: number;
    planTotal: number;
    proxy: DashboardProxyCardData;
    leases: DashboardProxyLease[];
    remainingLeases: number;
    registrationProxyDisabled: boolean;
  };
  jobsCard: {
    jobs: DashboardJobsCardData;
    registrationDisabled: boolean;
    jobCounts: Record<string, number>;
    todayCounts: Record<string, number>;
    todayTotal: number;
    cumulative: Array<{ key: string; label: string; value: number; color: string }>;
  };
  pulse: Array<{
    id: string;
    label: string;
    value: string;
    badge: string;
    hint: string;
    tone: string;
    tab: string;
  }>;
  alerts: Array<{ tone: string; text: string; tab: string; label: string }>;
}

export const fmt = (value: unknown) => new Intl.NumberFormat('zh-CN').format(Number(value || 0));
export const num = (value: unknown) => Number(value || 0);
export const pct = (part: unknown, total: unknown) => {
  const all = num(total);
  return all > 0 ? Math.max(0, Math.min(100, Math.round((num(part) / all) * 100))) : 0;
};

const planLabels: Record<string, string> = {
  free: 'Free',
  free_trial_eligible: 'Free · 试用资格',
  free_half_price_eligible: 'Free · 半价资格',
  free_discount_eligible: 'Free · 折扣资格',
  free_promo_unknown: 'Free · 优惠待查',
  plus: 'Plus',
  pro: 'Pro',
  team: 'Team',
  go: 'Go',
  unknown: '未检测',
};

/** 只投影已有总览快照，不读取接口或持有页面状态。 */
export function dashboardViewModel(
  data: DashboardResponse | null | undefined,
  caps: CapabilitiesResponse | null | undefined,
): DashboardViewModel {
  const accounts: DashboardAccountsCardData = data?.accounts || {};
  const email = data?.email?.supply || {};
  const sources: DashboardEmailSource[] = Array.isArray(email?.sources)
    ? email.sources
    : Array.isArray(data?.email?.sources)
      ? data.email.sources
      : [];
  const emailSourcesAll = sources.filter((source) => source?.kind === 'local_pool');
  const emailSources = emailSourcesAll.filter((source) => num(source.total) > 0 || num(source.available) > 0);
  const emailIdle = Math.max(0, emailSourcesAll.length - emailSources.length);
  const emailAvailable = email?.status === 'error' ? '读取失败' : num(email?.available);
  const emailNumber = email?.status === 'error' ? '—' : fmt(emailAvailable);
  const emailTotal = num(email?.total);
  const emailUsed = num(email?.used);
  const emailBroken = num(email?.failed) + num(email?.disabled);
  const emailTone =
    email?.status === 'error'
      ? 'danger'
      : emailTotal > 0 && num(email?.available) === 0
        ? 'warn'
        : num(email?.available) > 0
          ? 'ok'
          : 'idle';
  const emailChip =
    email?.status === 'error'
      ? '读取失败'
      : emailTotal === 0
        ? '未配置'
        : num(email?.available) === 0
          ? '库存耗尽'
          : '库存正常';

  const codex = data?.codex || {};
  const codexTone = num(codex.pending) > 0 ? 'warn' : num(codex.total) > 0 ? 'ok' : 'idle';
  const plans = Object.entries(accounts?.plans || {})
    .map(([key, value]) => ({ key, label: planLabels[key] || key, count: num(value) }))
    .sort((a, b) => b.count - a.count);
  const planMax = Math.max(1, ...plans.map((plan) => plan.count));
  const planTotal = plans.reduce((total, plan) => total + plan.count, 0);

  const jobs: DashboardJobsCardData = { ...(data?.jobs || {}), total: num(data?.jobs?.total) };
  const registrationDisabled = caps?.features?.register?.enabled === false;
  const jobCounts = { ...(jobs?.counts || {}) };
  const todayCounts = { ...(jobs?.today_counts || {}) };
  const activeJobs = num(jobCounts.pending) + num(jobCounts.running) + num(jobCounts.stopping);
  const todayTotal = num(todayCounts.success) + num(todayCounts.partial_success) + num(todayCounts.failed);
  const cumulative = [
    { key: 'success', label: '成功', value: num(jobCounts.success), color: '#1f9d75' },
    { key: 'partial_success', label: '部分成功', value: num(jobCounts.partial_success), color: '#d99a2b' },
    { key: 'failed', label: '失败', value: num(jobCounts.failed), color: '#d9534f' },
    {
      key: 'cancelled',
      label: '停止/取消',
      value: num(jobCounts.stopped) + num(jobCounts.cancelled),
      color: '#98a2b3',
    },
  ].filter((item) => item.value > 0);
  const jobTone = activeJobs > 0 ? 'active' : num(todayCounts.failed) > 0 ? 'warn' : 'idle';

  const proxy: DashboardProxyCardData = data?.proxy || {};
  const leases: DashboardProxyLease[] = Array.isArray(proxy.leases) ? proxy.leases.slice(0, 3) : [];
  const remainingLeases = Math.max(0, num(proxy.active_leases) - leases.length);
  const registrationProxyDisabled = caps?.proxy?.registration?.enabled === false;
  const proxyTone = num(proxy.active_leases) > 0 ? 'ok' : 'idle';

  const pulse = [
    {
      id: 'email',
      label: '邮箱',
      value: emailNumber,
      badge:
        email?.status === 'error'
          ? '读取失败'
          : num(email?.available) === 0
            ? '库存耗尽'
            : `${emailNumber} 可用`,
      hint: num(email?.available) === 0 ? '库存耗尽' : `邮箱总量 ${fmt(emailTotal)}`,
      tone: emailTone,
      tab: 'outlook',
    },
    {
      id: 'accounts',
      label: '账号',
      value: fmt(accounts.active),
      badge: `${fmt(accounts.active)} 活跃`,
      hint: `归档 ${fmt(accounts.archived)}`,
      tone: 'ok',
      tab: 'accounts',
    },
    {
      id: 'codex',
      label: 'Codex',
      value: fmt(codex.total),
      badge: num(codex.pending) > 0 ? `待导 ${fmt(codex.pending)}` : `${fmt(codex.total)} 凭证`,
      hint: `待导出 ${fmt(codex.pending)}`,
      tone: codexTone,
      tab: 'codex',
    },
    {
      id: 'plans',
      label: '套餐',
      value: fmt(plans.length),
      badge: `${fmt(plans.length)} 类`,
      hint: `${fmt(planTotal)} 个已归类`,
      tone: 'ok',
      tab: 'accounts',
    },
    {
      id: 'proxy',
      label: '代理',
      value: fmt(proxy.active_leases),
      badge: num(proxy.active_leases) > 0 ? `${fmt(proxy.active_leases)} 出口` : proxyLabel(proxy.platform),
      hint: proxyLabel(proxy.platform),
      tone: proxyTone,
      tab: 'proxy-traffic',
    },
    {
      id: 'jobs',
      label: '任务',
      value: fmt(activeJobs),
      badge:
        activeJobs > 0
          ? `运行 ${fmt(activeJobs)}`
          : num(todayCounts.failed) > 0
            ? `异常 ${fmt(todayCounts.failed)}`
            : '空闲',
      hint: `累计 ${fmt(jobs.total)}`,
      tone: jobTone,
      tab: 'tasks',
    },
  ];

  const alerts: Array<{ tone: string; text: string; tab: string; label: string }> = [];
  if (email?.status === 'error') {
    alerts.push({
      tone: 'danger',
      text: '邮箱池统计读取失败，暂时无法判断可用库存。',
      tab: 'outlook',
      label: '检查邮箱池',
    });
  } else if (emailTotal > 0 && num(email?.available) === 0) {
    alerts.push({
      tone: 'warning',
      text: `邮箱池已用完（已用 ${fmt(emailUsed)} / 邮箱总量 ${fmt(emailTotal)}），新的注册任务取不到邮箱。`,
      tab: 'outlook',
      label: '添加邮箱库存',
    });
  }

  return {
    emailCard: {
      emailSources,
      emailIdle,
      emailNumber,
      emailTotal,
      emailUsed,
      emailBroken,
      emailTone,
      emailChip,
    },
    inventoryCards: {
      accounts,
      codex,
      codexTone,
      plans,
      planMax,
      planTotal,
      proxy,
      leases,
      remainingLeases,
      registrationProxyDisabled,
    },
    jobsCard: { jobs, registrationDisabled, jobCounts, todayCounts, todayTotal, cumulative },
    pulse,
    alerts: alerts.slice(0, 2),
  };
}
