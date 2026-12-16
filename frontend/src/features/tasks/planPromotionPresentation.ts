import { rows } from './taskPresentationUtils';

export function promotionKind(r: Record<string, unknown>): string {
  const explicit = String(r.plus_promo_kind || '').toLowerCase();
  if (['free_trial', 'discount', 'other_promo', 'none', 'unknown'].includes(explicit)) return explicit;
  const percentage = Number(r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage);
  const campaign = String(r.plus_promo_campaign_id || r.plus_trial_campaign_id || '').toLowerCase();
  const text = [
    campaign,
    r.plus_promo_title || r.plus_trial_title,
    r.plus_promo_promotion_type,
    r.plus_promo_promotion_type_label || r.plus_trial_promotion_type_label,
  ]
    .join(' ')
    .toLowerCase();
  if (percentage === 100) return 'free_trial';
  if ((percentage > 0 && percentage < 100) || /pct-off|discount|% off/.test(text)) return 'discount';
  if (text.includes('free trial') || campaign.includes('-free') || campaign.includes('trial'))
    return 'free_trial';
  if (text.trim()) return 'other_promo';
  if (r.plus_discount_eligible === true) return 'discount';
  return r.plus_promo_eligible === true || r.plus_trial_eligible === true ? 'unknown' : 'none';
}

export function promotionPlanLabel(plan: unknown): string {
  return (
    ({ go: 'Go', plus: 'Plus', team: 'Team（Business）' } as Record<string, string>)[String(plan)] || 'Plus'
  );
}

export function promotions(r: Record<string, unknown>): Record<string, unknown>[] {
  if (Array.isArray(r.account_promotions))
    return ['go', 'plus', 'team'].flatMap((plan) => {
      const matches = rows(r.account_promotions).filter((item) => String(item.plan).toLowerCase() === plan);
      // 历史快照未记录 Team 时保留原有摘要语义，不额外插入待查询项。
      return matches.length
        ? matches.map((item) => ({ ...item, plan }))
        : plan === 'team'
          ? []
          : [{ plan, kind: 'unknown' }];
    });
  const plan = String(r.current_plan_type || r.plan_type || '').toLowerCase();
  return [
    { plan: 'go', kind: 'pending' },
    {
      plan: 'plus',
      kind: plan && plan !== 'free' ? 'not_applicable' : promotionKind(r),
      discount_percentage: r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage,
      duration_num_periods: r.plus_promo_duration_num_periods ?? r.plus_trial_duration_num_periods,
      duration_period: r.plus_promo_duration_period || r.plus_trial_duration_period,
    },
  ];
}

export function promotionLabel(item: Record<string, unknown>): string {
  const units: Record<string, string> = { month: '个月', year: '年', week: '周', day: '天' };
  const count = Number(item.duration_num_periods),
    unit = units[String(item.duration_period)];
  const duration = count > 0 && unit ? ` ${count}${unit}` : '';
  if (item.kind === 'free_trial') return `${item.plan === 'team' ? '免费试用' : '免费'}${duration}`;
  if (item.kind === 'discount') {
    const n = Number(item.discount_percentage);
    return `${n === 50 ? '五折' : n > 0 && n < 100 ? `减 ${n}%` : '折扣'}${duration}`;
  }
  return (
    (
      {
        other_promo: '其他优惠',
        none: '无优惠',
        unknown: '待复查',
        pending: '待查询',
        failed: '查询失败',
        cancelled: '已取消',
        not_applicable: '不适用',
      } as Record<string, string>
    )[String(item.kind)] || '待复查'
  );
}

