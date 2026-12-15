import { asAccountRecord } from './accountFilterLabels';
import {
  accountCountryPromotionDisplays,
  accountCountryResultError,
  accountPromotionQueryTooltip,
  accountPromotions,
  promotionPlanLabel,
  type CountryPromotionDisplay,
  type PromotionItem,
} from './accountPromotionResults';
import {
  accountCountryTaskState,
  accountPromotionCheckoutAmount,
  accountPromotionCheckoutDetail,
  accountPromotionCheckoutError,
  accountPromotionCheckoutStatus,
  accountPromotionPaymentMethods,
} from './accountPromotionSummary';

export type { PromotionItem, CountryPromotionDisplay };
export {
  accountCountryResultError,
  accountCountryTaskState,
  accountPromotionCheckoutAmount,
  accountPromotionCheckoutDetail,
  accountPromotionCheckoutError,
  accountPromotionCheckoutStatus,
  accountPromotionPaymentMethods,
  accountPromotions,
  promotionPlanLabel,
};

export interface PromotionTagModel {
  plan: 'team' | 'plus' | 'go';
  label: string;
  toneClass: 'is-free' | 'is-discount' | 'is-muted';
  tooltip: string;
  accessible: string;
}

export interface PromotionCellModel {
  kind: 'promotion';
  tags: PromotionTagModel[];
}

export interface PromotionGroup {
  plan: string;
  items: PromotionItem[];
  lead: PromotionItem;
}

const PRIORITY: Record<string, number> = {
  free_trial: 0,
  discount: 1,
  other_promo: 2,
  unknown: 3,
  pending: 4,
  failed: 5,
  cancelled: 5,
  none: 6,
  not_applicable: 7,
};

export function compareAccountPromotions(a: PromotionItem, b: PromotionItem): number {
  const kind = (PRIORITY[a.kind] ?? 3) - (PRIORITY[b.kind] ?? 3);
  if (kind) return kind;
  if (['free_trial', 'discount'].includes(a.kind)) {
    const percentage = (item: PromotionItem) => {
      const value = Number(item.discount_percentage);
      return Number.isFinite(value) && value > 0 && value <= 100 ? value : 0;
    };
    const discount = percentage(b) - percentage(a);
    if (a.kind === 'discount' && discount) return discount;
    // 期限只用于展示排序，按近似天数比较，标签仍保留实际账单周期。
    const duration = (item: PromotionItem) => {
      const units: Record<string, number> = { day: 1, week: 7, month: 30, year: 365 };
      const count = typeof item.duration_num_periods === 'boolean' ? 0 : Number(item.duration_num_periods);
      return Number.isFinite(count) && count > 0
        ? count * (units[String(item.duration_period ?? '').toLowerCase()] || 0)
        : 0;
    };
    const length = duration(b) - duration(a);
    if (length) return length;
  }
  return Number(b.plan === 'plus') - Number(a.plan === 'plus');
}

export function accountPromotionLabel(item: PromotionItem): string {
  const periods = Number(item.duration_num_periods);
  const units: Record<string, string> = { month: '个月', year: '年', week: '周', day: '天' };
  const unit = units[String(item.duration_period ?? '').toLowerCase()];
  const duration = Number.isFinite(periods) && periods > 0 && unit ? ` ${periods}${unit}` : '';
  if (item.kind === 'free_trial') return `${item.plan === 'team' ? '免费试用' : '免费'}${duration}`;
  if (item.kind === 'discount') {
    const raw = item.discount_percentage;
    const percentage = raw === null || raw === undefined || raw === '' ? NaN : Number(raw);
    const discount =
      percentage === 50
        ? '五折'
        : Number.isFinite(percentage) && percentage > 0 && percentage < 100
          ? `减 ${percentage}%`
          : '折扣';
    return `${discount}${duration}`;
  }
  const labels: Record<string, string> = {
    other_promo: '其他优惠',
    none: '无优惠',
    unknown: '待复查',
    pending: '待查询',
    failed: '查询失败',
    cancelled: '已取消',
    not_applicable: '不适用',
  };
  return labels[item.kind] || '待复查';
}

