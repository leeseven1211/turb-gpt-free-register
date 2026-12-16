import { asAccountRecord, type AccountRecord } from './accountFilterLabels';

export interface PromotionItem {
  plan: string;
  kind: string;
  title?: unknown;
  summary?: unknown;
  campaign_id?: unknown;
  discount_percentage?: unknown;
  duration_num_periods?: unknown;
  duration_period?: unknown;
  payment_method_types?: unknown;
  country?: unknown;
  checkout_country?: unknown;
  checkout_status?: unknown;
  checkout_amount_due_minor?: unknown;
  checkout_currency_exponent?: unknown;
  checkout_currency?: unknown;
  session_type?: unknown;
  checkout_error?: unknown;
  checkout_http_status?: unknown;
  stale?: boolean;
}

export interface CountryPromotionDisplay {
  country: string;
  items: PromotionItem[];
  stale: boolean;
  context: string;
  checkedAt?: number;
  queryContext?: string;
}

const VALID_KINDS = ['free_trial', 'discount', 'other_promo', 'none', 'unknown'] as const;

export function plusPromotionKind(row: object): string {
  const r = asAccountRecord(row);
  const explicit = String(r.plus_promo_kind ?? '')
    .trim()
    .toLowerCase();
  if (VALID_KINDS.includes(explicit as (typeof VALID_KINDS)[number])) return explicit;
  const percentageRaw = r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage;
  const percentage =
    percentageRaw === null || percentageRaw === undefined || percentageRaw === ''
      ? NaN
      : Number(percentageRaw);
  const campaignId = String(r.plus_promo_campaign_id ?? r.plus_trial_campaign_id ?? '')
    .trim()
    .toLowerCase();
  const searchable = [
    campaignId,
    r.plus_promo_title ?? r.plus_trial_title,
    r.plus_promo_promotion_type,
    r.plus_promo_promotion_type_label ?? r.plus_trial_promotion_type_label,
  ]
    .join(' ')
    .toLowerCase();
  if (percentage === 100) return 'free_trial';
  if (Number.isFinite(percentage) && percentage > 0 && percentage < 100) return 'discount';
  if (searchable.includes('pct-off') || searchable.includes('discount') || searchable.includes('% off'))
    return 'discount';
  if (searchable.includes('free trial') || campaignId.includes('-free') || campaignId.includes('trial'))
    return 'free_trial';
  if (searchable.trim()) return 'other_promo';
  if (r.plus_discount_eligible === true) return 'discount';
  if (r.plus_promo_eligible === true || r.plus_trial_eligible === true) return 'unknown';
  return 'none';
}

export function plusPromotionDuration(row: object): string {
  const r = asAccountRecord(row);
  const periods = r.plus_promo_duration_num_periods ?? r.plus_trial_duration_num_periods;
  if (periods === null || periods === undefined || periods === '') return '';
  const period = String(r.plus_promo_duration_period ?? r.plus_trial_duration_period ?? '').toLowerCase();
  const unit = period === 'month' ? '个月' : period === 'year' ? '年' : period;
  return unit ? ` ${String(periods)} ${unit}` : '';
}

export function plusPromotionLabel(row: object): string {
  const r = asAccountRecord(row);
  const kind = plusPromotionKind(r);
  const duration = plusPromotionDuration(r);
  if (kind === 'free_trial') return `免费${duration}`.trim();
  if (kind === 'discount') {
    const raw = r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage;
    const percentage = raw === null || raw === undefined || raw === '' ? NaN : Number(raw);
    const discount = percentage === 50 ? '五折' : Number.isFinite(percentage) ? `减 ${percentage}%` : '折扣';
    return `${discount}${duration}`.trim();
  }
  if (kind === 'other_promo') return '其他优惠';
  if (kind === 'unknown') return '历史优惠待复查';
  return '无优惠';
}

export function plusPromotionDetail(row: object): string {
  const r = asAccountRecord(row);
  const details = [plusPromotionLabel(r)];
  const title = r.plus_promo_title ?? r.plus_trial_title;
  const campaignId = r.plus_promo_campaign_id ?? r.plus_trial_campaign_id;
  if (title && title !== details[0]) details.push(String(title));
  if (campaignId) details.push(`活动 ${String(campaignId)}`);
  return details.join('；');
}

