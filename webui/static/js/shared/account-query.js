// 账号列表与批量任务共用查询字段、值编码和旧接口兼容适配。
window.AccountQuery = (() => {
  const metadata = window.AccountFilterMetadata.fields;
  // 旧筛选器的控件和显示顺序仍由页面决定。
  const fields = [
    ['id', 'accountIdFilterV2'],
    ['source', 'accountSourceFilterV2', '邮箱来源'],
    ['registration_driver', 'accountRegistrationDriverFilterV2'],
    ['token', 'accountTokenFilterV2', 'Token 状态'],
    ['password', 'accountPasswordFilterV2', '账号密码'],
    ['quota', 'accountQuotaFilterV2'],
    ['promotion', 'accountTrialFilterV2'],
    ['totp', 'accountTotpFilterV2'],
    ['risk', 'accountRiskFilterV2'],
    ['codex', 'accountCodexFilterV2', 'Codex 状态'],
    ['account_status', 'accountStatusFilterV2'],
    ['email_status', 'accountEmailStatusFilterV2'],
  ].map(([key, controlId, label]) => ({
    key, label: label || metadata[key].label, controlId,
    type: metadata[key].type === 'text' ? 'text' : 'select',
  }));
  const queryKeys = [...new Set([...fields.map(field => field.key), ...Object.keys(metadata)])];
  function values(value) {
    return [...new Set((Array.isArray(value) ? value : String(value || '').split(',')).map(String).filter(Boolean))].sort();
  }
  function viewScope(view) {
    if (view === 'archived') return {archived: 'only', team_scope: 'all', plus_scope: 'all'};
    if (view === 'plus') return {archived: '0', team_scope: 'all', plus_scope: 'plus'};
    if (view === 'team') return {archived: '0', team_scope: 'team', plus_scope: 'all'};
    return {archived: '0', team_scope: 'non_team', plus_scope: 'non_plus'};
  }
  function normalize(raw = {}) {
    const filters = {};
    for (const key of queryKeys) {
      const value = raw.filters?.[key] ?? raw[key];
      if (metadata[key].type === 'text') {
        filters[key] = String(key === 'id' ? value || '' : value ?? '').trim();
      } else {
        filters[key] = values(value);
      }
    }
    const teamScope = String(raw.team_scope || '').trim() || 'all';
    return {schema_version: 1, entity: 'account', archived: String(raw.archived || '0'),
      team_scope: teamScope, plus_scope: String(raw.plus_scope || '').trim() || 'all',
      q: String(raw.q || '').trim(),
      date_from: String(raw.date_from || ''), date_to: String(raw.date_to || ''),
      plan: values(raw.plan), filters, order: [{field: 'id', direction: 'desc'}],
      limit: raw.limit === '' || raw.limit == null ? null : Number(raw.limit)};
  }
  function fromLegacy(params) {
    return normalize(Object.fromEntries(params instanceof URLSearchParams ? params : new URLSearchParams(params)));
  }
  function toLegacy(raw, paging = {}) {
    const query = normalize(raw);
    const params = new URLSearchParams();
    Object.entries(paging).forEach(([key, value]) => params.set(key, String(value)));
    for (const key of ['archived', 'q', 'date_from', 'date_to']) params.set(key, query[key]);
    if (query.team_scope && query.team_scope !== 'all') params.set('team_scope', query.team_scope);
    if (query.plus_scope !== 'all') params.set('plus_scope', query.plus_scope);
    params.set('email', query.filters.email);
    params.set('plan', query.plan.join(','));
    for (const key of queryKeys) {
      if (key === 'email') continue;
      const value = query.filters[key];
      params.set(key, Array.isArray(value) ? value.join(',') : value);
    }
    return params;
  }
  function fromAccountList() { return fromLegacy(accountListQueryParams()); }
  return {fields, values, viewScope, normalize, fromLegacy, toLegacy, fromAccountList};
})();
