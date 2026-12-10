import type {OperationTask} from '../../api/tasks';
import {shortErrorLabel} from '../../shared/errorLabels';
import {formatDateTime} from '../../shared/time';
import {diagnosticLocation} from './diagnostic';
import {label} from './taskLabels';
import {admissionText, errorText, isActive, record, rows} from './taskPresentationUtils';

function promotionKind(r: Record<string, unknown>): string {
  const explicit = String(r.plus_promo_kind || '').toLowerCase();
  if (['free_trial', 'discount', 'other_promo', 'none', 'unknown'].includes(explicit)) return explicit;
  const percentage = Number(r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage);
  const campaign = String(r.plus_promo_campaign_id || r.plus_trial_campaign_id || '').toLowerCase();
  const text = [campaign, r.plus_promo_title || r.plus_trial_title, r.plus_promo_promotion_type,
    r.plus_promo_promotion_type_label || r.plus_trial_promotion_type_label].join(' ').toLowerCase();
  if (percentage === 100) return 'free_trial';
  if ((percentage > 0 && percentage < 100) || /pct-off|discount|% off/.test(text)) return 'discount';
  if (text.includes('free trial') || campaign.includes('-free') || campaign.includes('trial')) return 'free_trial';
  if (text.trim()) return 'other_promo';
  if (r.plus_discount_eligible === true) return 'discount';
  return r.plus_promo_eligible === true || r.plus_trial_eligible === true ? 'unknown' : 'none';
}

function promotionPlanLabel(plan: unknown): string {
  return ({go: 'Go', plus: 'Plus', team: 'Team（Business）'} as Record<string, string>)[String(plan)] || 'Plus';
}

function promotions(r: Record<string, unknown>): Record<string, unknown>[] {
  if (Array.isArray(r.account_promotions)) return ['go', 'plus', 'team'].flatMap(plan => {
    const matches = rows(r.account_promotions).filter(item => String(item.plan).toLowerCase() === plan);
    // 历史快照未记录 Team 时保留原有摘要语义，不额外插入待查询项。
    return matches.length ? matches.map(item => ({...item, plan})) : plan === 'team' ? [] : [{plan, kind: 'unknown'}];
  });
  const plan = String(r.current_plan_type || r.plan_type || '').toLowerCase();
  return [{plan: 'go', kind: 'pending'}, {plan: 'plus', kind: plan && plan !== 'free' ? 'not_applicable' : promotionKind(r),
    discount_percentage: r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage,
    duration_num_periods: r.plus_promo_duration_num_periods ?? r.plus_trial_duration_num_periods,
    duration_period: r.plus_promo_duration_period || r.plus_trial_duration_period}];
}

function promotionLabel(item: Record<string, unknown>): string {
  const units: Record<string, string> = {month: '个月', year: '年', week: '周', day: '天'};
  const count = Number(item.duration_num_periods), unit = units[String(item.duration_period)];
  const duration = count > 0 && unit ? ` ${count}${unit}` : '';
  if (item.kind === 'free_trial') return `${item.plan === 'team' ? '免费试用' : '免费'}${duration}`;
  if (item.kind === 'discount') {
    const n = Number(item.discount_percentage);
    return `${n === 50 ? '五折' : n > 0 && n < 100 ? `减 ${n}%` : '折扣'}${duration}`;
  }
  return ({other_promo: '其他优惠', none: '无优惠', unknown: '待复查', pending: '待查询', failed: '查询失败', cancelled: '已取消', not_applicable: '不适用'} as Record<string, string>)[String(item.kind)] || '待复查';
}