export function isFreeTrialPromotion(row: object): boolean {
  return plusPromotionKind(row) === 'free_trial';
}

export function promotionPlanLabel(plan: string): string {
  return ({ go: 'Go', plus: 'Plus', team: 'Team（Business）' } as Record<string, string>)[plan] || 'Plus';
}

export function accountPromotions(row: object): PromotionItem[] {
  const r = asAccountRecord(row);
  if (Array.isArray(r.account_promotions)) {
    const rawList = r.account_promotions as AccountRecord[];
    return ['go', 'plus', 'team'].flatMap((plan) => {
      const items = rawList.filter((item) => item && String(item.plan ?? '').toLowerCase() === plan);
      // 旧快照缺少 Team 时只在详情提示，不能影响既有优惠摘要的排序。
      if (!items.length) return plan === 'team' ? [] : [{ plan, kind: 'unknown' }];
      return items.map((item) => {
        const kind = String(item.kind ?? '').toLowerCase();
        return {
          ...(item as unknown as PromotionItem),
          plan,
          kind: VALID_KINDS.includes(kind as (typeof VALID_KINDS)[number]) ? kind : 'unknown',
        };
      });
    });
  }
  const plan = String(r.current_plan_type ?? r.plan_type ?? '').toLowerCase();
  return [
    { plan: 'go', kind: 'pending', summary: '旧查询未记录 Go 优惠，请重新查询套餐' },
    {
      plan: 'plus',
      kind: plan && plan !== 'free' ? 'not_applicable' : plusPromotionKind(r),
      title: r.plus_promo_title ?? r.plus_trial_title,
      campaign_id: r.plus_promo_campaign_id ?? r.plus_trial_campaign_id,
      discount_percentage: r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage,
      duration_num_periods: r.plus_promo_duration_num_periods ?? r.plus_trial_duration_num_periods,
      duration_period: r.plus_promo_duration_period ?? r.plus_trial_duration_period,
    },
  ];
}

export function accountCountryResultError(entry: AccountRecord | null | undefined): string {
  const error = String(entry?.error ?? '').trim();
  if (error) return error;
  const status = Number(entry?.http_status);
  return Number.isFinite(status) && status > 0 ? `HTTP ${status}` : '';
}

export function accountPromotionQueryTooltip(queryStatus: unknown, error = ''): string {
  const status = String(queryStatus ?? '').toLowerCase();
  if (status === 'queued') return '新任务排队中';
  if (status === 'running') return '新任务正在执行';
  if (status === 'failed') return `本次查询失败: ${error || '未知错误'}`;
  if (status === 'cancelled') return `本次查询已取消${error ? `: ${error}` : ''}`;
  return '';
}

