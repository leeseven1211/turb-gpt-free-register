import type { OperationTask } from '../../api/tasks';
import { formatDateTime } from '../../shared/time';
import { label } from './taskLabels';
import { record, rows } from './taskPresentationUtils';
import {
  countryPromotionGroups,
  offerText,
  promotionDetail,
  promotionLabel,
  promotions,
} from './planPromotionPresentation';

export function planResult(r: Record<string, unknown>, status: string, compact = false): string {
  const prefix = r.current_plan_type ? `${compact ? '' : '套餐 '}${r.current_plan_type} · ` : '';
  const countriesDisabled = Array.isArray(r.plan_check_countries) && !r.plan_check_countries.length;
  const countries = countriesDisabled
    ? []
    : rows(r.plan_check_country_results).filter((item) => item.country);
  if (countries.length) {
    const success = countries.filter((item) => item.status === 'success').length;
    const failed = countries.filter((item) => ['failed', 'cancelled'].includes(String(item.status))).length;
    const active =
      countries.some((item) => ['queued', 'running'].includes(String(item.status))) ||
      ['queued', 'running'].includes(status);
    const state =
      failed === countries.length
        ? '全部失败'
        : ['failed', 'cancelled'].includes(status) && active
          ? status === 'cancelled'
            ? '已取消'
            : '查询中断'
          : failed && success
            ? '部分失败'
            : active
              ? '查询中'
              : '';
    const displays: { country: string; items: Record<string, unknown>[] }[] = countries.map((country) => {
      const snapshot = record(country.result),
        hasSnapshot = !!Object.keys(snapshot).length && !!country.last_success_at;
      const pending = ['queued', 'running'].includes(String(country.status));
      const aborted = ['failed', 'cancelled'].includes(status);
      const items =
        country.status === 'success'
          ? promotions(snapshot).map((item) => ({ ...item, stale: ['queued', 'running'].includes(status) }))
          : pending && !aborted
            ? [{ kind: 'pending' }]
            : hasSnapshot
              ? promotions(snapshot).map((item) => ({ ...item, stale: true }))
              : [{ kind: country.status === 'cancelled' || status === 'cancelled' ? 'cancelled' : 'failed' }];
      return { country: String(country.country).toUpperCase(), items };
    });
    return (
      prefix +
      [
        state,
        compact
          ? offerText(
              displays.flatMap((item) => item.items),
              true,
            )
          : displays.map((item) => `${item.country} ${offerText(item.items, true)}`).join(' · '),
      ]
        .filter(Boolean)
        .join(' · ')
    );
  }
  const total = Number(
    r.country_total_count || (Array.isArray(r.plan_check_countries) ? r.plan_check_countries.length : 0),
  );
  if (!countriesDisabled && total > 0) {
    const failed = Array.isArray(r.failed_countries)
      ? r.failed_countries
          .map((item) =>
            String(typeof item === 'object' ? record(item).country || '' : item || '')
              .trim()
              .toUpperCase(),
          )
          .filter(Boolean)
      : [];
    const success = Number(r.country_success_count || 0);
    const state =
      failed.length >= total && !success
        ? '全部失败'
        : failed.length && success
          ? '部分失败'
          : ['queued', 'running'].includes(status)
            ? '查询中'
            : '';
    const displays = countryPromotionGroups(r);
    const offers = displays.length
      ? compact
        ? offerText(
            displays.flatMap((item) => item.items),
            true,
          )
        : displays.map((item) => `${item.country} ${offerText(item.items, true)}`).join(' · ')
      : Array.isArray(r.account_promotions)
        ? offerText(promotions(r), compact)
        : '';
    const summary = [state, !compact && failed.length ? `失败国家：${failed.join('、')}` : '', offers]
      .filter(Boolean)
      .join(' · ');
    if (summary) return prefix + summary;
  }
  if (!Array.isArray(r.account_promotions)) {
    const plan = String(r.current_plan_type || '');
    if (!plan) return '查询完成';
    return plan.toLowerCase() === 'free'
      ? `${prefix}Plus ${promotionLabel(promotions(r)[1]!)}`
      : `${compact ? '' : '套餐 '}${plan}`;
  }
  return prefix + offerText(promotions(r), compact);
}

/** 列表展开保留全部国家与优惠证据，摘要不会代替诊断详情。 */
export function planResultDetails(task: OperationTask, summaryText: string): string {
  const r = record(task.result_summary);
  const parts = [
    summaryText,
    ...rows(r.country_failures).map((item) => `${item.country}：${item.summary || '诊断记录不完整'}`),
  ];
  const disabled = Array.isArray(r.plan_check_countries) && !r.plan_check_countries.length;
  const countries = disabled ? [] : rows(r.plan_check_country_results).filter((item) => item.country);
  if (!countries.length) {
    const groups = countryPromotionGroups(r);
    if (groups.length)
      parts.push(
        ...groups.map((group) =>
          [
            `${group.country}${group.items.some((item) => item.stale) ? '（历史）' : ''}`,
            ...group.items.map(promotionDetail),
          ].join('\n'),
        ),
      );
    else parts.push(...promotions(r).map(promotionDetail));
  }
  for (const country of countries) {
    const snapshot = record(country.result),
      hasSnapshot = Object.keys(snapshot).length > 0 && !!country.last_success_at;
    const stale =
      (country.status !== 'success' && hasSnapshot) || ['queued', 'running'].includes(String(task.status));
    const context = [`${String(country.country).toUpperCase()}${stale ? '（历史）' : ''}`];
    if (country.status === 'success' || hasSnapshot)
      context.push(
        ...promotions(snapshot).map((item) => promotionDetail({ ...item, country: country.country })),
      );
    else context.push(label('status', country.status));
    if (country.error || country.http_status)
      context.push(
        `本次查询${country.status === 'cancelled' ? '取消' : '失败'}: ${country.error || `HTTP ${country.http_status}`}`,
      );
    if (country.checked_at) context.push(`查询于 ${formatDateTime(country.checked_at)}`);
    if (hasSnapshot && stale)
      context.push(`显示上次成功快照；上次成功查询: ${formatDateTime(country.last_success_at)}`);
    parts.push(context.join('\n'));
  }
  return parts.filter(Boolean).join('\n');
}
