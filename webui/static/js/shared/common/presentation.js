// ---------- 工具 ----------
function fmt(v) { return v == null || v === '' ? '-' : String(v); }

function esc(v) { return fmt(v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;'); }

// 配置表单必须用这个：空值保持空，不能把 '' 显示成 '-'，否则一点保存就会写回 config
function attrEsc(v) {
  return String(v == null ? '' : v)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;').replace(/'/g,'&#39;');
}

function isPlaceholderEmpty(v) {
  const s = String(v == null ? '' : v).trim();
  return !s || ['-', '—', '无', '空', 'none', 'null', 'n/a', 'na'].includes(s.toLowerCase());
}

function short(v, n=40) { const s = v || ''; return s.length > n ? s.slice(0,n) : s; }

function copyId(v) { if (!v) return ''; const id = 'c'+(++copySeq); copyStore.set(id, v); return id; }

function cbtn(label, value, cls='') { const id = copyId(value); return `<button class="${cls}" data-copy-id="${id}" ${id?'':'disabled'}>${label}</button>`; }

function pill(status) {
  const map = { available:'可用', used:'已用', pending_sync:'导入处理中', tombstone:'本地已删除', replaced:'换绑后邮箱', failed:'失败', partial_success:'部分成功', password_confirmation_pending:'失败', disabled:'已停用', pending:'排队', running:'运行中', debug_paused:'调试暂停', stopping:'停止中', stopped:'已停止', success:'成功', cancelled:'已取消', request_unknown:'失败', manual_reconcile:'失败' };
  return `<span class="pill status-${esc(status)}">${esc(map[status]||status||'-')}</span>`;
}

function facetLabel(group, value) {
  const key = String(value || '').toLowerCase();
  if (group === 'plan') return key === 'unqueried' ? '未查询' : key ? key.charAt(0).toUpperCase() + key.slice(1) : '-';
  if (group === 'quota' && key.includes('+')) return key.split('+').map(kind => LIST_FACET_LABELS.quota[kind] || kind).join(' + ');
  return LIST_FACET_LABELS[group]?.[key] || key || '-';
}

function pillV2(status, group = 'status') {
  const s = String(status || '');
  const map = { debug_paused:'调试暂停' };
  const label = map[s] || facetLabel(group, s);
  let cls = 'jobs-v2-pill--muted';
  if (s === 'success' || s === 'account_available' || s === 'available') cls = 'jobs-v2-pill--success';
  else if (s === 'failed' || s === 'interrupted' || s === 'deactivated' || s === 'attention_required' || s === 'request_unknown' || s === 'manual_reconcile' || s === 'password_confirmation_pending') cls = 'jobs-v2-pill--failed';
  else if (s === 'running' || s === 'debug_paused' || s === 'stopping' || s === 'in_progress' || s === 'email_verification_pending') cls = 'jobs-v2-pill--running';
  else if (s === 'pending' || s === 'queued' || s === 'cancelled' || s === 'stopped' || s === 'unsupported') cls = 'jobs-v2-pill--muted';
  return `<span class="jobs-v2-pill ${cls}">${esc(label || s || '-')}</span>`;
}

function formatDateTime(v) {
  if (v == null || v === '') return '-';
  const d = v instanceof Date ? v : new Date(v);
  if (Number.isNaN(d.getTime())) {
    const s = String(v).trim();
    return s ? `无效时间：${s}` : '时间缺失';
  }
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

function browserTimeZoneName() {
  try {
    if (typeof Intl !== 'undefined' && Intl.DateTimeFormat) {
      return Intl.DateTimeFormat().resolvedOptions().timeZone || '本地时区';
    }
  } catch (_) {
    // 某些嵌入式浏览器可能不提供时区名称，仍保留日期显示能力。
  }
  return '本地时区';
}

function taskErrorBadge(info) {
  if (!info) return '';
  const code = info.display_code || info.error_code || 'UNK-000';
  return `<span class="task-error-badge" data-source="${attrEsc(info.source || 'unknown')}" title="${attrEsc(info.title || '')}">${esc(code)}</span>`;
}

function taskErrorDisplayText(info, raw = '') {
  const summary = info?.summary || (raw ? short(raw, 90) : '未知错误');
  return summary;
}

function taskErrorDisplayTitle(info, raw = '') {
  if (!info) return short(raw || '未知错误', 160);
  const code = info.display_code || info.error_code || 'UNK-000';
  return `${info.title || info.source_label || '错误'} · ${code} · ${taskErrorDisplayText(info, raw)}`;
}

function renderTaskLogErrorSummary(id, task) {
  const el = document.getElementById(id);
  if (!el) return;
  const info = task?.error_info;
  const raw = task?.error_message || task?.error || '';
  if (!info && !raw) {
    el.classList.add('hidden');
    el.innerHTML = '';
    return;
  }
  el.innerHTML = `${taskErrorBadge(info)}<span>${esc(taskErrorDisplayText(info, raw))}</span>`;
  el.classList.remove('hidden');
}

function jobsV2OpIcons() {
  return {
    view: `<svg viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>`,
    retry: `<svg viewBox="0 0 24 24"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>`,
    stop: `<svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>`,
    check: `<svg viewBox="0 0 24 24"><polyline points="20 6 9 17 4 12"/></svg>`,
    del: `<svg viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`,
  };
}

function renderTableStateRow(colspan, title, description, kind = 'empty') {
  const visual = kind === 'loading'
    ? '<span class="table-state-spinner" aria-hidden="true"></span>'
    : `<span class="table-state-icon" aria-hidden="true"><svg viewBox="0 0 24 24">${kind === 'error'
        ? '<circle cx="12" cy="12" r="9"/><path d="M12 7v6"/><path d="M12 17h.01"/>'
        : '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M8 10h8"/><path d="M8 14h5"/>'}</svg></span>`;
  return `<tr class="list-state-row"><td class="table-state-cell" colspan="${Number(colspan) || 1}"><div class="table-state is-${attrEsc(kind)}" role="status">${visual}<strong>${esc(title)}</strong>${description ? `<small>${esc(description)}</small>` : ''}</div></td></tr>`;
}

function setListBusy(panelId, busy) {
  const panel = document.getElementById(panelId);
  if (panel) panel.setAttribute('aria-busy', busy ? 'true' : 'false');
}