function bestPromotion(items: Record<string, unknown>[]): Record<string, unknown> {
  const priority: Record<string, number> = {free_trial: 0, discount: 1, other_promo: 2, unknown: 3, pending: 4, failed: 5, cancelled: 5, none: 6, not_applicable: 7};
  const duration = (item: Record<string, unknown>) => Number(item.duration_num_periods || 0) * ({day: 1, week: 7, month: 30, year: 365}[String(item.duration_period)] || 0);
  return [...items].sort((a, b) => (priority[String(a.kind)] ?? 3) - (priority[String(b.kind)] ?? 3)
    || (a.kind === 'discount' ? Number(b.discount_percentage || 0) - Number(a.discount_percentage || 0) : 0)
    || (['free_trial', 'discount'].includes(String(a.kind)) ? duration(b) - duration(a) : 0)
    || Number(b.plan === 'plus') - Number(a.plan === 'plus') || Number(!!a.stale) - Number(!!b.stale))[0] || {kind: 'pending'};
}

function offerText(items: Record<string, unknown>[], compact: boolean): string {
  const format = (item: Record<string, unknown>) => `${['free_trial', 'discount', 'other_promo'].includes(String(item.kind)) ? `${promotionPlanLabel(item.plan)} ` : ''}${promotionLabel(item)}${item.stale ? ' · 历史' : ''}`;
  return compact ? format(bestPromotion(items)) : items.map(item => `${promotionPlanLabel(item.plan)}: ${promotionLabel(item)}${item.stale ? '（历史）' : ''}`).join('；');
}

function countryPromotionGroups(r: Record<string, unknown>): {country: string; items: Record<string, unknown>[]}[] {
  if (Array.isArray(r.plan_check_countries) && !r.plan_check_countries.length) return [];
  const grouped = new Map<string, Record<string, unknown>[]>();
  for (const item of rows(r.account_promotions)) {
    const country = String(item.country || '').trim().toUpperCase();
    if (!country) continue;
    if (!grouped.has(country)) grouped.set(country, []);
    grouped.get(country)!.push({...item, country});
  }
  return [...grouped].map(([country, items]) => ({country, items: promotions({account_promotions: items})}));
}

export function planResult(r: Record<string, unknown>, status: string, compact = false): string {
  const prefix = r.current_plan_type ? `${compact ? '' : '套餐 '}${r.current_plan_type} · ` : '';
  const countriesDisabled = Array.isArray(r.plan_check_countries) && !r.plan_check_countries.length;
  const countries = countriesDisabled ? [] : rows(r.plan_check_country_results).filter(item => item.country);
  if (countries.length) {
    const success = countries.filter(item => item.status === 'success').length;
    const failed = countries.filter(item => ['failed', 'cancelled'].includes(String(item.status))).length;
    const active = countries.some(item => ['queued', 'running'].includes(String(item.status))) || ['queued', 'running'].includes(status);
    const state = failed === countries.length ? '全部失败' : ['failed', 'cancelled'].includes(status) && active
      ? status === 'cancelled' ? '已取消' : '查询中断' : failed && success ? '部分失败' : active ? '查询中' : '';
    const displays: {country: string; items: Record<string, unknown>[]}[] = countries.map(country => {
      const snapshot = record(country.result), hasSnapshot = !!Object.keys(snapshot).length && !!country.last_success_at;
      const pending = ['queued', 'running'].includes(String(country.status));
      const aborted = ['failed', 'cancelled'].includes(status);
      const items = country.status === 'success' ? promotions(snapshot).map(item => ({...item, stale: ['queued', 'running'].includes(status)}))
        : pending && !aborted ? [{kind: 'pending'}] : hasSnapshot ? promotions(snapshot).map(item => ({...item, stale: true}))
          : [{kind: country.status === 'cancelled' || status === 'cancelled' ? 'cancelled' : 'failed'}];
      return {country: String(country.country).toUpperCase(), items};
    });
    return prefix + [state, compact ? offerText(displays.flatMap(item => item.items), true)
      : displays.map(item => `${item.country} ${offerText(item.items, true)}`).join(' · ')].filter(Boolean).join(' · ');
  }
  const total = Number(r.country_total_count || (Array.isArray(r.plan_check_countries) ? r.plan_check_countries.length : 0));
  if (!countriesDisabled && total > 0) {
    const failed = Array.isArray(r.failed_countries) ? r.failed_countries
      .map(item => String(typeof item === 'object' ? record(item).country || '' : item || '').trim().toUpperCase()).filter(Boolean) : [];
    const success = Number(r.country_success_count || 0);
    const state = failed.length >= total && !success ? '全部失败' : failed.length && success ? '部分失败'
      : ['queued', 'running'].includes(status) ? '查询中' : '';
    const displays = countryPromotionGroups(r);
    const offers = displays.length ? compact ? offerText(displays.flatMap(item => item.items), true)
      : displays.map(item => `${item.country} ${offerText(item.items, true)}`).join(' · ')
      : Array.isArray(r.account_promotions) ? offerText(promotions(r), compact) : '';
    const summary = [state, !compact && failed.length ? `失败国家：${failed.join('、')}` : '', offers].filter(Boolean).join(' · ');
    if (summary) return prefix + summary;
  }
  if (!Array.isArray(r.account_promotions)) {
    const plan = String(r.current_plan_type || '');
    if (!plan) return '查询完成';
    return plan.toLowerCase() === 'free' ? `${prefix}Plus ${promotionLabel(promotions(r)[1]!)}` : `${compact ? '' : '套餐 '}${plan}`;
  }
  return prefix + offerText(promotions(r), compact);
}