export function accountPromotionDetail(item: PromotionItem, context = ''): string {
  const label = `${promotionPlanLabel(item.plan)}: ${accountPromotionLabel(item)}`;
  const details = [label];
  if (item.summary && item.summary !== accountPromotionLabel(item)) details.push(String(item.summary));
  if (item.title) details.push(String(item.title));
  if (item.campaign_id) details.push(`活动 ${String(item.campaign_id)}`);
  if (['free_trial', 'discount', 'other_promo'].includes(item.kind))
    details.push(...accountPromotionCheckoutDetail(item));
  if (context) details.push(context);
  return details.join('；');
}

export function accountPromotionDisplay(row: object): { items: PromotionItem[]; context: string } {
  const r = asAccountRecord(row);
  const status = String(r.plan_check_status ?? '').toLowerCase();
  if (['queued', 'running'].includes(status)) {
    const stamp = status === 'queued' ? r.plan_check_queued_at : r.plan_check_started_at;
    return {
      items: ['go', 'plus'].map((plan) => ({ plan, kind: 'pending' })),
      context: `套餐查询${status === 'queued' ? '排队中' : '正在执行'}${stamp ? `: ${String(stamp)}` : ''}`,
    };
  }
  if (status === 'failed') {
    const error = `本次查询失败: ${String(r.plan_check_error ?? '未知错误')}`;
    if (r.plan_last_success_at)
      return {
        items: accountPromotions(r),
        context: `显示上次成功快照；上次成功查询: ${String(r.plan_last_success_at)}；${error}`,
      };
    return { items: ['go', 'plus'].map((plan) => ({ plan, kind: 'failed' })), context: error };
  }
  if (status !== 'success' && r.plan_check_ok !== true) {
    return { items: ['go', 'plus'].map((plan) => ({ plan, kind: 'pending' })), context: '尚未查询套餐优惠' };
  }
  return {
    items: accountPromotions(r),
    context: r.plan_checked_at ? `查询于 ${String(r.plan_checked_at)}` : '',
  };
}

export function accountPromotionTone(item: PromotionItem): 'success' | 'danger' | 'warning' | 'neutral' {
  if (item.kind === 'free_trial') return 'success';
  if (item.kind === 'failed' || item.kind === 'cancelled') return 'danger';
  return ['discount', 'other_promo', 'unknown', 'pending'].includes(item.kind) ? 'warning' : 'neutral';
}

export function accountPromotionGroups(items: readonly PromotionItem[]): PromotionGroup[] {
  return ['go', 'plus', 'team'].map((plan) => {
    const matches = items.filter((item) => item.plan === plan).sort(compareAccountPromotions);
    if (plan === 'team' && !matches.length)
      matches.push({ plan, kind: 'pending', summary: '旧查询未记录 Team（Business）优惠，请重新查询套餐' });
    return { plan, items: matches, lead: matches[0]! };
  });
}

export function accountPromotionGroupLabel(group: PromotionGroup): string {
  const extra = group.items.length > 1 ? ` +${group.items.length - 1}` : '';
  return `${promotionPlanLabel(group.plan)}: ${accountPromotionLabel(group.lead)}${extra}`;
}

export function accountPromotionGroupDetail(group: PromotionGroup, context = ''): string {
  const details = group.items.map((item) => accountPromotionDetail(item));
  if (context) details.push(context);
  return details.join('；');
}

export function accountCountryPromotionBest(display: CountryPromotionDisplay): PromotionItem {
  return [...(display?.items || [])].sort(compareAccountPromotions)[0] || { plan: 'go', kind: 'unknown' };
}

export function accountCountryPromotionDetail(display: CountryPromotionDisplay): string {
  const details = accountPromotionGroups(display?.items || [])
    .flatMap((group) => group.items)
    .map((item) => accountPromotionDetail(item));
  return [details.join('；'), display?.context || ''].filter(Boolean).join('；');
}