export function bestPromotion(items: Record<string, unknown>[]): Record<string, unknown> {
  const priority: Record<string, number> = {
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
  const duration = (item: Record<string, unknown>) =>
    Number(item.duration_num_periods || 0) *
    ({ day: 1, week: 7, month: 30, year: 365 }[String(item.duration_period)] || 0);
  return (
    [...items].sort(
      (a, b) =>
        (priority[String(a.kind)] ?? 3) - (priority[String(b.kind)] ?? 3) ||
        (a.kind === 'discount'
          ? Number(b.discount_percentage || 0) - Number(a.discount_percentage || 0)
          : 0) ||
        (['free_trial', 'discount'].includes(String(a.kind)) ? duration(b) - duration(a) : 0) ||
        Number(b.plan === 'plus') - Number(a.plan === 'plus') ||
        Number(!!a.stale) - Number(!!b.stale),
    )[0] || { kind: 'pending' }
  );
}

export function offerText(items: Record<string, unknown>[], compact: boolean): string {
  const format = (item: Record<string, unknown>) =>
    `${['free_trial', 'discount', 'other_promo'].includes(String(item.kind)) ? `${promotionPlanLabel(item.plan)} ` : ''}${promotionLabel(item)}${item.stale ? ' · 历史' : ''}`;
  return compact
    ? format(bestPromotion(items))
    : items
        .map(
          (item) =>
            `${promotionPlanLabel(item.plan)}: ${promotionLabel(item)}${item.stale ? '（历史）' : ''}`,
        )
        .join('；');
}

export function countryPromotionGroups(
  r: Record<string, unknown>,
): { country: string; items: Record<string, unknown>[] }[] {
  if (Array.isArray(r.plan_check_countries) && !r.plan_check_countries.length) return [];
  const grouped = new Map<string, Record<string, unknown>[]>();
  for (const item of rows(r.account_promotions)) {
    const country = String(item.country || '')
      .trim()
      .toUpperCase();
    if (!country) continue;
    if (!grouped.has(country)) grouped.set(country, []);
    grouped.get(country)!.push({ ...item, country });
  }
  return [...grouped].map(([country, items]) => ({
    country,
    items: promotions({ account_promotions: items }),
  }));
}

export function promotionDetail(item: Record<string, unknown>): string {
  const parts = [`${promotionPlanLabel(item.plan)}: ${promotionLabel(item)}`];
  if (!['free_trial', 'discount', 'other_promo'].includes(String(item.kind))) return parts.join('；');
  const status = String(item.checkout_status || '');
  const country = String(item.country || '').toUpperCase(),
    checkoutCountry = String(item.checkout_country || '').toUpperCase();
  if (country && checkoutCountry && country !== checkoutCountry) return `${parts[0]}；支付方式: 待查询`;
  if (['failed', 'skipped'].includes(status)) {
    const error = String(item.checkout_error || '')
      .replace(/https?:\/\/[^\s；，]+/gi, '[链接已隐藏]')
      .replace(/\b(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))_[a-z0-9_-]+\b/gi, '[结账标识已隐藏]')
      .replace(/\b[^\s；，]*secret[^\s；，]*\b/gi, '[凭据已隐藏]')
      .slice(0, 240)
      .trim();
    const http = Number(item.checkout_http_status);
    parts.push(status === 'failed' ? '支付方式查询失败' : '支付方式待查询');
    if (error || (http >= 100 && http <= 599)) parts.push(error || `HTTP ${http}`);
    return parts.join('；');
  }
  const methods = Array.isArray(item.payment_method_types) ? item.payment_method_types : [];
  const methodLabels: Record<string, string> = { card: '银行卡', link: 'Link', upi: 'UPI' };
  const safeMethods = [
    ...new Set(
      methods
        .filter((value): value is string => typeof value === 'string')
        .map((value) => value.trim().toLowerCase())
        .filter(
          (value) =>
            /^[a-z][a-z0-9_-]{0,63}$/.test(value) &&
            !/^(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))(?:_|$)/.test(value) &&
            !value.includes('secret'),
        )
        .map((value) => methodLabels[value] || value),
    ),
  ];
  const amount = item.checkout_amount_due_minor,
    exponent = item.checkout_currency_exponent,
    currency = String(item.checkout_currency || '').toUpperCase();
  if (
    status === 'success' &&
    typeof amount === 'number' &&
    Number.isSafeInteger(amount) &&
    amount >= 0 &&
    typeof exponent === 'number' &&
    Number.isInteger(exponent) &&
    exponent >= 0 &&
    exponent <= 3 &&
    /^[A-Z]{3}$/.test(currency)
  ) {
    const digits = String(amount).padStart(exponent + 1, '0');
    parts.push(
      `实际应付: ${exponent ? `${digits.slice(0, -exponent)}.${digits.slice(-exponent)}`.replace(/\.?0+$/, '') : digits} ${currency}`,
    );
  }
  if (status === 'success' && ['cs_live', 'oaics'].includes(String(item.session_type)))
    parts.push(`结账会话: ${item.session_type}`);
  parts.push(`支付方式: ${safeMethods.join(' ') || (status === 'success' ? '未返回' : '待查询')}`);
  return parts.join('；');
}