function resultValue(task: OperationTask, compact = false): unknown {
  const status = String(task.status || '');
  if (status === 'queued') return admissionText(task) ? admissionText(task) : '等待执行';
  if (status === 'running') return '执行中';
  const result = record(task.result_summary);
  if (task.error_message) return errorText(task.error_info, task.error_message);
  if (task.task_type === 'registration' || task.task_type === 'registration_resume') {
    return label('target_status', task.target_status) || '注册执行已结束';
  }
  if (task.task_type === 'plan_check') return planResult(result, status, compact);
  if (task.task_type === 'deactivation_mail') {
    if (!Object.prototype.hasOwnProperty.call(result, 'detected')) return '-';
    return result.detected ? '发现封号邮件' : '未发现封号邮件';
  }
  if (task.task_type === 'live_check' || task.task_type === 'token_refresh') return result.ok ? '账号正常' : task.task_type === 'token_refresh' ? 'AT 刷新失败' : '查活失败';
  if (task.task_type === 'email_change') {
    if (result.email_change_confirmed) {
      return record(result.post_change_live_check).accepted ? '邮箱已换绑 · AT 刷新已排队' : '邮箱已换绑 · AT 刷新待处理';
    }
    return result.message || result.status || '邮箱换绑未完成';
  }
  if (['account_setup_retry','password_setup','password_change','password_reset_required','twofa_setup','twofa_change','account_completion'].includes(task.task_type)) return result.ok ? (result.message || '账号配置操作已完成') : (result.message || '账号配置操作失败');
  if (task.task_type === 'codex_retry') {
    if (result.ok) {
      const syncStatus = record(result.sub2api_sync).status;
      if (syncStatus === 'success') return '授权成功 · sub2api 已启用';
      if (syncStatus === 'failed') return '授权成功 · sub2api 同步失败';
      if (syncStatus === 'cancelled') return '授权成功 · sub2api 同步已停止';
      return result.credential_confirmed ? '授权成功 · 凭证已确认' : '授权成功';
    }
    if (['attention_required','request_unknown'].includes(String(result.status))) return '授权失败 · 未取得有效凭据';
    return result.message || result.status || '补跑失败';
  }
  if (task.task_type === 'codex_token_refresh') {
    if (!result.ok) return 'OAuth Token 刷新失败';
    return result.sub2_sync === 'failed' ? 'Token 已刷新 · sub2 同步失败' : 'OAuth Token 已刷新';
  }
  if (task.task_type === 'c2a_session_reimport') return result.ok ? (result.message || 'C2A AT 已从本地重新导入') : result.error_code || result.message || 'C2A 重新导入失败，请查看任务日志';
  if (task.task_type === 'sub2api_manual_upload') return result.ok ? '手动上传 Sub2API 已完成' : result.error_code || result.message || '手动上传失败，请查看任务日志';
  if (task.task_type === 'c2a_scan') {
    if (status !== 'success') return errorText(task.error_info, result.error_code || result.message || 'C2A 异常扫描未完成，请查看任务日志');
    const parts = result.continuation_only
      ? ['C2A 修复接续检查已完成']
      : ['C2A 异常扫描已完成', `异常 ${result.remote_errors ?? 0} 条`];
    parts.push(`刷新入队 ${result.refresh_queued ?? 0}`, `同步入队 ${result.sync_queued ?? 0}`);
    const reasonEntries = Array.isArray(result.reasons)
      ? rows(result.reasons)
      : Object.entries(record(result.reasons)).map(([code, count]) => ({code, count}));
    const reasons = reasonEntries.flatMap(({code, count}) => {
      if (typeof code !== 'string' || !/^[a-z0-9_.-]{1,100}$/i.test(code) || !Number.isSafeInteger(count) || Number(count) <= 0) return [];
      const label = shortErrorLabel({cause_code: code});
      return [`${label === shortErrorLabel() ? code : label} ${count}`];
    });
    if (reasons.length) parts.push(reasons.join('、'));
    return parts.join(' · ');
  }
  if (task.task_type === 'sub2api_scan') return status === 'success' ? 'Sub2API 异常扫描已完成' : result.error_code || result.message || '扫描未完成，请查看任务日志';
  return Object.keys(result).length ? JSON.stringify(result) : '-';
}

