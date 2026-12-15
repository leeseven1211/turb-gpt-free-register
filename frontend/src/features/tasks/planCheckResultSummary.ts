import type { OperationTask } from '../../api/tasks';
import { formatDateTime, label, record, resultDetails } from './presentation';
import {
  hasPromotionResult,
  hasSpecificError,
  list,
  summary,
  text,
  unconfirmed,
  type TaskResultSummary,
} from './resultSummaryShared';

export function planSummary(task: OperationTask, errorLabel: string): TaskResultSummary {
  const r = record(task.result_summary),
    status = text(task.status);
  const disabled = Array.isArray(r.plan_check_countries) && r.plan_check_countries.length === 0;
  const countries = disabled ? [] : list(r.plan_check_country_results).filter((country) => country.country);
  const successCount = countries.length
    ? countries.filter((country) => country.status === 'success').length
    : Number(r.country_success_count || 0);
  const failedCount = countries.length
    ? countries.filter((country) => ['failed', 'cancelled'].includes(text(country.status))).length
    : !disabled && Array.isArray(r.failed_countries)
      ? r.failed_countries.length
      : 0;
  const total = countries.length || (!disabled ? Number(r.country_total_count || 0) : 0);
  const offers: Record<string, unknown>[] = countries.length
    ? countries.flatMap((country) => {
        const current = country.status === 'success';
        const snapshot = record(country.result);
        if (!current && !country.last_success_at) return [];
        return list(snapshot.account_promotions).map((offer) => ({
          ...offer,
          stale: !current || offer.stale === true,
        }));
      })
    : list(r.account_promotions);
  const historical =
    offers.some((offer) => offer.stale === true) ||
    countries.some(
      (country) =>
        country.status !== 'success' &&
        country.last_success_at &&
        Object.keys(record(country.result)).length > 0,
    );
  if ((failedCount > 0 && successCount > 0) || (!disabled && r.plan_check_partial === true))
    return summary('部分失败', 'warning', historical ? '含历史数据' : undefined);
  if (total > 0 && failedCount >= total)
    return historical ? summary('查询失败', 'danger', '含历史数据') : summary(errorLabel, 'danger');
  if (hasSpecificError(task)) return summary(errorLabel, 'danger');
  if (
    unconfirmed.has(status) ||
    unconfirmed.has(text(task.internal_status)) ||
    unconfirmed.has(text(r.status))
  )
    return summary('查询待确认', 'warning', historical ? '含历史数据' : undefined);
  if (task.error_message || task.error_info || status === 'failed' || r.ok === false)
    return historical ? summary('查询失败', 'danger', '含历史数据') : summary(errorLabel, 'danger');
  if (status === 'partial_success')
    return summary('部分完成', 'warning', historical ? '含历史数据' : undefined);
  if (countries.some((country) => ['queued', 'running'].includes(text(country.status))))
    return summary('部分仍待查询', 'warning');
  if (!Object.keys(r).length) return summary('套餐结果缺失', 'warning');
  const plan =
    (
      {
        free: '免费套餐',
        plus: 'Plus',
        go: 'Go',
        pro: 'Pro',
        team: '团队套餐',
        business: '商业套餐',
        enterprise: '企业套餐',
      } as Record<string, string>
    )[text(r.current_plan_type || r.plan_type)] || '已查询';
  if (historical) return summary(plan, 'warning', '含历史数据');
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
  const offer = [...offers].sort(
    (a, b) =>
      (priority[text(a.kind)] ?? 3) - (priority[text(b.kind)] ?? 3) ||
      Number(b.plan === 'plus') - Number(a.plan === 'plus'),
  )[0];
  if (offer) {
    const offerPlan =
      offer.plan === 'plus' ? 'Plus' : offer.plan === 'go' ? 'Go' : offer.plan === 'team' ? 'Team' : '';
    const label =
      (
        {
          free_trial: `${offerPlan}${offer.plan === 'team' ? '试用' : '免费'}`,
          discount: `${offerPlan}折扣`,
          other_promo: '其他优惠',
          none: '无优惠',
          not_applicable: '优惠不适用',
          unknown: '优惠待复查',
          pending: '优惠待查询',
          failed: '优惠查询失败',
          cancelled: '优惠已取消',
        } as Record<string, string>
      )[text(offer.kind)] || '优惠待复查';
    return summary(
      plan,
      ['unknown', 'pending', 'failed', 'cancelled'].includes(text(offer.kind)) ? 'warning' : 'success',
      label,
    );
  }
  // Legacy single-country records use explicit promotion evidence; absence is not “no offers”.
  if (r.plus_trial_eligible === true || r.plus_promo_kind === 'free_trial')
    return summary(plan, 'success', 'Plus免费');
  if (r.plus_discount_eligible === true || r.plus_promo_kind === 'discount')
    return summary(plan, 'success', 'Plus折扣');
  if (r.plus_promo_kind === 'none' || r.plus_promo_eligible === false)
    return summary(plan, 'success', '无优惠');
  return summary(plan, 'neutral', '优惠待复查');
}

