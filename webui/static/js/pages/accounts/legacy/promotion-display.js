function _accountPromotionLabel(item) {
  const periods = Number(item.duration_num_periods);
  const units = {month: '个月', year: '年', week: '周', day: '天'};
  const unit = units[String(item.duration_period || '').toLowerCase()];
  const duration = Number.isFinite(periods) && periods > 0 && unit ? ` ${periods}${unit}` : '';
  if (item.kind === 'free_trial') return `${item.plan === 'team' ? '免费试用' : '免费'}${duration}`;
  if (item.kind === 'discount') {
    const raw = item.discount_percentage;
    const percentage = raw === null || raw === undefined || raw === '' ? NaN : Number(raw);
    const discount = percentage === 50 ? '五折' : (Number.isFinite(percentage) && percentage > 0 && percentage < 100 ? `减 ${percentage}%` : '折扣');
    return `${discount}${duration}`;
  }
  const labels = {other_promo: '其他优惠', none: '无优惠', unknown: '待复查', pending: '待查询', failed: '查询失败', cancelled: '已取消', not_applicable: '不适用'};
  return labels[item.kind] || '待复查';
}
function _accountPromotionDetail(item, context = '') {
  const label = `${_promotionPlanLabel(item.plan)}: ${_accountPromotionLabel(item)}`;
  const details = [label];
  if (item.summary && item.summary !== _accountPromotionLabel(item)) details.push(String(item.summary));
  if (item.title) details.push(String(item.title));
  if (item.campaign_id) details.push(`活动 ${item.campaign_id}`);
  if (['free_trial', 'discount', 'other_promo'].includes(item.kind)) details.push(..._accountPromotionCheckoutDetail(item));
  if (context) details.push(context);
  return details.join('；');
}
function _accountPromotionDisplay(r) {
  const status = String(r.plan_check_status || '').toLowerCase();
  if (['queued', 'running'].includes(status)) {
    const stamp = status === 'queued' ? r.plan_check_queued_at : r.plan_check_started_at;
    return {items: ['go', 'plus'].map(plan => ({plan, kind: 'pending'})), context: `套餐查询${status === 'queued' ? '排队中' : '正在执行'}${stamp ? `: ${stamp}` : ''}`};
  }
  if (status === 'failed') {
    const error = `本次查询失败: ${r.plan_check_error || '未知错误'}`;
    if (r.plan_last_success_at) return {items: _accountPromotions(r), context: `显示上次成功快照；上次成功查询: ${r.plan_last_success_at}；${error}`};
    return {items: ['go', 'plus'].map(plan => ({plan, kind: 'failed'})), context: error};
  }
  if (status !== 'success' && r.plan_check_ok !== true) {
    return {items: ['go', 'plus'].map(plan => ({plan, kind: 'pending'})), context: '尚未查询套餐优惠'};
  }
  return {items: _accountPromotions(r), context: r.plan_checked_at ? `查询于 ${r.plan_checked_at}` : ''};
}
function _accountPromotionTone(item) {
  if (item.kind === 'free_trial') return 'success';
  if (item.kind === 'failed') return 'danger';
  if (item.kind === 'cancelled') return 'danger';
  return ['discount', 'other_promo', 'unknown', 'pending'].includes(item.kind) ? 'warning' : 'neutral';
}
function _compareAccountPromotions(a, b) {
  const priority = {free_trial: 0, discount: 1, other_promo: 2, unknown: 3, pending: 4, failed: 5, cancelled: 5, none: 6, not_applicable: 7};
  const kind = (priority[a.kind] ?? 3) - (priority[b.kind] ?? 3);
  if (kind) return kind;
  if (['free_trial', 'discount'].includes(a.kind)) {
    const percentage = item => {
      const value = Number(item.discount_percentage);
      return Number.isFinite(value) && value > 0 && value <= 100 ? value : 0;
    };
    const discount = percentage(b) - percentage(a);
    if (a.kind === 'discount' && discount) return discount;
    // 期限只用于展示排序，按近似天数比较，标签仍保留实际账单周期。
    const duration = item => {
      const units = {day: 1, week: 7, month: 30, year: 365};
      const count = typeof item.duration_num_periods === 'boolean' ? 0 : Number(item.duration_num_periods);
      return Number.isFinite(count) && count > 0 ? count * (units[String(item.duration_period || '').toLowerCase()] || 0) : 0;
    };
    const length = duration(b) - duration(a);
    if (length) return length;
  }
  return Number(b.plan === 'plus') - Number(a.plan === 'plus');
}
function _accountPromotionGroups(items) {
  return ['go', 'plus', 'team'].map(plan => {
    const matches = items.filter(item => item.plan === plan).sort(_compareAccountPromotions);
    if (plan === 'team' && !matches.length) matches.push({plan, kind: 'pending', summary: '旧查询未记录 Team（Business）优惠，请重新查询套餐'});
    return {plan, items: matches, lead: matches[0]};
  });
}
function _accountPromotionGroupLabel(group) {
  const extra = group.items.length > 1 ? ` +${group.items.length - 1}` : '';
  return `${_promotionPlanLabel(group.plan)}: ${_accountPromotionLabel(group.lead)}${extra}`;
}
function _accountPromotionGroupDetail(group, context = '') {
  const details = group.items.map(item => _accountPromotionDetail(item));
  if (context) details.push(context);
  return details.join('；');
}
function _accountPlanPromotion(items, plan) {
  return items.filter(item => item.plan === plan)
    .sort((left, right) => _compareAccountPromotions(left, right) || Number(Boolean(left.stale)) - Number(Boolean(right.stale)))[0]
    || {plan, kind: 'pending'};
}
function _accountPromotionPaymentMethods(item) {
  // 支付方式必须属于该套餐活动，不能按国家推断或借用 Go 的结账结果。
  const methods = Array.isArray(item.payment_method_types) ? item.payment_method_types : [];
  const labels = {card: '银行卡', link: 'Link', upi: 'UPI'};
  return [...new Set(methods.filter(value => typeof value === 'string').map(value => value.trim().toLowerCase()).filter(value => {
    // 仅接受支付方式代码，避免把链接、会话标识或凭据误显示成支付方式。
    return /^[a-z][a-z0-9_-]{0,63}$/.test(value) && !/^(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))(?:_|$)/.test(value) && !value.includes('secret');
  }).map(method => {
    return Object.hasOwn(labels, method) ? labels[method] : method;
  }))];
}
function _accountPromotionCheckoutStatus(item) {
  const country = String(item.country || '').trim().toUpperCase();
  const checkoutCountry = String(item.checkout_country || '').trim().toUpperCase();
  if (country && checkoutCountry && country !== checkoutCountry) return 'mismatched';
  const status = String(item.checkout_status || '').toLowerCase();
  return ['success', 'failed', 'skipped'].includes(status) ? status : '';
}
function _accountPromotionCheckoutAmount(item) {
  const amount = item.checkout_amount_due_minor;
  const exponent = item.checkout_currency_exponent;
  const currency = typeof item.checkout_currency === 'string' ? item.checkout_currency.trim().toUpperCase() : '';
  if (!Number.isSafeInteger(amount) || amount < 0 || !Number.isInteger(exponent) || exponent < 0 || exponent > 3 || !/^[A-Z]{3}$/.test(currency)) return '';
  const digits = String(amount).padStart(exponent + 1, '0');
  const value = exponent ? `${digits.slice(0, -exponent)}.${digits.slice(-exponent)}`.replace(/\.?0+$/, '') : digits;
  return `${value} ${currency}`;
}
function _accountPromotionCheckoutSession(item) {
  const type = String(item.session_type || '').toLowerCase();
  return ['cs_live', 'oaics'].includes(type) ? type : '';
}
function _accountPromotionCheckoutError(item) {
  // 后端只保存安全错误摘要；前端仍过滤意外传入的完整链接和结账凭据。
  const error = typeof item.checkout_error === 'string' ? item.checkout_error : '';
  return error.replace(/https?:\/\/[^\s；，]+/gi, '[链接已隐藏]')
    .replace(/\b(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))_[a-z0-9_-]+\b/gi, '[结账标识已隐藏]')
    .replace(/\b[^\s；，]*secret[^\s；，]*\b/gi, '[凭据已隐藏]').slice(0, 240).trim();
}
function _accountPromotionCheckoutDetail(item) {
  const status = _accountPromotionCheckoutStatus(item);
  if (status === 'failed' || status === 'skipped') {
    const error = _accountPromotionCheckoutError(item);
    const httpStatus = item.checkout_http_status;
    const http = Number.isInteger(httpStatus) && httpStatus >= 100 && httpStatus <= 599 ? `HTTP ${httpStatus}` : '';
    return [status === 'failed' ? '支付方式查询失败' : '支付方式待查询', error || http].filter(Boolean);
  }
  if (status === 'mismatched') return ['支付方式: 待查询'];
  const methods = _accountPromotionPaymentMethods(item);
  const amount = status === 'success' ? _accountPromotionCheckoutAmount(item) : '';
  const session = status === 'success' ? _accountPromotionCheckoutSession(item) : '';
  return [amount ? `实际应付: ${amount}` : '', session ? `结账会话: ${session}` : '', `支付方式: ${methods.join(' ') || (status === 'success' ? '未返回' : '待查询')}`].filter(Boolean);
}
function _accountPromotionQueryTooltip(queryStatus, error = '') {
  const status = String(queryStatus || '').toLowerCase();
  if (status === 'queued') return '新任务排队中';
  if (status === 'running') return '新任务正在执行';
  if (status === 'failed') return `本次查询失败: ${error || '未知错误'}`;
  if (status === 'cancelled') return `本次查询已取消${error ? `: ${error}` : ''}`;
  return '';
}
function _accountPromotionTagTone(item) {
  if (item.kind === 'free_trial') return 'is-free';
  if (item.kind === 'discount' && Number(item.discount_percentage) === 50) return 'is-discount';
  return 'is-muted';
}
function _promotionCell(r) {
  // 列表固定按套餐聚合最优优惠，国家、期限与查询证据保留在各标签浮窗。
  const countries = _accountCountryPromotionDisplays(r);
  const display = countries.length ? null : _accountPromotionDisplay(r);
  const historical = r.plan_check_status === 'failed' && Boolean(r.plan_last_success_at);
  const items = countries.length ? countries.flatMap(country => country.items)
    : display.items.map(item => ({...item, stale: item.stale || historical}));
  const query = _accountPromotionQueryTooltip(r.plan_check_status, r.plan_check_error);
  const tags = ['team', 'plus', 'go'].map(plan => {
    const best = _accountPlanPromotion(items, plan);
    const label = {team: 'Team', plus: 'Plus', go: 'Go'}[plan];
    const missing = {plan, kind: 'pending', summary: `旧查询未记录 ${_promotionPlanLabel(plan)} 优惠，请重新查询套餐`};
    const details = countries.length ? countries.map(country => {
      const matches = country.items.filter(item => item.plan === plan);
      const offers = matches.length ? matches : [missing];
      return [
        ...offers.map(item => `${country.country}${country.stale ? '（历史）' : ''} ${_accountPromotionDetail(item)}`),
        country.context,
        country.queryContext,
      ].filter(Boolean).join('\n');
    }) : [
      ...((items.filter(item => item.plan === plan).length ? items.filter(item => item.plan === plan) : [missing]).map(item => {
        const country = String(item.country || r.plan_promotion_country || '国家未记录').trim().toUpperCase();
        return `${country}${item.stale ? '（历史）' : ''} ${_accountPromotionDetail(item)}`;
      })),
      display.context,
    ];
    const tooltip = [...details, query].filter(Boolean).join('\n');
    const accessible = `${label}：${_accountPromotionLabel(best)}${best.stale ? '（历史）' : ''}`;
    return `<span class="account-promotion-tag ${_accountPromotionTagTone(best)}" data-promotion-plan="${plan}" data-accounts-tooltip="${esc(tooltip)}" tabindex="0" aria-label="${esc(accessible)}"><span class="account-promotion-label">${label}</span></span>`;
  });
  return `<div class="account-promotion-cell account-promotion-cell--plans">${tags.join('')}</div>`;
}