export function resultText(task: OperationTask, compact = false): string {
  return String(resultValue(task, compact));
}

/** 失败步骤优先使用诊断证据，保留历史 MFA 归因纠正。 */
export function failureStageText(task: OperationTask): string {
  if (isActive(task)) return '';
  if (task.diagnostic_state === 'stale') return '失败位置待重新核对';
  if (task.diagnostic_state === 'ready') {
    const location = diagnosticLocation(task.diagnostic?.primary?.location, value => label('stage', value));
    if (location) return `停止于 ${location}`;
    return task.status === 'success' ? '' : '失败位置未记录';
  }
  const summary = record(task.result_summary), diagnostics = record(summary.auth_diagnostics);
  const reported = String(task.failure_stage || summary.failure_stage || '');
  const operation = diagnostics.operation === 'password_email_fallback' ? diagnostics.cause_operation : diagnostics.operation;
  const mfa = ['token_refresh', 'live_check'].includes(task.task_type) && task.status !== 'success'
    && ['login_password', 'email_otp'].includes(reported) && ['mfa_verify', 'mfa_issue_challenge'].includes(String(operation));
  const classified = task.error_info?.stage;
  const stage = mfa ? 'mfa_challenge' : classified && !['unknown','complete','result','event','queued'].includes(classified) ? classified : reported;
  if (!stage) return '';
  const title = stage === reported && task.failure_stage_label ? task.failure_stage_label : label('stage', stage.replace(/_result$/, ''));
  return `失败于 ${title}`;
}