export function planCheckBusinessDetails(task: OperationTask, businessTask: OperationTask): string[] {
  const r = record(task.result_summary);
  const disabled = Array.isArray(r.plan_check_countries) && !r.plan_check_countries.length;
  const countries = disabled ? [] : list(r.plan_check_country_results).filter((item) => item.country);
  const promotionCountries = countries.filter((item) => hasPromotionResult(record(item.result)));
  const plan =
    typeof (r.current_plan_type || r.plan_type) === 'string'
      ? String(r.current_plan_type || r.plan_type)
      : '';
  const parts =
    hasPromotionResult(r) || promotionCountries.length
      ? [
          resultDetails({
            ...businessTask,
            result_summary: {
              ...r,
              current_plan_type: plan,
              plan_check_country_results: promotionCountries,
            },
          }),
        ]
      : [
          plan ? `套餐 ${plan}` : '',
          ...list(r.country_failures).map((item) =>
            item.country && item.summary ? `${item.country}：${item.summary}` : '',
          ),
          !disabled && Array.isArray(r.failed_countries) && r.failed_countries.length
            ? `失败国家：${r.failed_countries
                .map((item) => (typeof item === 'string' ? item : String(record(item).country || '')))
                .filter(Boolean)
                .join('、')}`
            : '',
        ].filter(Boolean);
  if (
    countries.length !== promotionCountries.length &&
    (hasPromotionResult(r) || promotionCountries.length)
  ) {
    // 优惠证据按国家筛选，整体查询结论仍由完整国家集合决定。
    const overall = planSummary(businessTask, '查询失败');
    const headline = [plan ? `套餐 ${plan}` : '', overall.label, overall.secondary]
      .filter(Boolean)
      .join(' · ');
    parts[0] = [headline, ...parts[0]!.split('\n').slice(1)].join('\n');
  }
  // 只有套餐名的国家快照没有优惠证据，不能交给旧优惠兜底推断无优惠。
  for (const country of countries.filter((item) => !hasPromotionResult(record(item.result)))) {
    const snapshot = record(country.result),
      hasSnapshot = Object.keys(snapshot).length > 0 && !!country.last_success_at;
    const stale =
      (country.status !== 'success' && hasSnapshot) || ['queued', 'running'].includes(String(task.status));
    const context = [`${String(country.country).toUpperCase()}${stale ? '（历史）' : ''}`];
    const countryPlan = snapshot.current_plan_type || snapshot.plan_type;
    context.push(
      (country.status === 'success' || hasSnapshot) && typeof countryPlan === 'string'
        ? `套餐 ${countryPlan}`
        : label('status', country.status),
    );
    if (country.error || country.http_status)
      context.push(
        `本次查询${country.status === 'cancelled' ? '取消' : '失败'}: ${country.error || `HTTP ${country.http_status}`}`,
      );
    if (country.checked_at) context.push(`查询于 ${formatDateTime(country.checked_at)}`);
    if (hasSnapshot && stale)
      context.push(`显示上次成功快照；上次成功查询: ${formatDateTime(country.last_success_at)}`);
    parts.push(context.join('\n'));
  }
  return parts;
}