export function accountCountryResultItems(entry: AccountRecord, overallStatus = ''): CountryPromotionDisplay {
  const country = String(entry?.country ?? '')
    .trim()
    .toUpperCase();
  const status = String(entry?.status ?? '')
    .trim()
    .toLowerCase();
  const overall = String(overallStatus ?? '')
    .trim()
    .toLowerCase();
  const result = entry?.result && typeof entry.result === 'object' ? (entry.result as AccountRecord) : null;
  const hasSnapshot = Boolean(result && Object.keys(result).length && entry?.last_success_at);
  const withMeta = (items: PromotionItem[], stale = false): PromotionItem[] =>
    items.map((item) => ({ ...item, country, stale }));
  const overallPending = ['queued', 'running'].includes(overall);
  const overallAborted = ['failed', 'cancelled'].includes(overall);

  if (status === 'success' && overallPending) {
    const items = result
      ? accountPromotions(result)
      : ['go', 'plus'].map((plan) => ({ plan, kind: 'unknown' }));
    return {
      country,
      items: withMeta(items, true),
      stale: true,
      context: `${country}：${overall === 'queued' ? '新任务排队中' : '新任务正在执行'}；沿用上次成功快照${entry?.checked_at ? `；上次成功查询: ${String(entry.checked_at)}` : ''}`,
    };
  }
  if (['queued', 'running'].includes(status) && overallAborted) {
    const cancelled = overall === 'cancelled';
    if (hasSnapshot && result) {
      return {
        country,
        items: withMeta(accountPromotions(result), true),
        stale: true,
        context: `${country}：${cancelled ? '已取消' : '查询中断'}；显示上次成功快照；上次成功查询: ${String(entry.last_success_at)}`,
      };
    }
    return {
      country,
      items: ['go', 'plus'].map((plan) => ({ plan, kind: cancelled ? 'cancelled' : 'failed', country })),
      stale: false,
      context: `${country}：${cancelled ? '已取消' : '查询中断'}`,
    };
  }
  if (status === 'queued' || status === 'running') {
    return {
      country,
      items: ['go', 'plus'].map((plan) => ({ plan, kind: 'pending', country })),
      stale: false,
      context: `${country}：${status === 'queued' ? '查询排队中' : '查询中'}${entry?.checked_at ? `；记录于 ${String(entry.checked_at)}` : ''}`,
    };
  }
  if (status === 'success') {
    const items = result
      ? accountPromotions(result)
      : ['go', 'plus'].map((plan) => ({ plan, kind: 'unknown' }));
    return {
      country,
      items: withMeta(items),
      stale: false,
      context: entry?.checked_at ? `${country}：查询于 ${String(entry.checked_at)}` : `${country}：查询完成`,
    };
  }
  const error = accountCountryResultError(entry) || (status === 'cancelled' ? '查询已取消' : '未知错误');
  if (hasSnapshot && result) {
    return {
      country,
      items: withMeta(accountPromotions(result), true),
      stale: true,
      context: `${country}：显示上次成功快照；上次成功查询: ${String(entry.last_success_at)}；本次查询${status === 'cancelled' ? '取消' : '失败'}: ${error}`,
    };
  }
  return {
    country,
    items: ['go', 'plus'].map((plan) => ({
      plan,
      kind: status === 'cancelled' ? 'cancelled' : 'failed',
      country,
    })),
    stale: false,
    context: `${country}：本次查询${status === 'cancelled' ? '取消' : '失败'}: ${error}`,
  };
}

export function accountCountryPromotionDisplays(row: object): CountryPromotionDisplay[] {
  const r = asAccountRecord(row);
  // 空数组是后端明确关闭多国查询的信号；历史国家结果必须留在数据中，但不能覆盖最新单次查询投影。
  if (Array.isArray(r.plan_check_countries) && r.plan_check_countries.length === 0) return [];
  const countryResults = Array.isArray(r.plan_check_country_results)
    ? (r.plan_check_country_results as AccountRecord[]).filter(
        (item) => item && String(item.country ?? '').trim(),
      )
    : [];
  if (countryResults.length) {
    return countryResults.map((item) => ({
      ...accountCountryResultItems(item, String(r.plan_check_status ?? '')),
      checkedAt:
        [item.checked_at, item.last_success_at]
          .map((value) => Date.parse(String(value ?? '')))
          .find(Number.isFinite) ?? 0,
      queryContext: ['failed', 'cancelled'].includes(String(item.status ?? '').toLowerCase())
        ? accountPromotionQueryTooltip(item.status, accountCountryResultError(item))
        : '',
    }));
  }
  const items = Array.isArray(r.account_promotions)
    ? accountPromotions(r).filter((item) => String(item.country ?? '').trim())
    : [];
  if (!items.length) return [];
  const grouped = new Map<string, PromotionItem[]>();
  items.forEach((item) => {
    const country = String(item.country ?? '')
      .trim()
      .toUpperCase();
    const list = grouped.get(country) ?? [];
    list.push({ ...item, country });
    grouped.set(country, list);
  });
  return [...grouped.entries()].map(([country, countryItems]) => ({
    country,
    items: ['go', 'plus', 'team'].flatMap((plan) => {
      const matches = countryItems.filter((item) => item.plan === plan);
      return matches.length ? matches : plan === 'team' ? [] : [{ plan, kind: 'unknown', country }];
    }),
    stale: countryItems.some((item) => item.stale === true),
    context: `${country}：${countryItems.some((item) => item.stale === true) ? '显示上次成功快照' : '查询结果'}`,
  }));
}