function promotionDetail(item: Record<string, unknown>): string {
  const parts = [`${promotionPlanLabel(item.plan)}: ${promotionLabel(item)}`];
  if (!['free_trial', 'discount', 'other_promo'].includes(String(item.kind))) return parts.join('；');
  const status = String(item.checkout_status || '');
  const country = String(item.country || '').toUpperCase(), checkoutCountry = String(item.checkout_country || '').toUpperCase();
  if (country && checkoutCountry && country !== checkoutCountry) return `${parts[0]}；支付方式: 待查询`;
  if (['failed', 'skipped'].includes(status)) {
    const error = String(item.checkout_error || '').replace(/https?:\/\/[^\s；，]+/gi, '[链接已隐藏]')
      .replace(/\b(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))_[a-z0-9_-]+\b/gi, '[结账标识已隐藏]')
      .replace(/\b[^\s；，]*secret[^\s；，]*\b/gi, '[凭据已隐藏]').slice(0, 240).trim();
    const http = Number(item.checkout_http_status);
    parts.push(status === 'failed' ? '支付方式查询失败' : '支付方式待查询');
    if (error || http >= 100 && http <= 599) parts.push(error || `HTTP ${http}`);
    return parts.join('；');
  }
  const methods = Array.isArray(item.payment_method_types) ? item.payment_method_types : [];
  const methodLabels: Record<string, string> = {card: '银行卡', link: 'Link', upi: 'UPI'};
  const safeMethods = [...new Set(methods.filter((value): value is string => typeof value === 'string').map(value => value.trim().toLowerCase())
    .filter(value => /^[a-z][a-z0-9_-]{0,63}$/.test(value) && !/^(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))(?:_|$)/.test(value) && !value.includes('secret'))
    .map(value => methodLabels[value] || value))];
  const amount = item.checkout_amount_due_minor, exponent = item.checkout_currency_exponent, currency = String(item.checkout_currency || '').toUpperCase();
  if (status === 'success' && typeof amount === 'number' && Number.isSafeInteger(amount) && amount >= 0 && typeof exponent === 'number' && Number.isInteger(exponent) && exponent >= 0 && exponent <= 3 && /^[A-Z]{3}$/.test(currency)) {
    const digits = String(amount).padStart(exponent + 1, '0');
    parts.push(`实际应付: ${exponent ? `${digits.slice(0, -exponent)}.${digits.slice(-exponent)}`.replace(/\.?0+$/, '') : digits} ${currency}`);
  }
  if (status === 'success' && ['cs_live', 'oaics'].includes(String(item.session_type))) parts.push(`结账会话: ${item.session_type}`);
  parts.push(`支付方式: ${safeMethods.join(' ') || (status === 'success' ? '未返回' : '待查询')}`);
  return parts.join('；');
}

/** 列表展开保留全部国家与优惠证据，摘要不会代替诊断详情。 */
export function resultDetails(task: OperationTask): string {
  if (task.task_type !== 'plan_check') return resultText(task);
  const r = record(task.result_summary);
  const parts = [resultText(task), ...rows(r.country_failures).map(item => `${item.country}：${item.summary || '诊断记录不完整'}`)];
  const disabled = Array.isArray(r.plan_check_countries) && !r.plan_check_countries.length;
  const countries = disabled ? [] : rows(r.plan_check_country_results).filter(item => item.country);
  if (!countries.length) {
    const groups = countryPromotionGroups(r);
    if (groups.length) parts.push(...groups.map(group => [
      `${group.country}${group.items.some(item => item.stale) ? '（历史）' : ''}`,
      ...group.items.map(promotionDetail),
    ].join('\n')));
    else parts.push(...promotions(r).map(promotionDetail));
  }
  for (const country of countries) {
    const snapshot = record(country.result), hasSnapshot = Object.keys(snapshot).length > 0 && !!country.last_success_at;
    const stale = country.status !== 'success' && hasSnapshot || ['queued', 'running'].includes(String(task.status));
    const context = [`${String(country.country).toUpperCase()}${stale ? '（历史）' : ''}`];
    if (country.status === 'success' || hasSnapshot) context.push(...promotions(snapshot).map(item => promotionDetail({...item, country: country.country})));
    else context.push(label('status', country.status));
    if (country.error || country.http_status) context.push(`本次查询${country.status === 'cancelled' ? '取消' : '失败'}: ${country.error || `HTTP ${country.http_status}`}`);
    if (country.checked_at) context.push(`查询于 ${formatDateTime(country.checked_at)}`);
    if (hasSnapshot && stale) context.push(`显示上次成功快照；上次成功查询: ${formatDateTime(country.last_success_at)}`);
    parts.push(context.join('\n'));
  }
  return parts.filter(Boolean).join('\n');
}