export function accountCountryTaskSummary(row: object, overallTaskStatus = '', compact = false): string {
  const r = asAccountRecord(row);
  const status = accountCountryTaskState(r, overallTaskStatus);
  if (!status) return '';
  const displays = accountCountryPromotionDisplays({
    ...r,
    plan_check_status: r.plan_check_status || overallTaskStatus,
  });
  const offerBest = [...displays.flatMap((d) => d.items)].sort(
    (a, b) => compareAccountPromotions(a, b) || Number(Boolean(a.stale)) - Number(Boolean(b.stale)),
  )[0];
  const offers = compact
    ? !offerBest
      ? '待查询'
      : [
          `${['free_trial', 'discount', 'other_promo'].includes(offerBest.kind) ? `${promotionPlanLabel(offerBest.plan)} ` : ''}${accountPromotionLabel(offerBest)}`,
          offerBest.stale ? '历史' : '',
        ]
          .filter(Boolean)
          .join(' · ')
    : displays
        .map((display) => {
          const best = accountCountryPromotionBest(display);
          const label = accountPromotionLabel(best);
          const plan = ['free_trial', 'discount', 'other_promo'].includes(best.kind)
            ? `${promotionPlanLabel(best.plan)}: `
            : '';
          return `${display.country} ${plan}${label}`;
        })
        .join(' · ');
  return [status.state, compact ? '' : status.failedText, offers].filter(Boolean).join(' · ');
}

export function buildPromotionCellModel(row: object): PromotionCellModel {
  const r = asAccountRecord(row);
  const countries = accountCountryPromotionDisplays(r);
  const display = countries.length ? null : accountPromotionDisplay(r);
  const historical = r.plan_check_status === 'failed' && Boolean(r.plan_last_success_at);
  const items = countries.length
    ? countries.flatMap((country) => country.items)
    : display!.items.map((item) => ({ ...item, stale: item.stale || historical }));
  const query = accountPromotionQueryTooltip(r.plan_check_status, String(r.plan_check_error ?? ''));
  const tags: PromotionTagModel[] = (['team', 'plus', 'go'] as const).map((plan) => {
    const matches = items.filter((item) => item.plan === plan);
    const best = matches.sort(
      (left, right) =>
        compareAccountPromotions(left, right) || Number(Boolean(left.stale)) - Number(Boolean(right.stale)),
    )[0] || { plan, kind: 'pending' };
    const label = { team: 'Team', plus: 'Plus', go: 'Go' }[plan];
    const missing: PromotionItem = {
      plan,
      kind: 'pending',
      summary: `旧查询未记录 ${promotionPlanLabel(plan)} 优惠，请重新查询套餐`,
    };
    const details = countries.length
      ? countries.map((country) => {
          const countryMatches = country.items.filter((item) => item.plan === plan);
          const offers = countryMatches.length ? countryMatches : [missing];
          return [
            ...offers.map(
              (item) =>
                `${country.country}${country.stale ? '（历史）' : ''} ${accountPromotionDetail(item)}`,
            ),
            country.context,
            country.queryContext,
          ]
            .filter(Boolean)
            .join('\n');
        })
      : [
          ...(matches.length ? matches : [missing]).map((item) => {
            const country = String(item.country ?? r.plan_promotion_country ?? '国家未记录')
              .trim()
              .toUpperCase();
            return `${country}${item.stale ? '（历史）' : ''} ${accountPromotionDetail(item)}`;
          }),
          display!.context,
        ];
    const toneClass: PromotionTagModel['toneClass'] =
      best.kind === 'free_trial'
        ? 'is-free'
        : best.kind === 'discount' && Number(best.discount_percentage) === 50
          ? 'is-discount'
          : 'is-muted';
    return {
      plan,
      label,
      toneClass,
      tooltip: [...details, query].filter(Boolean).join('\n'),
      accessible: `${label}：${accountPromotionLabel(best)}${best.stale ? '（历史）' : ''}`,
    };
  });
  return { kind: 'promotion', tags };
}
