function _plusPromotionKind(r) {
  const explicit = String(r.plus_promo_kind || '').trim().toLowerCase();
  if (['free_trial', 'discount', 'other_promo', 'none', 'unknown'].includes(explicit)) return explicit;
  const percentageRaw = r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage;
  const percentage = percentageRaw === null || percentageRaw === undefined || percentageRaw === '' ? NaN : Number(percentageRaw);
  const campaignId = String(r.plus_promo_campaign_id || r.plus_trial_campaign_id || '').trim().toLowerCase();
  const searchable = [
    campaignId,
    r.plus_promo_title || r.plus_trial_title,
    r.plus_promo_promotion_type,
    r.plus_promo_promotion_type_label || r.plus_trial_promotion_type_label,
  ].join(' ').toLowerCase();
  if (percentage === 100) return 'free_trial';
  if (Number.isFinite(percentage) && percentage > 0 && percentage < 100) return 'discount';
  if (searchable.includes('pct-off') || searchable.includes('discount') || searchable.includes('% off')) return 'discount';
  if (searchable.includes('free trial') || campaignId.includes('-free') || campaignId.includes('trial')) return 'free_trial';
  if (searchable.trim()) return 'other_promo';
  if (r.plus_discount_eligible === true) return 'discount';
  if (r.plus_promo_eligible === true || r.plus_trial_eligible === true) return 'unknown';
  return 'none';
}
function _plusPromotionDuration(r) {
  const periods = r.plus_promo_duration_num_periods ?? r.plus_trial_duration_num_periods;
  if (periods === null || periods === undefined || periods === '') return '';
  const period = String(r.plus_promo_duration_period || r.plus_trial_duration_period || '').toLowerCase();
  const unit = period === 'month' ? '个月' : (period === 'year' ? '年' : period);
  return unit ? ` ${periods} ${unit}` : '';
}
function _plusPromotionLabel(r) {
  const kind = _plusPromotionKind(r);
  const duration = _plusPromotionDuration(r);
  if (kind === 'free_trial') return `免费${duration}`.trim();
  if (kind === 'discount') {
    const raw = r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage;
    const percentage = raw === null || raw === undefined || raw === '' ? NaN : Number(raw);
    const discount = percentage === 50 ? '五折' : (Number.isFinite(percentage) ? `减 ${percentage}%` : '折扣');
    return `${discount}${duration}`.trim();
  }
  if (kind === 'other_promo') return '其他优惠';
  if (kind === 'unknown') return '历史优惠待复查';
  return '无优惠';
}
function _plusPromotionDetail(r) {
  const details = [_plusPromotionLabel(r)];
  const title = r.plus_promo_title || r.plus_trial_title;
  const campaignId = r.plus_promo_campaign_id || r.plus_trial_campaign_id;
  if (title && title !== details[0]) details.push(String(title));
  if (campaignId) details.push(`活动 ${campaignId}`);
  return details.join('；');
}
function _isFreeTrialPromotion(r) {
  return _plusPromotionKind(r) === 'free_trial';
}
function _promotionPlanLabel(plan) {
  return {go: 'Go', plus: 'Plus', team: 'Team（Business）'}[plan] || 'Plus';
}
function _accountPromotions(r) {
  if (Array.isArray(r.account_promotions)) {
    return ['go', 'plus', 'team'].flatMap(plan => {
      const items = r.account_promotions.filter(item => item && String(item.plan || '').toLowerCase() === plan);
      // 旧快照缺少 Team 时只在详情提示，不能影响既有优惠摘要的排序。
      if (!items.length) return plan === 'team' ? [] : [{plan, kind: 'unknown'}];
      return items.map(item => {
        const kind = String(item.kind || '').toLowerCase();
        return {...item, plan, kind: ['free_trial', 'discount', 'other_promo', 'none', 'unknown'].includes(kind) ? kind : 'unknown'};
      });
    });
  }
  const plan = String(r.current_plan_type || r.plan_type || '').toLowerCase();
  return [
    {plan: 'go', kind: 'pending', summary: '旧查询未记录 Go 优惠，请重新查询套餐'},
    {
      plan: 'plus', kind: plan && plan !== 'free' ? 'not_applicable' : _plusPromotionKind(r),
      title: r.plus_promo_title || r.plus_trial_title,
      campaign_id: r.plus_promo_campaign_id || r.plus_trial_campaign_id,
      discount_percentage: r.plus_promo_discount_percentage ?? r.plus_trial_discount_percentage,
      duration_num_periods: r.plus_promo_duration_num_periods ?? r.plus_trial_duration_num_periods,
      duration_period: r.plus_promo_duration_period || r.plus_trial_duration_period,
    },
  ];
}
function _accountCountryResultError(entry) {
  const error = String(entry?.error || '').trim();
  if (error) return error;
  const status = Number(entry?.http_status);
  return Number.isFinite(status) && status > 0 ? `HTTP ${status}` : '';
}
function _accountCountryResultItems(entry, overallStatus = '') {
  const country = String(entry?.country || '').trim().toUpperCase();
  const status = String(entry?.status || '').trim().toLowerCase();
  const overall = String(overallStatus || '').trim().toLowerCase();
  const result = entry?.result && typeof entry.result === 'object' ? entry.result : null;
  const hasSnapshot = Boolean(result && Object.keys(result).length && entry?.last_success_at);
  const withMeta = (items, stale = false) => items.map(item => ({...item, country, stale}));
  const overallPending = ['queued', 'running'].includes(overall);
  const overallAborted = ['failed', 'cancelled'].includes(overall);
  if (status === 'success' && overallPending) {
    const items = result ? _accountPromotions(result) : ['go', 'plus'].map(plan => ({plan, kind: 'unknown'}));
    return {country, items: withMeta(items, true), stale: true,
      context: `${country}：${overall === 'queued' ? '新任务排队中' : '新任务正在执行'}；沿用上次成功快照${entry?.checked_at ? `；上次成功查询: ${entry.checked_at}` : ''}`};
  }
  if (['queued', 'running'].includes(status) && overallAborted) {
    const cancelled = overall === 'cancelled';
    if (hasSnapshot) {
      return {country, items: withMeta(_accountPromotions(result), true), stale: true,
        context: `${country}：${cancelled ? '已取消' : '查询中断'}；显示上次成功快照；上次成功查询: ${entry.last_success_at}`};
    }
    return {country, items: ['go', 'plus'].map(plan => ({plan, kind: cancelled ? 'cancelled' : 'failed', country})), stale: false,
      context: `${country}：${cancelled ? '已取消' : '查询中断'}`};
  }
  if (status === 'queued' || status === 'running') {
    return {country, items: ['go', 'plus'].map(plan => ({plan, kind: 'pending', country})), stale: false,
      context: `${country}：${status === 'queued' ? '查询排队中' : '查询中'}${entry?.checked_at ? `；记录于 ${entry.checked_at}` : ''}`};
  }
  if (status === 'success') {
    const items = result ? _accountPromotions(result) : ['go', 'plus'].map(plan => ({plan, kind: 'unknown'}));
    return {country, items: withMeta(items), stale: false, context: entry?.checked_at ? `${country}：查询于 ${entry.checked_at}` : `${country}：查询完成`};
  }
  const error = _accountCountryResultError(entry) || (status === 'cancelled' ? '查询已取消' : '未知错误');
  if (hasSnapshot) {
    return {country, items: withMeta(_accountPromotions(result), true), stale: true,
      context: `${country}：显示上次成功快照；上次成功查询: ${entry.last_success_at}；本次查询${status === 'cancelled' ? '取消' : '失败'}: ${error}`};
  }
  return {country, items: ['go', 'plus'].map(plan => ({plan, kind: status === 'cancelled' ? 'cancelled' : 'failed', country})), stale: false,
    context: `${country}：本次查询${status === 'cancelled' ? '取消' : '失败'}: ${error}`};
}
function _accountCountryPromotionDisplays(r) {
  // 空数组是后端明确关闭多国查询的信号；历史国家结果必须留在数据中，但不能覆盖最新单次查询投影。
  if (Array.isArray(r?.plan_check_countries) && r.plan_check_countries.length === 0) return [];
  const countryResults = Array.isArray(r?.plan_check_country_results)
    ? r.plan_check_country_results.filter(item => item && String(item.country || '').trim())
    : [];
  if (countryResults.length) return countryResults.map(item => ({
    ..._accountCountryResultItems(item, r?.plan_check_status),
    checkedAt: [item.checked_at, item.last_success_at].map(value => Date.parse(value || '')).find(Number.isFinite) ?? 0,
    queryContext: ['failed', 'cancelled'].includes(String(item.status || '').toLowerCase())
      ? _accountPromotionQueryTooltip(item.status, _accountCountryResultError(item)) : '',
  }));
  const items = Array.isArray(r?.account_promotions)
    ? _accountPromotions(r).filter(item => String(item.country || '').trim())
    : [];
  if (!items.length) return [];
  const grouped = new Map();
  items.forEach(item => {
    const country = String(item.country || '').trim().toUpperCase();
    if (!grouped.has(country)) grouped.set(country, []);
    grouped.get(country).push({...item, country});
  });
  return [...grouped.entries()].map(([country, countryItems]) => ({
    country,
    items: ['go', 'plus', 'team'].flatMap(plan => {
      const matches = countryItems.filter(item => item.plan === plan);
      return matches.length ? matches : plan === 'team' ? [] : [{plan, kind: 'unknown', country}];
    }),
    stale: countryItems.some(item => item.stale === true),
    context: `${country}：${countryItems.some(item => item.stale === true) ? '显示上次成功快照' : '查询结果'}`,
  }));
}
function _accountCountryPromotionBest(display) {
  return [...(display?.items || [])].sort(_compareAccountPromotions)[0] || {plan: 'go', kind: 'unknown'};
}
function _accountCountryPromotionDetail(display) {
  const details = _accountPromotionGroups(display?.items || []).flatMap(group => group.items).map(item => _accountPromotionDetail(item));
  return [details.join('；'), display?.context || ''].filter(Boolean).join('；');
}
function _accountCountryTaskSummaryData(r) {
  const countries = Array.isArray(r?.plan_check_countries)
    ? r.plan_check_countries.map(value => String(value || '').trim().toUpperCase()).filter(Boolean)
    : [];
  const totalRaw = r?.country_total_count;
  const successRaw = r?.country_success_count;
  const totalIsNumber = typeof totalRaw === 'number' && Number.isFinite(totalRaw) && totalRaw > 0;
  const successIsNumber = typeof successRaw === 'number' && Number.isFinite(successRaw) && successRaw >= 0;
  const failedCountries = Array.isArray(r?.failed_countries)
    ? r.failed_countries.map(value => typeof value === 'object' ? value?.country : value).map(value => String(value || '').trim().toUpperCase()).filter(Boolean)
    : [];
  const hasCounts = totalIsNumber || countries.length > 0;
  if (!hasCounts) return null;
  const total = totalIsNumber ? totalRaw : countries.length;
  const success = successIsNumber ? successRaw : 0;
  return {countries, total, success, failedCountries};
}
function _accountCountryTaskState(r, overallTaskStatus = '') {
  if (Array.isArray(r?.plan_check_countries) && r.plan_check_countries.length === 0) return null;
  const results = Array.isArray(r?.plan_check_country_results)
    ? r.plan_check_country_results.filter(item => item && String(item.country || '').trim())
    : [];
  const summaryData = _accountCountryTaskSummaryData(r);
  if (!results.length && !summaryData) return null;
  const success = results.length ? results.filter(item => String(item.status || '').toLowerCase() === 'success').length : summaryData.success;
  const total = results.length ? results.length : summaryData.total;
  const failed = results.length
    ? results.filter(item => ['failed', 'cancelled'].includes(String(item.status || '').toLowerCase())).length
    : summaryData.failedCountries.length;
  const active = results.some(item => ['queued', 'running'].includes(String(item.status || '').toLowerCase())) || ['queued', 'running'].includes(String(overallTaskStatus || '').toLowerCase());
  const allFailed = total > 0 && success === 0 && failed >= total;
  const interrupted = ['failed', 'cancelled'].includes(String(overallTaskStatus || '').toLowerCase()) && active;
  const state = allFailed ? '全部失败' : interrupted ? (overallTaskStatus === 'cancelled' ? '已取消' : '查询中断') : failed && success ? '部分失败' : active ? '查询中' : '';
  const failedText = (!results.length && summaryData.failedCountries.length) ? `失败国家：${summaryData.failedCountries.join('、')}` : '';
  return {state, failedText};
}
function _accountTaskPromotionSummary(items) {
  const best = [...items].sort((a, b) => _compareAccountPromotions(a, b) || Number(Boolean(a.stale)) - Number(Boolean(b.stale)))[0];
  if (!best) return '待查询';
  const hasOffer = ['free_trial', 'discount', 'other_promo'].includes(best.kind);
  return [
    `${hasOffer ? `${_promotionPlanLabel(best.plan)} ` : ''}${_accountPromotionLabel(best)}`,
    best.stale ? '历史' : '',
  ].filter(Boolean).join(' · ');
}
function _accountCountryTaskSummary(r, overallTaskStatus = '', compact = false) {
  const status = _accountCountryTaskState(r, overallTaskStatus);
  if (!status) return '';
  const displays = _accountCountryPromotionDisplays({...r, plan_check_status: r.plan_check_status || overallTaskStatus});
  const offers = compact ? _accountTaskPromotionSummary(displays.flatMap(display => display.items)) : displays.map(display => {
    const best = _accountCountryPromotionBest(display);
    const label = _accountPromotionLabel(best);
    const plan = ['free_trial', 'discount', 'other_promo'].includes(best.kind) ? `${_promotionPlanLabel(best.plan)}: ` : '';
    return `${display.country} ${plan}${label}`;
  }).join(' · ');
  return [status.state, compact ? '' : status.failedText, offers].filter(Boolean).join(' · ');
}
