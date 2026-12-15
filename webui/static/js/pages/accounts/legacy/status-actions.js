function _planAction(r) {
  if (accountIsDeactivated(r)) return '';
  if (['queued','running'].includes(r.plan_check_status)) {
    const automatic = r.plan_check_trigger === 'registration_auto';
    const queued = r.plan_check_status === 'queued';
    const label = automatic ? (queued ? '自动查询排队中…' : '自动查询中…') : (queued ? '查询排队中…' : '查询中…');
    return `<button data-plan-check="${esc(r.id)}" disabled title="套餐查询正在执行，完成后可再次查询">${label}</button>`;
  }
  return `<button data-plan-check="${esc(r.id)}" title="查询当前套餐以及 Go、Plus 免费试用或折扣优惠">查套餐</button>`;
}
function _codexAction(r) {
  if (accountIsDeactivated(r)) return '';
  const s = r.codex_status || '';
  const exec = r.codex_execution_status || '';
  if (['queued','running','cancelling'].includes(exec) || s === 'retrying') {
    return `<button class="danger" data-codex-stop="${esc(r.email)}" title="协作式停止该账号正在进行的 Codex 补跑">${exec === 'cancelling' ? '停止中…' : '停止补跑'}</button>`;
  }
  if (s === 'deactivated') return '';
  const label = s === 'success' ? '重新补跑 Codex' : '补跑 Codex';
  return `<button data-codex-retry="${esc(r.email)}" title="重新跑一次 Codex 授权；按实际验证要求使用邮箱 OTP 和手机接码">${label}</button>`;
}
function _liveCheckHttpStatus(r) {
  const direct = Number.parseInt(r?.live_check_http_status, 10);
  if (Number.isFinite(direct) && direct >= 100 && direct <= 599) return direct;
  const matched = String(r?.live_check_error || '').match(/\bHTTP\s*([1-5]\d{2})\b/i);
  return matched ? Number.parseInt(matched[1], 10) : null;
}
function _tokenVerificationHttpStatus(r) {
  if (r?.token_state === 'invalid_401') return 401;
  if (r?.token_state === 'invalid_403') return 403;
  const code = Number.parseInt(r?.token_verification_http_status, 10);
  return Number.isFinite(code) && code >= 100 && code <= 599 ? code : null;
}
function _tokenDisplayState(r) {
  if (r?.token_state === 'none' || (!r?.token_state && !r?.has_access_token)) {
    return {key: 'missing', label: '无 Token', title: '账号没有 Token'};
  }
  const expiryText = formatDateTime(r.token_expires_at) || '未知';
  if (['invalid_401', 'invalid_403', 'invalid_other'].includes(r.token_state)) {
    const code = _tokenVerificationHttpStatus(r);
    const reason = String(r.token_verification_cause_code || '当前 Token 未通过认证验证');
    return {key: 'invalid', label: `失效 · ${code || '未知'}`,
      title: `${code ? `HTTP ${code}` : '状态码未知'}；${reason}；JWT 标称到期：${expiryText}；点击复制完整 Token`};
  }
  if (r.token_state === 'expired') {
    return {key: 'expired', label: '过期', title: `Token 到期：${expiryText}；点击复制完整 Token`};
  }
  if (r.token_state === 'has') {
    return {key: 'normal', label: '正常', title: `当前 Token 已验证；Token 到期：${expiryText}；点击复制完整 Token`};
  }
  return {key: 'unverified', label: '待验证', title: '当前 Token 已保存，尚无对应的有效核验结果；点击复制完整 Token'};
}
function _tokenCellV2(r) {
  const state = _tokenDisplayState(r);
  if (state.key === 'missing') return `<span class="acc-v2-muted">${esc(state.label)}</span>`;
  const label = state.key === 'invalid' ? '失效' : state.label;
  const button = `<button type="button" class="acc-v2-token-state is-${attrEsc(state.key)}" data-account-copy-secret="access_token" data-account-id="${esc(r.id)}" title="${esc(state.title)}">${esc(label)}</button>`;
  const status = state.key === 'invalid' ? _tokenVerificationHttpStatus(r) : null;
  return `<div class="account-cell-lines"><div class="account-cell-line">${button}</div>${status ? `<div class="account-cell-line account-cell-line--sub">HTTP ${status}</div>` : ''}</div>`;
}
function _accountPasswordAuthDisplay(r) {
  const states = {
    change_required: {label: '需要修改密码', cellLabel: '需改密', tone: 'warning'},
    verified: {label: '登录验证通过', cellLabel: '已验证', tone: 'success'},
    accepted: {label: '密码设置被接受', cellLabel: '设置已接受', tone: 'success'},
    rejected: {label: '密码被拒绝', cellLabel: '被拒绝', tone: 'danger'},
    unknown: {label: '密码验证记录不完整', cellLabel: '记录不完整', tone: 'warning'},
    skipped: {label: '未提交', cellLabel: '未提交', tone: 'neutral'},
  };
  const status = String(r.last_password_auth_status || '');
  return Object.prototype.hasOwnProperty.call(states, status)
    ? states[status] : {label: '未验证', cellLabel: '未验证', tone: 'neutral'};
}
function _totpCellV2(r) {
  const manualImport = String(r.email_source || '').trim().toLowerCase() === 'manual_import';
  const button = r.totp_enabled
    ? `<button type="button" data-account-totp-copy="${esc(r.id)}" title="获取并复制当前 6 位 TOTP 验证码">复制</button>`
    : manualImport
      ? '<span class="acc-v2-muted">已导入 2FA</span>'
    : `<button type="button" data-account-action="twofa" data-account-id="${esc(r.id)}"${accountIsDeactivated(r) ? ' disabled title="账号已停用，无法补充 2FA"' : ' title="为该账号补充 Authenticator 2FA"'}>补充</button>`;
  return `
    <div class="account-cell-lines status-action-cell" data-account-totp-cell="${esc(r.id)}">
      <div class="account-cell-line">${button}</div>${manualImport && r.totp_enabled ? '<div class="account-cell-line account-cell-line--sub">已导入 2FA</div>' : ''}
    </div>
  `;
}
function _accountTimesCellV2(r) {
  const full = value => String(value || '-').replace('T', ' ');
  const shortTime = value => {
    const text = full(value);
    const match = text.match(/^\d{4}-(\d{2}-\d{2})(?:\s+(\d{2}:\d{2}))?/);
    return match ? [match[1], match[2]].filter(Boolean).join(' ') : text;
  };
  const line = (label, value) => `<div class="account-cell-line"><span class="account-time-label">${label}</span><time datetime="${esc(value || '')}">${esc(shortTime(value))}</time></div>`;
  if (String(r.email_source || '').trim().toLowerCase() === 'manual_import') {
    const importedAt = r.manual_imported_at || r.created_at;
    return `<div class="account-cell-lines account-times-cell" title="${esc(`导入 ${full(importedAt)}；更新 ${full(r.updated_at)}`)}">${line('导入', importedAt)}${line('更新', r.updated_at)}</div>`;
  }
  return `<div class="account-cell-lines account-times-cell" title="${esc(`创建 ${full(r.created_at)}；更新 ${full(r.updated_at)}`)}">${line('创建', r.created_at)}${line('更新', r.updated_at)}</div>`;
}
function _deactivationMailCell(r) {
  const detected = r.deactivation_mail_detected === true;
  const status = r.deactivation_mail_scan_status || '';
  const checked = r.deactivation_mail_checked_at || '';
  const received = r.deactivation_mail_received_at || '';
  const subject = r.deactivation_mail_subject || '';
  const sender = r.deactivation_mail_sender || '';
  const err = r.deactivation_mail_error || '';
  const source = (r.email_source || '').toString().toLowerCase();
  const supported = ['cloudflare','icloud_hide'].includes(source);
  let title = '尚未扫描';
  if (detected) {
    title = [received && `收件: ${received}`, sender && `发件人: ${sender}`, subject].filter(Boolean).join('；') || '已收到封号邮件';
    return `<div class="account-cell-lines status-action-cell" title="${esc(title)}"><div class="account-cell-line"><span class="pill status-failed" title="${esc(title)}">封号</span></div></div>`;
  }
  let disabled = false;
  let buttonTitle = '扫描该账号对应邮箱；不会刷新 AT';
  if (!supported || status === 'unsupported') {
    disabled = true;
    title = err || (source === 'email_butler' ? 'Email Butler v2 暂不提供封号邮件扫描' : '当前邮箱来源暂不支持扫描');
    buttonTitle = title;
  } else if (status === 'queued' || status === 'running') {
    disabled = true;
    title = status === 'queued'
      ? '排队中；正在扫描邮箱，不会刷新 AT'
      : '扫描中；正在扫描邮箱，不会刷新 AT';
    buttonTitle = title;
  } else if (status === 'success') {
    title = checked ? `扫描时间: ${checked}` : '未发现高置信度封号通知';
  } else if (status === 'failed') {
    title = err || checked || '扫描失败';
  }
  const disabledAttr = disabled ? ' disabled' : '';
  const button = `<button type="button" data-deactivation-mail-check="${esc(r.id)}" data-account-deactivation-mail="${esc(r.id)}"${disabledAttr} title="${esc(buttonTitle)}">复查</button>`;
  return `<div class="account-cell-lines status-action-cell" title="${esc(title)}"><div class="account-cell-line">${button}</div></div>`;
}
function _accountsV2MoreMenu(r) {
  const deactivated = accountIsDeactivated(r);
  const retry = r.registration_retry;
  const registrationRetry = retry?.active && Number(retry.source_job_id) > 0
    ? `<button type="button" data-account-registration-task="${esc(retry.source_job_id)}" data-account-id="${esc(r.id)}" title="${esc(retry.reason || '原注册任务正在执行')}">查看进行中的注册任务</button>`
    : retry?.available && !deactivated
      ? `<button type="button" data-account-registration-retry="${esc(r.id)}" title="${esc(retry.reason || '复用原注册记录，继续未完成步骤')}">${esc(retry.label || '重跑注册')}</button>`
      : retry ? `<button type="button" title="${esc(retry.reason || '当前没有可重跑的原注册任务')}" disabled>重跑注册</button>` : '';
  const groups = [
    {
      title: '凭据与查看',
      items: [
        `<button type="button" data-account-copy-secret="copy_line" data-account-id="${esc(r.id)}">复制整行</button>`,
        r.has_account_password ? `<button type="button" data-account-copy-secret="account_password" data-account-id="${esc(r.id)}">复制账号密码</button>` : '',
        `<button type="button" data-account-copy-secret="chatgpt_session" data-account-id="${esc(r.id)}" title="复制已保存的浏览器 session JSON">复制 Session</button>`,
        `<button type="button" data-account-task-history="${esc(r.email)}" title="在任务实例中查看该账号的 Codex 补跑、查活、AT 刷新、套餐和封号邮件历史">任务记录</button>`,
      ],
    },
    {
      title: '认证与补全',
      items: [
        deactivated ? '' : `<button type="button" data-account-action="password" data-account-id="${esc(r.id)}">补密码</button>`,
        deactivated ? '' : `<button type="button" data-account-action="twofa" data-account-id="${esc(r.id)}">补 2FA</button>`,
        deactivated ? '' : `<button type="button" data-account-action="password_change" data-account-id="${esc(r.id)}">修改密码</button>`,
        deactivated ? '' : `<button type="button" data-account-action="twofa_change" data-account-id="${esc(r.id)}">修改 2FA</button>`,
        deactivated ? '' : `<button type="button" data-account-action="complete" data-account-id="${esc(r.id)}">补全账号</button>`,
        deactivated ? '' : `<button type="button" data-account-email-change="${esc(r.id)}" title="协议自动领取新邮箱并换绑；不会启动浏览器">换绑邮箱</button>`,
        deactivated ? '' : `<button type="button" data-account-join-team="${esc(r.id)}" title="将该账号加入指定 Team 工作区">加入 Team</button>`,
        registrationRetry,
      ],
    },
    {
      title: '检测与同步',
      items: [
        deactivated ? '' : `<button type="button" data-account-live-check="${esc(r.id)}" title="只在线验证现有 Token；不会发送邮箱验证码或刷新 AT">查活</button>`,
        deactivated ? '' : `<button type="button" data-account-refresh-token="${esc(r.id)}" data-account-token-refresh="${esc(r.id)}" title="${esc(accountAtRefreshUiSettings().title)}">刷新AT</button>`,
        _planAction(r),
        _codexAction(r),
        `<button type="button" data-account-email-invalid="${esc(r.id)}" data-invalid="${r.email_invalid === true ? '0' : '1'}" title="仅更新独立邮箱失效标记，不修改 OpenAI 账号状态">${r.email_invalid === true ? '解除邮箱失效' : '标记邮箱失效'}</button>`,
        `<button type="button" data-account-archive="${esc(r.id)}" data-archived="${r.archived ? '0' : '1'}" title="${r.archived ? '解除账号的归档标记' : '给账号加上归档标记'}">${r.archived ? '恢复' : '归档'}</button>`,
      ],
    },
  ].map(group => ({
    title: group.title,
    items: group.items.filter(html => String(html || '').trim()),
  })).filter(group => group.items.length > 0);
  const footer = [
    deactivated ? `<button type="button" data-account-restore="${esc(r.id)}" title="已确认 OpenAI 恢复访问权限后，解除本地停用标记">已解封，恢复账号</button>` : '',
    `<button type="button" class="danger" data-account-delete="${esc(r.id)}" data-email="${esc(r.email)}" title="删除该账号本地记录；不可撤销">删除账号</button>`,
  ].filter(html => String(html || '').trim());
  const sections = groups.map(group => `<div class="ac-menu-group-label">${group.title}</div>${group.items.join('')}`);
  if (footer.length) sections.push(`<div class="ac-menu-divider" role="separator"></div>${footer.join('')}`);
  return sections.join('');
}
