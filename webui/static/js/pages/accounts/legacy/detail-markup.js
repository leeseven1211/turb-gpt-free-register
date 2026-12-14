function _accountDetailState(label, value, tone = 'neutral', detail = '') {
  return `<div class="account-detail-state">
    <span class="account-detail-label">${esc(label)}</span>
    <div class="account-detail-state-value"><span class="account-detail-dot account-detail-dot--${esc(tone)}"></span><strong>${esc(value || '-')}</strong></div>
    ${detail ? `<small>${esc(detail)}</small>` : ''}
  </div>`;
}
function _accountDetailAuthMethod(value) {
  const labels = {
    password: '密码登录',
    email_otp: '邮箱 OTP',
    token: 'Token',
    protocol: '协议认证',
    browser: '浏览器认证',
  };
  const key = String(value || '').toLowerCase();
  return labels[key] || value || '未记录';
}
function _accountTeamMembershipsMarkup(r) {
  const list = Array.isArray(r.team_memberships) ? r.team_memberships.filter(Boolean) : [];
  if (!list.length) return '';
  const roleLabels = { owner: '所有者', admin: '管理员', member: '成员', unknown: '待核验' };
  const stateLabels = { joined: '已加入', invited: '待接受', joining: '入组中', left: '已离开', removed: '已移除', unconfirmed: '待确认' };
  const conflict = list.length > 1;
  const items = list.map(item => {
    const name = item.display_name || item.workspace_name || item.name || item.workspace_id || `#${item.team_id}`;
    const roleKey = String(item.role || '').toLowerCase();
    const stateKey = String(item.membership_state || '').toLowerCase();
    const roleLabel = roleLabels[roleKey] || item.role || '待核验';
    const stateLabel = stateLabels[stateKey] || item.membership_state || '未知';
    const tone = stateKey === 'joined' ? 'success' : (stateKey === 'invited' || stateKey === 'joining' ? 'warning' : 'neutral');
    const detail = [`Team #${item.team_id}`, item.workspace_id ? `工作区 ${item.workspace_id}` : ''].filter(Boolean).join(' · ');
    return _accountDetailState(name, `${roleLabel} · ${stateLabel}`, tone, detail);
  }).join('');
  return `<div class="account-detail-section">
    <div class="account-detail-section-title">所属 Team 工作区${conflict ? '（归属冲突）' : ''}</div>
    ${conflict ? '<p class="account-detail-section-copy">检测到该账号在本地存在多条 Team 归属记录，请核对后再发起新的加入操作。</p>' : ''}
    <div class="account-detail-grid">${items}</div>
  </div>`;
}
function _accountDetailFingerprintMarkup(r) {
  const fingerprint = r.fingerprint_summary && typeof r.fingerprint_summary === 'object'
    ? r.fingerprint_summary : {};
  const sourceLabels = {protocol: '协议认证', roxy: 'RoxyBrowser', browser: '浏览器', unknown: '未知来源'};
  const source = sourceLabels[String(fingerprint.source || '').toLowerCase()] || fingerprint.source || '未记录';
  const dpr = fingerprint.device_pixel_ratio == null ? '未记录' : `${fingerprint.device_pixel_ratio}x`;
  const hasFingerprint = Object.keys(fingerprint).length > 0;
  return `<div class="account-detail-section">
    <div class="account-detail-section-title">最近认证指纹</div>
    <p class="account-detail-section-copy">只展示最近一次认证观测的安全摘要，不代表注册时永久固定的浏览器环境。</p>
    <div class="account-detail-grid">
      ${_accountDetailState('来源', hasFingerprint ? source : '未记录', hasFingerprint ? 'info' : 'neutral')}
      ${_accountDetailState('Profile 摘要', fingerprint.profile_ref || '未记录', fingerprint.profile_ref ? 'info' : 'neutral')}
      ${_accountDetailRoxyProfileState(r)}
      ${_accountDetailState('浏览器 / 系统', fingerprint.browser || '未记录')}
      ${_accountDetailState('屏幕 / DPR', fingerprint.screen ? `${fingerprint.screen} / ${dpr}` : '未记录')}
      ${_accountDetailState('语言', fingerprint.language || '未记录')}
      ${_accountDetailState('时区', fingerprint.timezone || '未记录')}
      ${_accountDetailState('观测国家', fingerprint.geo_country || '未记录')}
      ${_accountDetailState('硬件摘要', fingerprint.hardware || '未记录')}
      ${_accountDetailState('观测时间', fingerprint.observed_at ? _fmtPlanTime(fingerprint.observed_at) : '未记录')}
    </div>
  </div>`;
}
function _accountDetailRoxyProfileState(r) {
  const profileName = String(r.roxy_profile_name || '').trim();
  const profileId = String(r.roxy_profile_id || '').trim();
  return _accountDetailState(
    'Roxy Profile 窗口名称',
    profileName || '未记录',
    profileName ? 'info' : 'neutral',
    profileId ? `Profile ID: ${profileId}` : '',
  );
}
function _accountCountryDetailMarkup(r, displays) {
  const resultByCountry = new Map((Array.isArray(r?.plan_check_country_results) ? r.plan_check_country_results : [])
    .filter(item => item && String(item.country || '').trim())
    .map(item => [String(item.country).trim().toUpperCase(), item]));
  const statusLabels = {queued: '排队中', running: '查询中', success: '已完成', failed: '失败', cancelled: '已取消'};
  const success = [...resultByCountry.values()].filter(item => String(item.status || '').toLowerCase() === 'success').length;
  const total = resultByCountry.size;
  const failed = [...resultByCountry.values()].filter(item => ['failed', 'cancelled'].includes(String(item.status || '').toLowerCase())).length;
  const active = [...resultByCountry.values()].some(item => ['queued', 'running'].includes(String(item.status || '').toLowerCase()));
  const overallStatus = String(r?.plan_check_status || '').toLowerCase();
  const overallAborted = ['failed', 'cancelled'].includes(overallStatus) && active;
  const allFailed = total > 0 && success === 0 && failed >= total;
  const partial = !allFailed && ((success > 0 && failed > 0) || (r.plan_check_partial === true && success > 0));
  const state = allFailed ? ' · 全部失败' : overallAborted ? ` · ${overallStatus === 'cancelled' ? '已取消' : '查询中断'}` : partial ? ' · 部分失败' : active ? ' · 查询中' : '';
  const summary = total ? `${success}/${total} 个国家成功${state}` : '未记录国家结果';
  return `${displays.map(display => {
    const entry = resultByCountry.get(display.country);
    const best = _accountCountryPromotionBest(display);
    const status = String(entry?.status || '').toLowerCase();
    const statusText = display.stale && ['queued', 'running'].includes(overallStatus)
      ? (overallStatus === 'queued' ? '新任务排队中' : '新任务正在执行')
      : overallAborted && ['queued', 'running'].includes(status)
        ? (overallStatus === 'cancelled' ? '已取消' : '查询中断')
        : statusLabels[status] || '查询结果记录缺失';
    const context = [statusText, _accountCountryPromotionDetail(display)].filter(Boolean).join('；');
    return _accountDetailState(`${display.country} 优惠`, _accountPromotionGroupLabel({plan: best.plan, items: [best], lead: best}), _accountPromotionTone(best), context);
  }).join('')}${_accountDetailState('多国套餐检查', summary, allFailed || overallAborted ? 'danger' : partial || active ? 'warning' : 'success', r.plan_checked_at ? `检查于 ${_fmtPlanTime(r.plan_checked_at)}` : '')}`;
}
function _accountDetailMarkup(r) {
  const liveHttpStatus = _liveCheckHttpStatus(r);
  const liveHttpLabel = liveHttpStatus ? ` (HTTP ${liveHttpStatus})` : '';
  const tokenDisplay = _tokenDisplayState(r);
  const tokenHttp = _tokenVerificationHttpStatus(r);
  const tokenStateLabels = {missing: '无 Token', normal: 'Token 正常', unverified: 'Token 待验证', expired: 'Token 已过期', invalid: `Token 已失效${tokenHttp ? ` (HTTP ${tokenHttp})` : ''}`};
  const tokenState = tokenStateLabels[tokenDisplay.key] || tokenDisplay.label;
  const tokenTone = tokenDisplay.key === 'normal' ? 'success' : tokenDisplay.key === 'unverified' ? 'warning' : tokenDisplay.key === 'missing' ? 'neutral' : 'danger';
  const liveState = r.live_check_status === 'live' ? '上次查活通过' : (r.live_check_status === 'failed' ? `查活失败${liveHttpLabel}` : (r.live_check_status === 'running' ? '查活中' : '未查活'));
  const liveTone = r.live_check_status === 'live' ? 'success' : (r.live_check_status === 'failed' ? 'danger' : (r.live_check_status === 'running' ? 'warning' : 'neutral'));
  const manualImport = String(r.email_source || '').trim().toLowerCase() === 'manual_import';
  const plan = (r.current_plan_type || r.plan_type || '未查询').toString();
  const promotionDisplay = _accountPromotionDisplay(r);
  const countryDisplays = _accountCountryPromotionDisplays(r);
  const codex = accountCodexDisplay(r);
  const codexTone = {ok: 'success', fail: 'danger', run: 'warning'}[codex.style] || 'neutral';
  const liveDetail = [r.live_checked_at ? `检查于 ${_fmtPlanTime(r.live_checked_at)}` : '',
    r.live_check_status === 'failed' ? r.live_check_error : ''].filter(Boolean).join('；');
  const risk = r.deactivation_mail_detected ? '发现封号邮件' : (r.deactivation_mail_scan_status === 'success' ? '未发现封号邮件' : '待扫描');
  const riskTone = r.deactivation_mail_detected ? 'danger' : (r.deactivation_mail_scan_status === 'success' ? 'success' : 'neutral');
  const authFallback = r.last_auth_fallback_used === true ? '已使用回退' : (r.last_auth_fallback_used === false ? '未使用回退' : '未记录');
  const authFallbackTone = r.last_auth_fallback_used === true ? 'warning' : (r.last_auth_fallback_used === false ? 'success' : 'neutral');
  const passwordAuth = _accountPasswordAuthDisplay(r);
  const note = String(r.note || '').trim();
  return `<div class="account-detail-section">
    <div class="account-detail-section-title">账号与注册</div>
    <div class="account-detail-grid">
      ${_accountDetailState('账号 ID', `#${r.id}`, 'info')}
      ${_accountDetailState('邮箱来源', facetLabel('source', r.email_source) || '未知')}
      ${_accountDetailState('姓名', r.user_name || '未设置')}
      ${_accountDetailState('注册出口国家', r.registration_proxy_region || '未记录', r.registration_proxy_region ? 'info' : 'neutral')}
      ${_accountDetailState('注册代理', r.registration_proxy_provider || '未记录')}
      ${_accountDetailState(manualImport ? '导入时间' : '注册时间', _fmtPlanTime(manualImport ? (r.manual_imported_at || r.created_at) : r.created_at) || '-')}
    </div>
    ${note ? `<div class="account-detail-note"><span>备注</span><p>${esc(note)}</p></div>` : ''}
  </div>
  <div class="account-detail-section">
    <div class="account-detail-section-title">健康与安全</div>
    <p class="account-detail-section-copy">本地保存不代表远端已接受。远端密码结果是最近一次有记录的认证结果，不代表当前密码或登录态仍有效。</p>
    <div class="account-detail-grid">
      ${_accountDetailState('访问 Token', tokenState, tokenTone, r.token_expires_at ? `${tokenDisplay.key === 'invalid' ? 'JWT 标称到期' : '到期'} ${_fmtPlanTime(r.token_expires_at)}` : '')}
      ${_accountDetailState('最近查活', liveState, liveTone, liveDetail)}
      ${accountIsDeactivated(r) ? _accountDetailState('账号状态', '已废号', 'danger', r.account_status_reason) : ''}
      ${_accountDetailState('邮箱状态', r.email_invalid === true ? '邮箱失效' : '未标记失效', r.email_invalid === true ? 'danger' : 'neutral', r.email_invalid === true ? [r.email_invalid_reason, r.email_invalid_at ? `标记于 ${_fmtPlanTime(r.email_invalid_at)}` : ''].filter(Boolean).join('；') : '未标记不代表已验证邮箱可用')}
      ${_accountDetailState('账号密码（本地）', manualImport ? '已导入密码' : (r.has_account_password ? '本地已保存' : '本地未保存'), manualImport || r.has_account_password ? 'info' : 'neutral')}
      ${_accountDetailState('最近远端密码结果', passwordAuth.label, passwordAuth.tone)}
      ${_accountDetailState('Authenticator 2FA', manualImport ? '已导入 2FA' : (r.totp_enabled ? '已启用' : '未启用'), manualImport ? 'info' : (r.totp_enabled ? 'success' : 'neutral'))}
      ${_accountDetailState('封号邮件', risk, riskTone)}
      ${_accountDetailState('最近认证方式', _accountDetailAuthMethod(r.last_auth_method))}
      ${_accountDetailState('认证回退', authFallback, authFallbackTone)}
      ${_accountDetailState('归档状态', r.archived ? '已归档' : '活跃', r.archived ? 'neutral' : 'success')}
    </div>
    ${manualImport ? `<div class="account-detail-note"><span>手动导入凭据</span>
      <button type="button" class="account-detail-copy" data-account-id="${esc(r.id)}" onclick="copyOneAccountSecret(this.dataset.accountId, 'manual_import_line', this)">复制导入资料</button>
      ${tokenDisplay.key === 'missing' ? '<p>此账号尚无访问令牌（AT），当前无法在 Turb 刷新。</p>' : ''}
    </div>` : ''}
  </div>
  ${_accountTeamMembershipsMarkup(r)}
  ${_accountDetailFingerprintMarkup(r)}
  <div class="account-detail-section">
    <div class="account-detail-section-title">套餐与授权</div>
    <div class="account-detail-grid">
      ${_accountDetailState('当前套餐', plan, plan.toLowerCase() === 'free' ? 'info' : 'success', r.plan_checked_at ? `检查于 ${_fmtPlanTime(r.plan_checked_at)}` : '')}
      ${countryDisplays.length ? _accountCountryDetailMarkup(r, countryDisplays) : _accountPromotionGroups(promotionDisplay.items).map(group => _accountDetailState(`${_promotionPlanLabel(group.plan)} 优惠`, _accountPromotionGroupLabel(group), _accountPromotionTone(group.lead), _accountPromotionGroupDetail(group, promotionDisplay.context))).join('')}
      ${_accountDetailState('Codex', codex.label === '-' ? '未授权' : codex.label, codexTone, codex.secondaryTitle)}
      ${_accountDetailState('套餐检查', r.plan_checked_at ? _fmtPlanTime(r.plan_checked_at) : '未检查')}
    </div>
  </div>`;
}
function _copyAccountConsumerSnapshot(value) {
  return JSON.parse(JSON.stringify(value));
}

function _accountConsumerDetails(result, id) {
  if (!result || String(result.accountId) !== String(id) || !result.item || typeof result.item !== 'object'
      || Array.isArray(result.item) || (result.item.id != null && String(result.item.id) !== String(id))) {
    throw new Error('账号详情响应不匹配');
  }
  return _copyAccountConsumerSnapshot(result.item);
}
