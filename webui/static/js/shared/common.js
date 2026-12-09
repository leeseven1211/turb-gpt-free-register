const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.from(document.querySelectorAll(s));
let copySeq = 0;
const copyStore = new Map();
let ACCOUNTS = [], CONFIG = [];
let ACCOUNTS_TOTAL = 0;
let SHOW_ARCHIVED_ACCOUNTS = false;
let SHOW_PLUS_ACCOUNTS_ONLY = false;
const ACCOUNT_SELECTED = new Set();
let JOBS = [];
let JOBS_TOTAL = 0;
let JOB_STATUS_COUNTS = {};
let JOB_PROGRESS_BATCH = null;
let JOB_PROGRESS_BATCHES = [];
// 首次进入读取最新批次；本次会话内明确选择的批次由内存保留。
let JOB_PROGRESS_BATCH_ID = '';
let JOB_STATUS_FILTER = '';
let JOB_ID_FILTER = '';
let JOB_EMAIL_FILTER = '';
let JOB_EMAIL_SOURCE_FILTER = '';
let JOB_PROXY_FILTER = '';
let JOB_ERROR_FILTER = '';
let JOB_DATE_FROM = '';
let JOB_DATE_TO = '';
let jobsRenderSignature = '';
let batchProgressRenderSignature = '';
const JOB_SELECTED = new Set();
let REGISTRATION_EMAIL_SOURCES = [];
let activeLogJob = null, logTimer = null, jobsTimer = null;
let summaryLoading = false;
let dashboardLoading = false;
let jobsLoading = false;
let jobsRequestSequence = 0;
let jobsRequestGeneration = 0;
let jobsRequestSignature = '';
let jobsRequestPromise = null;
let jobsBatchError = '';

// GET requests are shared while in flight so startup and navigation cannot
// create duplicate requests for the same resource. A small explicit cache is
// used only for stable metadata; live lists keep their existing polling and
// manual-refresh semantics.
const API_INFLIGHT = new Map();
const API_CACHE = new Map();
const VIEW_READY = new Map();
const VIEW_REFRESH_MAX_AGE_MS = 15000;

const LIST_FACET_LABELS = {
  status: {
    queued:'排队中', pending:'排队中', running:'运行中', waiting:'等待中', stopping:'停止中', cancelling:'停止中', settling:'收尾中',
    failed:'失败', partial_success:'部分成功', password_confirmation_pending:'失败', success:'成功', stopped:'已停止', cancelled:'已取消', interrupted:'执行中断',
    deactivated:'已停用', unsupported:'不支持', attention_required:'失败', request_unknown:'失败', manual_reconcile:'失败',
    available:'可用', used:'已使用', pending_sync:'导入处理中', tombstone:'本地已删除', replaced:'换绑后邮箱', disabled:'停用', exported:'已导出', unexported:'未导出', archived:'已归档',
  },
  source: {
    outlook:'Outlook', generic_api:'通用 API', cloudflare_domain:'域名邮箱', cloudflare_temp:'Cloudflare 临时邮箱',
    icloud_hide:'iCloud 隐藏邮箱', email_butler:'Email Butler', manual_import:'手动导入', gptmail:'GPTMail', mailnest:'MailNest', remail:'Remail', cloudmail:'CloudMail', mailcode:'域名邮箱 MailCode', xigua:'西瓜邮箱',
  },
  registration_driver: {
    roxy:'roxy', roxy_oss:'roxy-public', protocol:'proto-local',
    protocol_oss:'proto-public', protocol_oss_2:'proto-sso', sentinel_rs:'Rust sentinel-rs', cloakbrowser:'CloakBrowser（历史）', unknown:'未记录',
  },
  token: {has:'有 Token', none:'无 Token'},
  account_token: {
    has:'正常', expired:'过期', invalid_401:'失效 · 401', invalid_403:'失效 · 403',
    invalid_other:'失效 · 其他', none:'无 Token',
  },
  password: {change_required:'需要修改密码', has:'本地已保存', none:'本地未保存'},
  quota: {
    five_hour:'5H', daily:'DAY', weekly:'WEEKLY', monthly:'MONTH', custom:'CUSTOM', other:'其他额度窗口',
    pending:'查询中', failed:'查询失败', empty:'未返回窗口', unqueried:'未查询',
  },
  totp: {enabled:'已启用', disabled:'未启用'},
  risk: {detected:'已收到', clear:'未发现', pending:'待处理'},
  promotion: {
    plus_100:'Plus 免费试用', plus_50:'Plus 半价优惠', plus_other:'Plus 其他折扣',
    go_100:'Go 免费试用', go_50:'Go 半价优惠', go_other:'Go 其他折扣',
    plus_50_1m:'Plus 一个月半价', plus_50_2m:'Plus 二个月半价', plus_50_3m:'Plus 三个月半价',
    team_eligible:'Team 优惠',
    free_trial:'免费试用', half_price:'半价优惠', other_discount:'其他折扣', discount:'折扣优惠',
    other_promo:'其他优惠', all_none:'无优惠', none:'Plus 无优惠', unknown:'历史 Plus 待复查',
    pending:'待查询 / 查询中', failed:'查询失败', not_applicable:'不适用',
  },
  codex: {success:'已通过', retrying:'进行中', failed:'失败', stopped:'已停止', deactivated:'已停用', skipped:'已跳过', missing:'缺失'},
  account_status: {active:'未废号', deactivated:'已废号', unknown:'未查活'},
  email_status: {invalid:'邮箱失效', unmarked:'未标记失效'},
  task_type: {
    registration:'注册', registration_resume:'继续邮箱验证', twofa_retry:'2FA 配置补跑',
    account_setup_retry:'账号配置补跑', password_setup:'补密码', twofa_setup:'补 2FA', account_completion:'补全账号',
    email_change:'换绑邮箱', password_change:'修改密码', twofa_change:'修改 2FA',
    codex_retry:'Codex 补跑', codex_token_refresh:'Codex Token 刷新', sub2api_sync:'sub2api 凭据同步',
    live_check:'查活', token_refresh:'AT 刷新', plan_check:'查套餐', deactivation_mail:'查封号邮件', extract_link:'提炼',
    c2a_scan:'C2A 异常巡检', c2a_session_reimport:'C2A 定向同步',
    sub2api_scan:'Sub2API 异常巡检', sub2api_manual_upload:'Sub2API 手动上传',
    bulk_mutation:'批量账号变更', bulk_terminate:'批量任务终止', task_terminate_bulk:'批量终止任务',
    account_inspection:'账号巡检', account_inspection_batch:'巡检批次', account_inspection_item:'账号巡检项',
    sentinel_maintenance_check:'Sentinel 维护检查',
  },
  trigger: {
    manual:'手动', manual_bulk:'手动批量', manual_retry:'失败重跑', scheduled:'定时',
    registration_auto:'注册后自动', registration_job_retry:'注册任务重试', token_refresh_scheduled:'AT 定时刷新',
    codex_token_refresh_scheduled:'Codex 定时刷新', sub2api_monitor:'sub2api 异常巡检', sub2api_sync_retry:'sub2api 自动补传',
  },
  target_status: {
    not_created:'尚未创建', in_progress:'处理中', email_verification_pending:'待邮箱验证或资料补全',
    account_available:'账号可用', credential_valid:'凭证有效', credential_pending_confirmation:'凭据核验缺失',
    attention_required:'失败', deactivated:'账号已停用', account_deactivated:'账号已停用',
    cancelled:'已取消', failed:'失败', pending:'等待执行', request_unknown:'失败',
    manual_reconcile:'失败', completed:'已完成', unknown:'状态记录缺失',
  },
  stage: {
    queued:'进入队列', running:'执行中', preflight:'配置预检', network:'分配网络', network_route:'分配网络',
    driver:'启动浏览器', email:'准备邮箱', browser:'启动浏览器', page:'打开页面', submit_email:'提交邮箱',
    auth_redirect:'进入认证', email_otp:'邮箱验证', profile:'账号资料', token:'获取 Token', codex:'Codex 授权',
    login_password:'账号密码', mfa_challenge:'TOTP 验证', account_setup:'账号配置', access_token:'校验 Token', reauth:'重新登录',
    roxy_fallback:'浏览器回退', oauth:'Codex 授权', auth_url:'获取授权地址', login:'登录 OpenAI',
    phone_check:'检查手机验证', phone_acquire:'申请接码号码', phone_otp:'短信验证', consent:'确认授权',
    callback:'接收 OAuth 回调', credential_confirm:'确认远端凭证', credential_persist:'保存凭证', c2a_safety:'确认 C2A 安全策略', c2a_resolve:'定位 C2A 账号', c2a_update:'更新 C2A AT', cancelling:'正在停止',
    c2a_scan:'读取 C2A 异常账号', c2a_repair:'调度 C2A 修复',
    sub2api_scan:'扫描 Sub2API 异常账号', sub2api_repair:'调度 Sub2API 修复', sub2api_sync:'上传并启用 Sub2API',
    bulk_mutation:'执行批量变更', bulk_terminate:'执行批量终止', sentinel_check:'检查 Sentinel 资源',
    nested_live_check:'内联查活与刷新', remote_request:'远端请求', reconcile:'结果核验',
    twofa:'设置 2FA', plan:'套餐信息', plan_check:'查询套餐', plan_request:'请求套餐', refresh_token:'刷新 Token',
    mailbox_scan:'扫描邮件', extract_link:'提炼', extraction:'平台提链', remote_sync:'原单状态查询', payment:'支付处理', login_mfa:'TOTP 验证', complete:'完成', interrupted:'执行中断', event:'事件',
  },
  run_count: {'0':'0 次', '1':'1 次', '2':'2 次', '3':'3 次', '4+':'4 次及以上'},
};

// 任务进度快照的公共展示契约。服务端保留原始 status，页面统一把
// display_status 映射成可读文字；这些语义不能只依赖颜色表达。
const TASK_PROGRESS_STATUS_LABELS = {
  pending: '未开始', running: '执行中', success: '已完成', skipped: '已跳过', failed: '失败',
  recovered: '重试已恢复', unconfirmed: '响应记录缺失', not_executed: '未执行', request_unknown: '失败',
  record_incomplete: '记录不完整', debug_paused: '调试暂停',
  stopped: '已中断', attention_required: '失败', partial_success: '部分完成',
  unknown: '状态记录缺失', deactivated: '已停用', unsupported: '不支持', manual_reconcile: '失败', password_confirmation_pending: '密码响应缺失',
  cancelled: '已取消', interrupted: '已中断', deferred: '已延后', awaiting_confirmation: '等待响应',
};
function taskProgressStatusLabel(value) {
  const key = String(value || 'pending').trim().toLowerCase();
  return TASK_PROGRESS_STATUS_LABELS[key] || LIST_FACET_LABELS.status?.[key] || key || '状态记录缺失';
}
function taskProgressStepStatus(step) {
  return String(step?.display_status || step?.state || 'pending').trim().toLowerCase();
}
function taskDebugPauseSummary(pause) {
  if (pause?.state !== 'paused') return '';
  return `调试暂停 · 等待结束调试${pause.paused_at ? ` · 暂停于 ${formatDateTime(pause.paused_at)}` : ' · 暂停时间未记录'}${pause.hold_until ? ` · 保留至 ${formatDateTime(pause.hold_until)}` : ''}`;
}
function taskProgressVisibleSteps(steps) {
  return (Array.isArray(steps) ? steps : []).filter(step => taskProgressStepStatus(step) !== 'skipped');
}
function taskProgressCompactLabel(step) {
  return {authenticate:'登录验证', set_twofa:'配置 2FA'}[step?.id || step?.key]
    || step?.label || step?.name || step?.id || step?.key || '步骤';
}
function taskProgressStepDuration(step, now = Date.now()) {
  const start = Date.parse(step?.started_at || '');
  const end = Date.parse(step?.completed_at || '');
  const running = taskProgressStepStatus(step) === 'running';
  const paused = taskProgressStepStatus(step) === 'debug_paused';
  const pausedAt = Date.parse(step?.debug_pause?.paused_at || '');
  const recorded = step?.duration_ms == null || step.duration_ms === '' ? NaN : Number(step.duration_ms);
  const ms = paused ? Number.isFinite(start) && Number.isFinite(pausedAt) ? pausedAt - start : NaN
    : running && Number.isFinite(start) ? now - start
    : Number.isFinite(recorded) ? recorded : Number.isFinite(start) && Number.isFinite(end) ? end - start : NaN;
  if (!Number.isFinite(ms) || ms < 0) return '—';
  const seconds = Math.round(ms / 100) / 10;
  if (seconds < 60) return `${seconds}秒`;
  const whole = Math.floor(seconds);
  if (whole < 3600) return `${Math.floor(whole / 60)}分${whole % 60}秒`;
  return `${Math.floor(whole / 3600)}时${Math.floor(whole % 3600 / 60)}分`;
}
function taskProgressStepTooltip(step) {
  const attempts = Array.isArray(step?.attempts) ? step.attempts : [];
  const children = Array.isArray(step?.children) ? step.children : [];
  const stageLabel = attempt => attempt.raw_stage_label
    || children.find(child => child.id === attempt.raw_stage)?.label || attempt.raw_stage || '阶段';
  const observedStages = [...new Set(attempts.map(stageLabel))];
  return [
    `${step?.label || step?.name || step?.id || step?.key || '步骤'} · ${taskProgressStatusLabel(taskProgressStepStatus(step))}`,
    taskDebugPauseSummary(step?.debug_pause),
    step?.reason || step?.message || step?.detail || '',
    `开始：${step?.started_at ? formatDateTime(step.started_at) : '—'}`,
    `结束：${step?.completed_at ? formatDateTime(step.completed_at) : '—'}`,
    `耗时：${taskProgressStepDuration(step)}`,
    observedStages.length ? `已记录阶段：${observedStages.join('、')}` : '',
    children.length ? `\n子步骤（${children.length}）` : '',
    ...children.map(child => `${child.label || child.id} · ${taskProgressStatusLabel(taskProgressStepStatus(child))} · ${taskProgressStepDuration(child)}${child.reason || child.message ? `\n${child.reason || child.message}` : ''}`),
    attempts.length ? `\n阶段事件（${attempts.length} 条）` : '',
    ...attempts.map((attempt, index) => `${index + 1}. ${stageLabel(attempt)} · ${taskProgressStatusLabel(taskProgressStepStatus(attempt))}${attempt.created_at ? ` · ${formatDateTime(attempt.created_at)}` : attempt.event_time_known === false ? ' · 发生时间未记录' : ''}${attempt.message ? `\n${attempt.message}` : ''}`),
    '\n点击步骤查看对应日志',
  ].filter(Boolean).join('\n');
}
function taskProgressStepMatches(step, filter) {
  if (!filter) return true;
  const wanted = String(filter);
  const stepId = String(step?.id || step?.step_id || '');
  const rawStages = Array.isArray(step?.raw_stages) ? step.raw_stages.map(String) : [];
  return stepId === wanted || rawStages.includes(wanted);
}
function facetLabel(group, value) {
  const key = String(value || '').toLowerCase();
  if (group === 'plan') return key === 'unqueried' ? '未查询' : key ? key.charAt(0).toUpperCase() + key.slice(1) : '-';
  if (group === 'quota' && key.includes('+')) return key.split('+').map(kind => LIST_FACET_LABELS.quota[kind] || kind).join(' + ');
  return LIST_FACET_LABELS[group]?.[key] || key || '-';
}
function syncFacetSelect(id, items, {group='', allValue='', allLabel='全部', values=[], preserveSelected=false} = {}) {
  const select = document.getElementById(id);
  if (!select) return;
  if (select.dataset) select.dataset.facetGroup = group;
  const current = columnFilterValue(select);
  const sourceRows = Array.isArray(items) ? items : [];
  const dataRows = sourceRows.filter(item => {
    const value = String(item?.value || '').trim();
    return value && Number(item?.count || 0) > 0;
  });
  // 账号联动筛选允许组合暂时无匹配，保留已选条件供用户继续调整。
  if (preserveSelected) {
    current.split(',').filter(value => value && value !== allValue).forEach(value => {
      if (!dataRows.some(item => String(item.value) === value)) dataRows.push({value, count: 0});
    });
  }
  const counts = new Map(dataRows.map(item => [String(item.value), Number(item.count || 0)]));
  const labels = new Map(dataRows.map(item => [String(item.value), item.label]));
  const orderedValues = Array.isArray(values)
    ? values.map(String).filter(value => counts.has(value))
    : [];
  const rows = orderedValues.length
    ? orderedValues.map(value => ({value, count: counts.get(value) || 0}))
      .concat(dataRows.filter(item => !orderedValues.includes(String(item.value))))
    : dataRows;
  const options = [{value: allValue, label: allLabel}].concat(rows.map(item => ({
    value: String(item.value || ''),
    label: `${labels.get(String(item.value)) || facetLabel(group, item.value)} · ${Number(item.count || 0)}`,
  })));
  select.innerHTML = options.map(item => `<option value="${attrEsc(item.value)}">${esc(item.label)}</option>`).join('');
  const available = new Set(options.map(item => item.value));
  const retained = select.multiple
    ? current.split(',').filter(value => available.has(value)).join(',')
    : available.has(current) ? current : allValue;
  setColumnFilterValue(select, retained);
  refreshColumnFilterState(select);
  renderColumnFilterOptions(select);
}

function columnFilterValue(control) {
  if (control?.multiple) {
    return Array.from(control.selectedOptions).map(option => option.value).filter(Boolean).sort().join(',');
  }
  return control?.value || '';
}

function setColumnFilterValue(control, value) {
  if (!control) return;
  if (!control.multiple) {
    control.value = value;
    return;
  }
  const selected = new Set(String(value || '').split(',').filter(Boolean));
  Array.from(control.options).forEach(option => {
    option.selected = option.value ? selected.has(option.value) : selected.size === 0;
  });
}

// ---------- 分页状态 ----------
const PAGERS = {
  jobs:     { page: 1, size: 20 },
  accounts: { page: 1, size: 10 },
};
const PAGER_LAYOUTS = new WeakMap();

function _renderPager(id, total) {
  const p = PAGERS[id];
  total = Math.max(0, Math.floor(Number(total)) || 0);
  p.total = total;
  const totalPages = Math.max(1, Math.ceil(total / p.size));
  if (p.page > totalPages) p.page = Math.max(1, totalPages);
  const start = total > 0 ? (p.page - 1) * p.size + 1 : 0;
  const end = Math.min(p.page * p.size, total);
  const sizes = id === 'accounts' ? [10, 20, 50, 100] : [20, 50, 100];
  const html = `
    <button onclick="pagerGo('${id}',-1)"${p.page <= 1 ? ' disabled' : ''}>← 上一页</button>
    <span class="pager-info">${total > 0 ? `第 ${start}–${end} 条 / 共 ${total} 条（第 ${p.page} / ${totalPages} 页）` : '无数据'}</span>
    <button onclick="pagerGo('${id}',1)"${p.page >= totalPages ? ' disabled' : ''}>下一页 →</button>
    <select onchange="pagerSetSize('${id}',this.value)">${sizes.map(s =>
      `<option value="${s}"${p.size === s ? ' selected' : ''}>${s} 条/页</option>`
    ).join('')}</select>`;
  const el = document.getElementById('pager-' + id);
  if (el) el.innerHTML = html;

  const elV2 = document.getElementById(`pager-${id}-v2`);
  if (!elV2) return;
  const range = `${total ? `${start.toLocaleString()}–${end.toLocaleString()} / ` : ''}共 ${total.toLocaleString()} 条`;
  const previous = PAGER_LAYOUTS.get(elV2);
  const samePage = previous?.page === p.page && previous.size === p.size;
  PAGER_LAYOUTS.set(elV2, {page: p.page, size: p.size, totalPages, range});
  if (samePage) {
    if (previous.range !== range) elV2.querySelector('.pager-total').textContent = range;
    if (previous.totalPages === totalPages) return;
  }
  const pages = [];
  const from = Math.max(1, Math.min(p.page - 2, totalPages - 4));
  const to = Math.min(totalPages, from + 4);
  const addPage = i => pages.push(i === p.page
    ? `<span class="pager-page" aria-current="page">${i}</span>`
    : `<button type="button" aria-label="第 ${i} 页" onclick="pagerGoTo('${id}',${i})">${i}</button>`);
  if (from > 1) addPage(1);
  if (from > 2) pages.push('<span aria-hidden="true">…</span>');
  for (let i = from; i <= to; i++) addPage(i);
  if (to < totalPages - 1) pages.push('<span aria-hidden="true">…</span>');
  if (to < totalPages) addPage(totalPages);
  const jumpDisabled = totalPages <= 1 ? ' disabled' : '';
  const jumpTitle = `输入 1 至 ${totalPages} 的整数页码`;
  const navigation = `
    <button type="button" onclick="pagerGo('${id}',-1)"${p.page <= 1 ? ' disabled' : ''} title="上一页" aria-label="上一页">‹</button>
    <span class="pager-numbers">${pages.join('')}</span><span class="pager-mobile-page">${p.page} / ${totalPages}</span>
    <button type="button" onclick="pagerGo('${id}',1)"${p.page >= totalPages ? ' disabled' : ''} title="下一页" aria-label="下一页">›</button>`;
  if (samePage) {
    // 轮询新增或移除最后一页时，保留跳页框及其正在输入的内容。
    elV2.querySelector('.pager-nav').innerHTML = navigation;
    const input = elV2.querySelector('.pager-goto input');
    input.title = jumpTitle;
    input.disabled = totalPages <= 1;
    if (input.disabled) input.value = String(p.page);
    elV2.querySelector('.pager-goto button').disabled = input.disabled;
    return;
  }
  elV2.innerHTML = `<nav class="pager-layout" aria-label="列表分页">
    <div class="pager-controls">
      <div class="pager-nav">${navigation}</div>
      <form class="pager-goto" onsubmit="pagerJump('${id}',this.elements.page.value,this.elements.page);return false">
        <label>跳至 <input type="text" name="page" inputmode="numeric" pattern="[0-9]+" required autocomplete="off" aria-label="跳转页码" title="${jumpTitle}" value="${p.page}"${jumpDisabled}> 页</label>
        <button type="submit"${jumpDisabled}>跳转</button>
      </form>
    </div>
    <div class="pager-meta">
      <span class="pager-total" aria-live="polite">${range}</span>
      <label class="pager-size">每页 <select aria-label="每页条数" onchange="pagerSetSize('${id}',this.value)">
        ${[10,20,30,50,100].map(s => `<option value="${s}"${p.size === s ? ' selected' : ''}>${s}条/页</option>`).join('')}
      </select></label>
    </div>
  </nav>`;
}
function pagerGoTo(id, page) {
  const p = PAGERS[id];
  if (!p?.total || !Number.isSafeInteger(page)) return;
  const next = Math.max(1, Math.min(page, Math.ceil(p.total / p.size)));
  if (next === p.page) return;
  p.page = next;
  _reloadPagedList(id);
}
function pagerJump(id, val, input) {
  const value = String(val).trim();
  if (!/^\d+$/.test(value) || !Number.isSafeInteger(Number(value))) return;
  pagerGoTo(id, Number(value));
  if (input) input.value = String(PAGERS[id].page);
}

function _reloadPagedList(id) {
  ({ jobs: refreshJobs, accounts: loadAccounts })[id]?.();
}
function pagerGo(id, dir) {
  pagerGoTo(id, PAGERS[id].page + dir);
}
function pagerSetSize(id, val) {
  const pager = PAGERS[id];
  if (!pager) return;
  const parsed = parseInt(val, 10);
  // 账号表默认 10 条/页；无效输入沿用当前值，避免分页重置时退回 20。
  pager.size = Number.isFinite(parsed) && parsed > 0
    ? parsed
    : (pager.size || (id === 'accounts' ? 10 : 20));
  pager.page = 1;
  _reloadPagedList(id);
}

// ---------- 统一列表列宽 ----------
// 账号表允许内容截断；只保留足以抓住拖动手柄的极小正宽度。
const ACCOUNT_COLUMN_MIN_WIDTH = 28;
const ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY = 'gpt_console_accounts_columns_v2';
const ACCOUNT_COLUMN_LAYOUT_VERSION = '2';
const TABLE_DEFAULT_WIDTHS = {
  jobs:     [4, 6, 15, 9, 11, 8, 9, 9, 13, 16],
  // 默认账号行按桌面视口排布；长内容仍可从单元格提示和详情抽屉查看。
  accounts: [36, 72, 160, 80, 104, 84, 88, 72, 88, 88, 192, 72, 88, 72, 96, 108],
};
const TABLE_WIDTH_STORAGE_PREFIX = 'gpt_console_table_widths_';
const TABLE_WIDTH_TOTAL_STORAGE_PREFIX = 'gpt_console_table_total_';

function applyResizableTableWidths(table, widths) {
  const cols = Array.from(table.querySelectorAll('colgroup col'));
  if (!cols.length || !Array.isArray(widths) || widths.length !== cols.length) return;
  const total = widths.reduce((sum, value) => sum + Math.max(0, Number(value) || 0), 0) || 100;
  cols.forEach((col, index) => { col.style.width = `${Math.max(0, Number(widths[index]) || 0) / total * 100}%`; });
}

function readSavedTableWidths(key, expectedLength) {
  try {
    const widths = JSON.parse(localStorage.getItem(TABLE_WIDTH_STORAGE_PREFIX + key) || 'null');
    return Array.isArray(widths) && widths.length === expectedLength ? widths : null;
  } catch(e) { return null; }
}

function readSavedTableTotal(key) {
  const total = Number(localStorage.getItem(TABLE_WIDTH_TOTAL_STORAGE_PREFIX + key) || 0);
  return Number.isFinite(total) && total > 0 ? total : 0;
}

function isCompactTableLayout() {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false;
  return window.matchMedia('(max-width: 860px)').matches;
}

// 手机端列表中已改为卡片流，固定像素宽度会把卡片撑出屏幕，直接不写内联宽度。
function applyTablePixelWidth(table, width) {
  if (!table) return;
  if (isCompactTableLayout()) {
    // 手机端是卡片流，任何像素宽度都会把列表撑出屏幕。
    table.style.setProperty('width', '100%', 'important');
    return;
  }
  table.style.setProperty('width', `${width}px`, 'important');
}

function saveTableWidths(key, widths, total = 0) {
  const precision = key === 'accounts' ? 8 : 4;
  localStorage.setItem(TABLE_WIDTH_STORAGE_PREFIX + key, JSON.stringify(widths.map(value => Number(value.toFixed(precision)))));
  if (total > 0) localStorage.setItem(TABLE_WIDTH_TOTAL_STORAGE_PREFIX + key, String(key === 'accounts' ? Number(total.toFixed(4)) : Math.round(total)));
  if (key === 'accounts') localStorage.setItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY, ACCOUNT_COLUMN_LAYOUT_VERSION);
}

function resetResizableTable(key) {
  const table = document.querySelector(`table[data-resizable-table="${key}"]`);
  if (!table) return;
  localStorage.removeItem(TABLE_WIDTH_STORAGE_PREFIX + key);
  localStorage.removeItem(TABLE_WIDTH_TOTAL_STORAGE_PREFIX + key);
  if (key === 'accounts') localStorage.removeItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY);
  table.dataset.autoSized = '0';
  table.style.removeProperty('width');
  if (key === 'accounts') applyTablePixelWidth(table, 1500);
  applyResizableTableWidths(table, TABLE_DEFAULT_WIDTHS[key]);
  showToast('已恢复默认列宽');
}

function columnTextWidth(value) {
  return Array.from(String(value || '')).reduce(
    (total, char) => total + (/^[\x00-\x7f]$/.test(char) ? 7 : 12),
    0,
  );
}

function migrateAccountTableWidths(expectedLength = 16) {
  const key = 'accounts';
  const savedWidths = readSavedTableWidths(key, expectedLength)
    || (expectedLength === 16 ? readSavedTableWidths(key, 15) : null);
  let effectiveWidths = savedWidths || TABLE_DEFAULT_WIDTHS.accounts;
  const needsDriverColumn = savedWidths?.length === 15 && expectedLength === 16;
  let tableWidth = readSavedTableTotal(key) || (needsDriverColumn ? 1396 : 1500);
  const layoutVersion = localStorage.getItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY);
  if (savedWidths && layoutVersion !== ACCOUNT_COLUMN_LAYOUT_VERSION) {
    const weights = savedWidths.map(value => Math.max(0, Number(value) || 0));
    const weightTotal = weights.reduce((sum, value) => sum + value, 0);
    const lastIndex = weights.length - 1;
    const actionWidth = weightTotal > 0 ? weights[lastIndex] / weightTotal * tableWidth : 0;
    const defaultActionWidth = TABLE_DEFAULT_WIDTHS.accounts.at(-1);
    // 旧相邻拖动布局会把创建列收窄的空间转给操作列；升级时清理一次，
    // 保留前面各列的像素宽度。新版本中主动拖宽的末列继续正常记忆。
    const hasTransferredSpace = layoutVersion === '1' && actionWidth > defaultActionWidth;
    const hasLegacyBlank = actionWidth > defaultActionWidth * 2 && actionWidth > tableWidth * .2;
    if (hasTransferredSpace || hasLegacyBlank) {
      effectiveWidths = weights.map(value => value / weightTotal * tableWidth);
      effectiveWidths[lastIndex] = defaultActionWidth;
      tableWidth = Number(effectiveWidths.reduce((sum, value) => sum + value, 0).toFixed(4));
      saveTableWidths(key, effectiveWidths.map(value => value / tableWidth), tableWidth);
    }
    localStorage.setItem(ACCOUNT_COLUMN_LAYOUT_STORAGE_KEY, ACCOUNT_COLUMN_LAYOUT_VERSION);
  }
  if (needsDriverColumn) {
    // 先还原历史列的像素宽度，再插入注册驱动列，避免后续列错位或被压缩。
    const weightTotal = effectiveWidths.reduce((sum, value) => sum + Math.max(0, Number(value) || 0), 0);
    effectiveWidths = effectiveWidths.map(value => weightTotal > 0 ? Math.max(0, Number(value) || 0) / weightTotal * tableWidth : 0);
    effectiveWidths.splice(4, 0, TABLE_DEFAULT_WIDTHS.accounts[4]);
    tableWidth = Number(effectiveWidths.reduce((sum, value) => sum + value, 0).toFixed(4));
    saveTableWidths(key, effectiveWidths.map(value => value / tableWidth), tableWidth);
  }
  return {widths: effectiveWidths, total: tableWidth};
}

function initResizableTable(table) {
  if (!table || table.dataset.resizableReady === '1') return;
  const key = table.dataset.resizableTable;
  const cols = Array.from(table.querySelectorAll('colgroup col'));
  const headers = Array.from(table.querySelectorAll('thead tr:first-child th'));
  if (!key || !cols.length || cols.length !== headers.length) return;
  table.dataset.resizableReady = '1';
  let effectiveWidths = readSavedTableWidths(key, cols.length) || TABLE_DEFAULT_WIDTHS[key];
  if (key === 'accounts') {
    const layout = migrateAccountTableWidths(cols.length);
    effectiveWidths = layout.widths;
    applyTablePixelWidth(table, layout.total);
  }
  applyResizableTableWidths(table, effectiveWidths);

  headers.forEach((header, index) => {
    // 账号表最后一列也需要可调宽；其他表继续沿用末列无拖动手柄的旧行为。
    if (header.classList.contains('col-check') || (key !== 'accounts' && index >= headers.length - 1)) return;
    const handle = document.createElement('span');
    handle.className = 'table-col-resizer';
    const columnTitle = header.dataset?.filterTitle || String(header.firstChild?.textContent || header.textContent || '').trim();
    handle.title = key === 'accounts' && columnTitle ? `拖动右边界调整「${columnTitle}」列宽` : '拖动调整列宽';
    handle.setAttribute('aria-hidden', 'true');
    header.appendChild(handle);
    handle.addEventListener('pointerdown', event => {
      if (event.button !== 0) return;
      event.preventDefault();
      event.stopPropagation();
      const tableWidth = Math.max(1, table.getBoundingClientRect().width);
      const startX = event.clientX;
      const startWidths = headers.map(item => item.getBoundingClientRect().width);
      const nextIndex = index + 1;
      const minCurrent = key === 'accounts'
        ? ACCOUNT_COLUMN_MIN_WIDTH
        : (header.classList.contains('col-id') || header.classList.contains('task-col-id')) ? 72 : 64;
      const minNext = key === 'accounts'
        ? 0
        : (headers[nextIndex].classList.contains('col-actions') || headers[nextIndex].classList.contains('task-col-actions')) ? 108 : 64;
      handle.classList.add('is-dragging');
      document.body.classList.add('is-resizing-table-column');

      const onMove = moveEvent => {
        let delta = moveEvent.clientX - startX;
        if (key === 'accounts') {
          // 账号列独立调整，整表跟随当前列增减，不把宽度转移给相邻列。
          delta = Math.max(minCurrent - startWidths[index], delta);
          const nextWidths = [...startWidths];
          nextWidths[index] += delta;
          const nextTableWidth = Math.max(1, tableWidth + delta);
          applyTablePixelWidth(table, nextTableWidth);
          applyResizableTableWidths(table, nextWidths.map(value => value / nextTableWidth));
          return;
        }
        delta = Math.max(minCurrent - startWidths[index], Math.min(delta, startWidths[nextIndex] - minNext));
        const nextWidths = [...startWidths];
        nextWidths[index] += delta;
        nextWidths[nextIndex] -= delta;
        applyResizableTableWidths(table, nextWidths.map(value => value / tableWidth));
      };
      const onUp = () => {
        document.removeEventListener('pointermove', onMove);
        document.removeEventListener('pointerup', onUp);
        document.removeEventListener('pointercancel', onUp);
        handle.classList.remove('is-dragging');
        document.body.classList.remove('is-resizing-table-column');
        const finalWidth = Math.max(1, table.getBoundingClientRect().width);
        saveTableWidths(key, headers.map(item => item.getBoundingClientRect().width / finalWidth), finalWidth);
        table.dataset.autoSized = '1';
      };
      document.addEventListener('pointermove', onMove);
      document.addEventListener('pointerup', onUp);
      document.addEventListener('pointercancel', onUp);
    });
  });
}

function initResizableTables() {
  document.querySelectorAll('table[data-resizable-table]').forEach(initResizableTable);
  const resetButtons = {
    btnResetJobsColumnsV2: 'jobs',
    btnResetAccountsColumnsV2: 'accounts',
  };
  Object.entries(resetButtons).forEach(([id, key]) => {
    document.getElementById(id)?.addEventListener('click', () => resetResizableTable(key));
  });
  const syncCompactTableWidths = () => {
    document.querySelectorAll('table[data-resizable-table]').forEach(table => {
      const key = table.dataset.resizableTable;
      if (isCompactTableLayout()) {
        table.style.setProperty('width', '100%', 'important');
        return;
      }
      const current = table.style.getPropertyValue('width');
      if (current && current !== '100%') return;
      const total = readSavedTableTotal(key) || (key === 'accounts' ? 1500 : 0);
      if (total) applyTablePixelWidth(table, total);
    });
  };
  syncCompactTableWidths();
  window.addEventListener('resize', debounce(syncCompactTableWidths, 150));
}

// ---------- 统一列表表头筛选 ----------
const COLUMN_FILTER_RESET_IDS = {
  jobs: 'btnResetJobFiltersV2',
  accounts: 'btnResetAccountFiltersV2',
};

function columnFilterIcon(type) {
  if (type === 'search') {
    return `<svg class="column-filter-trigger-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="3.75"></circle><path d="m10 10 3 3"></path></svg>`;
  }
  if (type === 'date' || type === 'date-range') {
    return `<svg class="column-filter-trigger-icon" viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="3.5" width="11" height="10" rx="2"></rect><path d="M5 2v3M11 2v3M2.5 6.5h11"></path></svg>`;
  }
  return `<svg class="column-filter-trigger-icon" viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 3.5h11L9.3 8.3v3.4l-2.6 1.2V8.3z"></path></svg>`;
}

function columnFilterControls(header) {
  if (!header) return [];
  return Array.from(header.querySelectorAll('.column-filter-search input, .column-filter-native, .column-filter-date-field input'));
}

function columnFilterEmptyValue(header, control) {
  return control?.id === header?.dataset.columnFilter ? (header.dataset.filterEmptyValue || '') : '';
}

function refreshColumnFilterState(control) {
  const header = control?.closest?.('[data-column-filter]');
  if (!header) return;
  const hasValue = columnFilterControls(header).some(item => columnFilterValue(item) !== columnFilterEmptyValue(header, item));
  header.classList.toggle('has-filter-value', hasValue);
  if (control.matches?.('select')) renderColumnFilterOptions(control);
  renderColumnFilterSummaryForTable(header.closest('table[data-resizable-table]'));
}

function refreshColumnFilterStates() {
  document.querySelectorAll('[data-column-filter]').forEach(header => {
    const control = document.getElementById(header.dataset.columnFilter);
    if (control) refreshColumnFilterState(control);
  });
  document.querySelectorAll('table[data-resizable-table]').forEach(renderColumnFilterSummaryForTable);
}

function closeColumnFilterPopovers(exceptHeader = null) {
  document.querySelectorAll('.column-filter-header.is-filter-open').forEach(header => {
    if (header === exceptHeader) return;
    header.classList.remove('is-filter-open');
    header.querySelector('[data-column-filter-trigger]')?.setAttribute('aria-expanded', 'false');
  });
}

function closeColumnFilterSearches(exceptHeader = null, restoreFocus = false) {
  document.querySelectorAll('.column-filter-header.is-searching').forEach(header => {
    if (header === exceptHeader) return;
    header.classList.remove('is-searching');
    if (restoreFocus) header.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
  });
}

function positionColumnFilterPopover(header) {
  const trigger = header?.querySelector('[data-column-filter-trigger]');
  const popover = header?.querySelector('.column-filter-popover');
  if (!trigger || !popover) return;
  const rect = trigger.getBoundingClientRect();
  const type = header.dataset.filterType || 'search';
  const preferredWidth = type === 'select'
    ? columnFilterOptionWidth(header)
    : type === 'date-range'
    ? 292
    : type === 'date'
      ? 202
      : Math.min(220, Math.max(148, rect.width + 42));
  const width = Math.min(preferredWidth, Math.max(148, window.innerWidth - 20));
  const left = Math.max(10, Math.min(rect.left, window.innerWidth - width - 10));
  popover.style.width = `${width}px`;
  const estimatedHeight = Math.max(48, popover.offsetHeight || 48);
  const below = rect.bottom + 6;
  const top = below + estimatedHeight <= window.innerHeight - 10
    ? below
    : Math.max(10, rect.top - estimatedHeight - 6);
  popover.style.left = `${left}px`;
  popover.style.top = `${top}px`;
}

function columnFilterOptionWidth(header) {
  const labels = Array.from(header?.querySelectorAll('.column-filter-option span:first-child') || [])
    .map(item => item.textContent || '');
  const widest = Math.max(...labels.map(columnTextWidth), 0);
  return Math.min(360, Math.max(148, widest + 54));
}

function renderColumnFilterOptions(select) {
  const header = select?.closest?.('.column-filter-header');
  const list = header?.querySelector('[data-column-filter-options]');
  if (!header || !list) return;
  const statusFilter = select.dataset.facetGroup === 'status';
  const focusedValue = list.contains(document.activeElement)
    ? document.activeElement?.closest('[data-column-filter-option]')?.dataset.columnFilterOption
    : null;
  const scrollTop = list.scrollTop;
  list.innerHTML = Array.from(select.options).map(option => `
    <button type="button" class="column-filter-option" role="${select.multiple ? 'menuitemcheckbox' : 'menuitemradio'}"
      data-column-filter-option="${attrEsc(option.value)}"${statusFilter && option.value ? ` data-filter-status="${attrEsc(option.value)}"` : ''} aria-checked="${option.selected ? 'true' : 'false'}">
      <span>${esc(option.textContent || option.label || '全部')}</span>
      <svg class="column-filter-option-check" viewBox="0 0 16 16" aria-hidden="true">${select.multiple ? '<rect x="1" y="1" width="14" height="14" rx="3"></rect>' : ''}<path d="m3 8.3 3.1 3L13 4.7"></path></svg>
    </button>`).join('');
  list.scrollTop = scrollTop;
  if (focusedValue != null) {
    const buttons = Array.from(list.querySelectorAll('[data-column-filter-option]'));
    (buttons.find(button => button.dataset.columnFilterOption === focusedValue) || buttons[0])?.focus({preventScroll:true});
  }
}

function columnFilterDisplayValue(header) {
  const type = header.dataset.filterType || 'search';
  const primary = document.getElementById(header.dataset.columnFilter);
  if (!primary) return '';
  if (type === 'select') {
    const selected = primary.multiple ? Array.from(primary.selectedOptions).filter(option => option.value) : [primary.options?.[primary.selectedIndex]].filter(Boolean);
    return selected.map(option => String(option.textContent || '').replace(/\s*·\s*\d+\s*$/, '')).join('、');
  }
  if (type === 'date-range') {
    const end = document.getElementById(header.dataset.filterEndId || '');
    return [primary.value, end?.value].filter(Boolean).join(' → ');
  }
  return String(primary.value || '').trim();
}

function renderColumnFilterSummaryForTable(table) {
  if (!table) return;
  const scope = table.dataset.resizableTable;
  const summary = document.querySelector(`[data-filter-summary="${scope}"]`);
  if (!summary) return;
  const active = Array.from(table.querySelectorAll('[data-column-filter].has-filter-value')).map(header => ({
    id: header.dataset.columnFilter,
    label: header.dataset.filterTitle || '',
    value: columnFilterDisplayValue(header),
  })).filter(item => item.value);
  // A search input emits change on blur. Keep the chip receiving that click in the DOM.
  const state = JSON.stringify(active);
  if (summary.dataset.filterState === state) return;
  summary.dataset.filterState = state;
  summary.hidden = active.length === 0;
  if (!active.length) {
    summary.innerHTML = '';
    return;
  }
  summary.innerHTML = `
    <span class="column-filter-summary-label">当前筛选</span>
    ${active.map(item => `<button type="button" class="column-filter-chip" data-clear-filter-id="${attrEsc(item.id)}" title="清除 ${attrEsc(item.label)} 筛选"><span>${esc(item.label)}：${esc(item.value)}</span><span class="column-filter-chip-close" aria-hidden="true">×</span></button>`).join('')}
    <button type="button" class="column-filter-summary-clear" data-clear-all-column-filters="${attrEsc(scope)}">清除全部</button>`;
}

function clearColumnFilterHeader(header, {focus=false, close=false} = {}) {
  if (!header) return;
  const controls = columnFilterControls(header);
  const primary = document.getElementById(header.dataset.columnFilter);
  controls.forEach(control => setColumnFilterValue(control, columnFilterEmptyValue(header, control)));
  if (primary) {
    refreshColumnFilterState(primary);
    const eventName = primary.matches('input[type="search"]') ? 'input' : 'change';
    primary.dispatchEvent(new Event(eventName, {bubbles:true}));
  }
  if (close) {
    closeColumnFilterPopovers();
    closeColumnFilterSearches();
  }
  if (focus) primary?.focus({preventScroll:true});
}

function initColumnFilters() {
  document.querySelectorAll('[data-column-filter]').forEach(header => {
    if (header.dataset.columnFilterReady === '1') return;
    const id = header.dataset.columnFilter;
    const type = header.dataset.filterType || 'search';
    const label = header.textContent.trim();
    const filterLabel = header.dataset.filterLabel || `按${label}筛选`;
    const emptyValue = header.dataset.filterEmptyValue || '';
    const inputmode = header.dataset.filterInputmode ? ` inputmode="${attrEsc(header.dataset.filterInputmode)}"` : '';
    const placeholder = header.dataset.filterPlaceholder ? ` placeholder="${attrEsc(header.dataset.filterPlaceholder)}"` : '';
    const trigger = `<button type="button" class="column-filter-trigger" data-column-filter-trigger aria-expanded="false" aria-label="${attrEsc(filterLabel)}"><span class="column-filter-trigger-label">${esc(label)}</span>${columnFilterIcon(type)}</button>`;
    header.dataset.columnFilterReady = '1';
    header.dataset.filterTitle = label;
    if (type === 'search') {
      header.innerHTML = `${trigger}
        <div class="column-filter-search" data-column-filter-search>
          <svg class="column-filter-search-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="3.75"></circle><path d="m10 10 3 3"></path></svg>
          <input id="${attrEsc(id)}" type="search"${inputmode}${placeholder} aria-label="${attrEsc(filterLabel)}" autocomplete="off">
          <button type="button" class="column-filter-clear-inline" data-clear-column-filter aria-label="清空${attrEsc(label)}筛选" title="清空">×</button>
        </div>`;
      return;
    }
    if (type === 'select') {
      const multiple = header.dataset.filterMultiple === 'true' || header.closest('table')?.dataset.filterMultiple === 'true';
      header.innerHTML = `${trigger}
        <select id="${attrEsc(id)}" class="column-filter-native" hidden${multiple ? ' multiple' : ''} tabindex="-1" aria-hidden="true"><option value="${attrEsc(emptyValue)}" selected>全部</option></select>
        <div class="column-filter-popover column-filter-popover--select" role="menu" aria-label="${attrEsc(filterLabel)}">
          <div class="column-filter-options" data-column-filter-options></div>
          ${multiple ? '<div class="column-filter-multiple-footer"><span>可多选</span><button type="button" data-close-column-filter>完成</button></div>' : ''}
        </div>`;
      header.querySelector('[data-column-filter-trigger]')?.setAttribute('aria-haspopup', 'menu');
      renderColumnFilterOptions(document.getElementById(id));
      return;
    }
    const endId = header.dataset.filterEndId || '';
    const isRange = type === 'date-range' && endId;
    header.innerHTML = `${trigger}
      <div class="column-filter-popover column-filter-popover--date${isRange ? ' column-filter-popover--range' : ''}" role="dialog" aria-label="${attrEsc(filterLabel)}">
        <label class="column-filter-date-field"><span>${isRange ? '从' : '选择日期'}</span><input id="${attrEsc(id)}" type="date" aria-label="${attrEsc(filterLabel)}${isRange ? '开始' : ''}"></label>
        ${isRange ? `<label class="column-filter-date-field"><span>至</span><input id="${attrEsc(endId)}" type="date" aria-label="${attrEsc(filterLabel)}结束"></label>` : ''}
        <button type="button" class="column-filter-date-clear" data-clear-column-filter>清除日期</button>
      </div>`;
    header.querySelector('[data-column-filter-trigger]')?.setAttribute('aria-haspopup', 'dialog');
  });

  document.addEventListener('click', event => {
    const chip = event.target.closest('[data-clear-filter-id]');
    if (chip) {
      const control = document.getElementById(chip.dataset.clearFilterId || '');
      clearColumnFilterHeader(control?.closest?.('[data-column-filter]'));
      return;
    }
    const clearAll = event.target.closest('[data-clear-all-column-filters]');
    if (clearAll) {
      document.getElementById(COLUMN_FILTER_RESET_IDS[clearAll.dataset.clearAllColumnFilters])?.click();
      return;
    }
    const trigger = event.target.closest('[data-column-filter-trigger]');
    if (trigger) {
      event.preventDefault();
      event.stopPropagation();
      document.querySelectorAll('.toolbar-overflow[open]').forEach(item => item.removeAttribute('open'));
      closeAccountsV2MoreMenus();
      const header = trigger.closest('.column-filter-header');
      const type = header.dataset.filterType || 'search';
      if (type === 'search') {
        closeColumnFilterPopovers();
        closeColumnFilterSearches(header);
        header.classList.add('is-searching');
        requestAnimationFrame(() => {
          const input = document.getElementById(header.dataset.columnFilter);
          input?.focus({preventScroll:true});
          input?.select();
        });
        return;
      }
      const willOpen = !header.classList.contains('is-filter-open');
      closeColumnFilterSearches();
      closeColumnFilterPopovers(willOpen ? header : null);
      header.classList.toggle('is-filter-open', willOpen);
      trigger.setAttribute('aria-expanded', String(willOpen));
      if (willOpen) {
        requestAnimationFrame(() => {
          if (type === 'select') {
            renderColumnFilterOptions(document.getElementById(header.dataset.columnFilter));
            positionColumnFilterPopover(header);
            header.querySelector('.column-filter-option[aria-checked="true"], .column-filter-option')?.focus({preventScroll:true});
          } else {
            positionColumnFilterPopover(header);
            header.querySelector('.column-filter-date-field input')?.focus({preventScroll:true});
          }
        });
      }
      return;
    }
    const option = event.target.closest('[data-column-filter-option]');
    if (option) {
      event.preventDefault();
      event.stopPropagation();
      const header = option.closest('.column-filter-header');
      const select = document.getElementById(header?.dataset.columnFilter || '');
      if (!select) return;
      const value = option.dataset.columnFilterOption ?? '';
      if (select.multiple) {
        const selected = new Set(columnFilterValue(select).split(',').filter(Boolean));
        if (!value) selected.clear();
        else if (selected.has(value)) selected.delete(value);
        else selected.add(value);
        setColumnFilterValue(select, Array.from(selected).join(','));
      } else select.value = value;
      refreshColumnFilterState(select);
      select.dispatchEvent(new Event('change', {bubbles:true}));
      if (!select.multiple) {
        closeColumnFilterPopovers();
        header.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
      }
      return;
    }
    const done = event.target.closest('[data-close-column-filter]');
    if (done) {
      const header = done.closest('.column-filter-header');
      closeColumnFilterPopovers();
      header?.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
      return;
    }
    const clear = event.target.closest('[data-clear-column-filter]');
    if (clear) {
      event.preventDefault();
      event.stopPropagation();
      const header = clear.closest('.column-filter-header');
      const type = header?.dataset.filterType || 'search';
      clearColumnFilterHeader(header, {focus:type === 'search', close:type !== 'search'});
      return;
    }
    if (!event.target.closest('.column-filter-popover')) closeColumnFilterPopovers();
    if (!event.target.closest('.column-filter-header.is-searching')) closeColumnFilterSearches();
    if (!event.target.closest('.toolbar-overflow')) document.querySelectorAll('.toolbar-overflow[open]').forEach(item => item.removeAttribute('open'));
    else if (event.target.closest('.toolbar-overflow-menu button')) event.target.closest('.toolbar-overflow')?.removeAttribute('open');
  });
  document.addEventListener('keydown', event => {
    const option = event.target.closest?.('[data-column-filter-option]');
    if (option && ['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
      event.preventDefault();
      const options = Array.from(option.closest('[data-column-filter-options]').querySelectorAll('[data-column-filter-option]'));
      const index = options.indexOf(option);
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? options.length - 1
        : (index + (event.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length;
      options[next]?.focus();
      return;
    }
    const search = event.target.closest?.('.column-filter-search input');
    if (search && (event.key === 'Enter' || event.key === 'Escape')) {
      event.preventDefault();
      closeColumnFilterSearches(null, true);
      return;
    }
    if (event.key === 'Escape' && event.target.closest?.('.column-filter-popover')) {
      const header = event.target.closest('.column-filter-header');
      closeColumnFilterPopovers();
      header?.querySelector('[data-column-filter-trigger]')?.focus({preventScroll:true});
    }
  });
  document.addEventListener('input', event => refreshColumnFilterState(event.target), true);
  document.addEventListener('change', event => {
    refreshColumnFilterState(event.target);
    const header = event.target.closest?.('.column-filter-header');
    if (header?.dataset.filterType === 'date') closeColumnFilterPopovers();
  }, true);
  window.addEventListener('resize', () => closeColumnFilterPopovers());
  window.addEventListener('scroll', event => {
    if (event.target?.closest?.('.column-filter-options')) return;
    closeColumnFilterPopovers();
    closeColumnFilterSearches();
  }, true);
  refreshColumnFilterStates();
}

initColumnFilters();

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
const TOAST_MAX_VISIBLE = 5;
const TOAST_DEFAULT_DURATION = {
  success: 3200,
  info: 3400,
  warning: 4500,
  error: 5500,
};
const TOAST_ICONS = {
  success: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.4 2.4 4.8-5.2"/></svg>',
  error: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m9.5 9.5 5 5M14.5 9.5l-5 5"/></svg>',
  warning: '<svg viewBox="0 0 24 24"><path d="M10.3 3.9 2.2 18a2 2 0 0 0 1.7 3h16.2a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4.5"/><path d="M12 17h.01"/></svg>',
  info: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 10.5v5.5"/><path d="M12 7.5h.01"/></svg>',
};

function inferToastTone(text) {
  const s = String(text || '').trim();
  if (!s) return 'info';
  if (/失败|错误|出错|无效|异常|不可用|超时|拒绝|不能为空|未能|无法|找不到|未找到|未就绪|缺少|不允许|不能|非法|超限|中断|崩溃/.test(s)) {
    return 'error';
  }
  if (/请先|注意|需重启|重启后生效|警告|部分|跳过|尚未|不足|上限|冲突|重复|为空|没有可|没有匹配|暂无|仍在执行|待处理/.test(s)) {
    return 'warning';
  }
  if (/成功|已保存|已复制|已启动|已开始|已恢复|已创建|已删除|已提交|已入队|已同步|已通过|已更新|已更换|已接受|已受理|已完成|已归档|已清空|已重置|已解绑|已绑定|已取消|已终止|已暂停|已停止|已发送|已导出|已上传|已释放|已加入|已移除|已标记|已刷新|已触发|已撤销|已应用|已写入|连接正常|测试通过|通过/.test(s)) {
    return 'success';
  }
  return 'info';
}

function normalizeToastInput(input, options) {
  let payload = {};
  if (input && typeof input === 'object' && !Array.isArray(input)) {
    payload = { ...input };
  } else {
    payload = { message: input == null ? '' : String(input) };
    if (typeof options === 'string') payload.tone = options;
    else if (options && typeof options === 'object') payload = { ...payload, ...options };
  }
  const message = String(payload.message ?? '').trim();
  const title = String(payload.title ?? '').trim();
  const details = String(payload.details ?? '').trim();
  const rawTone = String(payload.tone ?? '').trim().toLowerCase();
  const tone = ['success', 'error', 'warning', 'info'].includes(rawTone)
    ? rawTone
    : inferToastTone(`${title} ${message} ${details}`);
  const duration = Number.isFinite(Number(payload.duration)) && Number(payload.duration) >= 0
    ? Number(payload.duration)
    : TOAST_DEFAULT_DURATION[tone];
  return { message, title, details, tone, duration };
}

function syncToastPopover(container, open) {
  if (!container) return;
  if (open) {
    container.classList.add('show');
    if (typeof container.showPopover === 'function') {
      try {
        const isOpen = typeof container.matches === 'function' && container.matches(':popover-open');
        const hasOpenDialog = Boolean(document.querySelector('dialog[open]'));
        if (isOpen && hasOpenDialog) container.hidePopover();
        if (!isOpen || hasOpenDialog) container.showPopover();
      } catch (_) {}
    }
    return;
  }
  container.classList.remove('show');
  if (typeof container.hidePopover === 'function') {
    try {
      if (typeof container.matches !== 'function' || container.matches(':popover-open')) {
        container.hidePopover();
      }
    } catch (_) {}
  }
}

function showToast(t, options) {
  const container = $('#toast');
  if (!container) return null;
  const spec = normalizeToastInput(t, options);
  if (!spec.message && !spec.title) return null;

  const dedupeKey = `${spec.tone}|${spec.title}|${spec.message}|${spec.details}`;
  const activeItems = Array.from(container.children).filter(node => !node.classList.contains('is-leaving'));
  const duplicate = activeItems.find(node => node.dataset.toastKey === dedupeKey);
  if (duplicate && typeof duplicate._refreshToast === 'function') {
    if (container.firstElementChild !== duplicate) container.prepend(duplicate);
    syncToastPopover(container, true);
    duplicate._refreshToast(spec.duration);
    return duplicate._dismissToast;
  }

  while (activeItems.length >= TOAST_MAX_VISIBLE) {
    const oldest = activeItems.pop();
    if (oldest && typeof oldest._dismissToast === 'function') oldest._dismissToast(true);
    else oldest?.remove();
  }

  const item = document.createElement('div');
  item.className = `toast-item is-${spec.tone}`;
  item.dataset.toastKey = dedupeKey;
  item.dataset.toastTone = spec.tone;
  item.setAttribute('role', spec.tone === 'error' ? 'alert' : 'status');

  const icon = document.createElement('span');
  icon.className = 'toast-icon';
  icon.setAttribute('aria-hidden', 'true');
  icon.innerHTML = TOAST_ICONS[spec.tone] || TOAST_ICONS.info;

  const body = document.createElement('div');
  body.className = 'toast-body';
  if (spec.title) {
    const titleEl = document.createElement('div');
    titleEl.className = 'toast-title';
    titleEl.textContent = spec.title;
    body.appendChild(titleEl);
  }
  if (spec.message) {
    const msgEl = document.createElement('div');
    msgEl.className = 'toast-message';
    msgEl.textContent = spec.message;
    body.appendChild(msgEl);
  }
  if (spec.details) {
    const detailsEl = document.createElement('div');
    detailsEl.className = 'toast-details';
    detailsEl.textContent = spec.details;
    body.appendChild(detailsEl);
  }

  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'toast-close';
  closeBtn.setAttribute('aria-label', '关闭通知');
  closeBtn.textContent = '×';

  item.append(icon, body, closeBtn);

  let progressEl = null;
  if (spec.duration > 0) {
    progressEl = document.createElement('span');
    progressEl.className = 'toast-progress';
    progressEl.setAttribute('aria-hidden', 'true');
    progressEl.style.setProperty('--toast-duration', `${spec.duration}ms`);
    item.appendChild(progressEl);
  }

  let timerId = null;
  let remaining = spec.duration;
  let deadline = 0;
  let paused = false;
  let dismissed = false;

  const finalizeRemove = () => {
    item.remove();
    if (!container.childElementCount) syncToastPopover(container, false);
  };

  const dismiss = (immediate = false) => {
    if (dismissed) return;
    dismissed = true;
    clearTimeout(timerId);
    if (immediate) {
      finalizeRemove();
      return;
    }
    item.classList.remove('is-visible');
    item.classList.add('is-leaving');
    setTimeout(finalizeRemove, 200);
  };

  const scheduleDismiss = delay => {
    clearTimeout(timerId);
    if (!(delay > 0) || dismissed) return;
    remaining = delay;
    deadline = Date.now() + delay;
    timerId = setTimeout(() => dismiss(false), delay);
  };

  const pause = () => {
    if (paused || dismissed || !(remaining > 0)) return;
    paused = true;
    clearTimeout(timerId);
    remaining = Math.max(1200, deadline - Date.now());
  };

  const resume = () => {
    if (!paused || dismissed) return;
    paused = false;
    if (remaining > 0) scheduleDismiss(remaining);
  };

  item._dismissToast = dismiss;
  item._refreshToast = nextDuration => {
    if (dismissed) return;
    const ms = nextDuration > 0 ? nextDuration : spec.duration;
    if (progressEl && ms > 0) {
      progressEl.style.animation = 'none';
      void progressEl.offsetWidth;
      progressEl.style.setProperty('--toast-duration', `${ms}ms`);
      progressEl.style.animation = '';
    }
    item.classList.remove('is-pulsing');
    void item.offsetWidth;
    item.classList.add('is-pulsing');
    paused = false;
    if (ms > 0) scheduleDismiss(ms);
  };

  closeBtn.addEventListener('click', () => dismiss(false));
  item.addEventListener('mouseenter', pause);
  item.addEventListener('mouseleave', resume);
  item.addEventListener('focusin', pause);
  item.addEventListener('focusout', resume);

  container.prepend(item);
  syncToastPopover(container, true);
  requestAnimationFrame(() => {
    if (!dismissed) item.classList.add('is-visible');
  });
  if (spec.duration > 0) scheduleDismiss(spec.duration);
  return dismiss;
}

showToast.inferTone = inferToastTone;
showToast.dismissAll = () => {
  const container = $('#toast');
  if (!container) return;
  Array.from(container.children).forEach(node => {
    if (typeof node._dismissToast === 'function') node._dismissToast(true);
    else node.remove();
  });
  syncToastPopover(container, false);
};
async function copyText(text, showFeedback = true) {
  if (!text) return false;
  try {
    if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(text);
    else {
      const previousFocus = document.activeElement;
      const textarea = document.createElement('textarea');
      textarea.value = text;
      textarea.style.position = 'fixed';
      textarea.style.opacity = '0';
      const container = previousFocus?.closest('dialog[open], [role="dialog"]') || document.body;
      container.appendChild(textarea);
      try {
        textarea.select();
        if (!document.execCommand('copy')) throw new Error('复制失败');
      } finally {
        textarea.remove();
        if (previousFocus instanceof HTMLElement && previousFocus.isConnected) previousFocus.focus({preventScroll: true});
      }
    }
    if (showFeedback) showToast('已复制');
    return true;
  } catch(e) {
    if (showFeedback) showToast('复制失败');
    return false;
  }
}
async function api(url, opts = {}) {
  const method = String(opts.method || 'GET').toUpperCase();
  const key = method === 'GET' ? String(url) : '';
  if (key && API_INFLIGHT.has(key)) return API_INFLIGHT.get(key);
  const request = (async () => {
    const r = await fetch(url, opts);
    const j = await r.json().catch(()=>({}));
    if (!r.ok) {
      const error = new Error(j.error || ('HTTP '+r.status));
      error.status = r.status;
      error.code = j.code || '';
      error.fields = j.fields && typeof j.fields === 'object' ? j.fields : {};
      throw error;
    }
    return j;
  })();
  if (key) {
    API_INFLIGHT.set(key, request);
    request.then(() => API_INFLIGHT.delete(key), () => API_INFLIGHT.delete(key));
  }
  return request;
}
async function apiCached(url, opts = {}, ttlMs = 10000) {
  const method = String(opts.method || 'GET').toUpperCase();
  if (method !== 'GET' || ttlMs <= 0) return api(url, opts);
  const key = String(url);
  const cached = API_CACHE.get(key);
  if (cached && cached.expiresAt > Date.now()) return cached.value;
  const value = await api(url, opts);
  API_CACHE.set(key, {value, expiresAt: Date.now() + ttlMs});
  return value;
}
function invalidateApiCache(prefix = '') {
  for (const key of API_CACHE.keys()) if (!prefix || key.startsWith(prefix)) API_CACHE.delete(key);
}
function markViewReady(key) {
  if (key) VIEW_READY.set(key, Date.now());
}
function ensureViewLoaded(key, loader, maxAge = VIEW_REFRESH_MAX_AGE_MS) {
  const loadedAt = VIEW_READY.get(key) || 0;
  if (!loadedAt || Date.now() - loadedAt > maxAge) return loader();
  return Promise.resolve();
}
let CAPABILITIES = {features:{}, email_sources:{}};
const FEATURE_SELECTORS = {
  register: '#btnStartV2,#btnStart',
  live_check: '#btnCheckSelectedLiveTopV2,#btnCheckSelectedLiveV2,#btnCheckSelectedLiveTop,#btnCheckSelectedLive,[data-account-live-check]',
  token_refresh: '#btnRefreshSelectedTokenV2,#btnRefreshSelectedTokenTopV2,#btnRefreshSelectedTokenTop,#btnRefreshSelectedToken,[data-account-token-refresh]',
  password_setup: '#btnAddPasswordSelectedAccountsV2,#btnChangePasswordSelectedAccountsV2,[data-account-action="password"],[data-account-action="password_change"]',
  twofa_change: '#btnChangeTwofaSelectedAccountsV2,[data-account-action="twofa_change"]',
  account_setup: '#btnSetupSelectedAccountsV2,[data-account-setup]',
  plan_check: '#btnCheckSelectedPlansV2,#btnCheckSelectedPlans,[data-plan-check]',
  extract_link: '#btnExtractSelectedLinksV2,#btnExtractSelectedLinks,[data-extract-link]',
  sub2_upload: '#btnUploadSelectedCodexSub2V2,#btnUploadSelectedCodexSub2,#btnCodexUploadSub2V2,[data-codex-upload-sub2]',
  c2a_sync: '#btnReimportSelectedC2aV2,[data-c2a-reimport]',
  codex_retry: '#btnRetrySelectedCodexV2,#btnRetrySelectedCodex,#btnCodexReauthorizeBulkV2,[data-codex-retry],[data-codex-reauthorize]',
  cpa_download: '#btnDownloadSelectedCpaV2,#btnDownloadSelectedCpa,#btnCodexDownloadBulkCpaV2,#btnCodexDownloadBulkCpa,[data-codex-download-cpa]',
  deactivation_mail: '#btnCheckSelectedDeactivationMailV2,#btnCheckSelectedDeactivationMail,[data-account-deactivation-mail]',
  proxy_provider_test: '#btnTestProxyProviderV2,#btnTestProxy1024V2,#btnTestProxy1024',
  roxy_workspaces: '#btnLoadRoxyWorkspacesV2,#btnLoadRoxyWorkspaces',
  icloud_hme: '#btnTestICloudHMEV2,#btnTestICloudHME',
  email_butler_test: '#btnTestEmailButlerV2,#btnTestEmailButler',
};
function applyFeatureGates(root=document) {
  for (const [feature, selector] of Object.entries(FEATURE_SELECTORS)) {
    const item = (CAPABILITIES.features || {})[feature];
    if (!item) continue;
    root.querySelectorAll(selector).forEach(btn => {
      if (!btn.dataset.featureBaseTitle) btn.dataset.featureBaseTitle = btn.title || '';
      btn.dataset.feature = feature;
      btn.classList.toggle('feature-unavailable', !item.enabled);
      btn.setAttribute('aria-disabled', item.enabled ? 'false' : 'true');
      btn.title = item.enabled ? btn.dataset.featureBaseTitle : `不可用：${item.reason || '缺少必要配置'}`;
    });
  }
}
async function loadCapabilities() {
  try {
    CAPABILITIES = await apiCached('/api/capabilities', {}, 30000);
    window.AccountsPage?.setCapabilities?.(CAPABILITIES.features || {});
    applyFeatureGates();
  } catch (_) {}
}
document.addEventListener('click', (event) => {
  const blocked = event.target.closest('button.feature-unavailable');
  if (!blocked) return;
  event.preventDefault(); event.stopImmediatePropagation();
  const item = (CAPABILITIES.features || {})[blocked.dataset.feature] || {};
  showToast(item.reason || '功能缺少必要配置');
}, true);
new MutationObserver(() => applyFeatureGates()).observe(document.body, {childList:true, subtree:true});
function debounce(fn, wait=250) {
  let t = null;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), wait); };
}

// ---------- Tab 切换与浏览器历史 ----------
const TAB_META = {
  overview: { title: '平台总览', description: '账号、邮箱、任务和网络资源运行状态' },
  register: { title: '注册中心', description: '发起批次并追踪自动化注册流程' },
  bulk: { title: '批量任务', description: '按筛选范围创建、暂停和追踪批量账号操作' },
  teams: { title: 'Team 管理', description: '管理工作区成员、批量拉人与席位边界' },
  tasks: { title: '任务中心', description: '统一查看注册、恢复、Codex 补跑和账号操作的任务链路' },
  'extract-workbench': { title: '提链工作台', description: '管理提链、支付状态和 Plus 权益核验' },
  'extract-stats': { title: '提链统计', description: '查看提链产出、支付转化、平台表现和失败分布' },
  accounts: { title: '账号资产', description: '查询、筛选和批量维护已注册账号' },
  codex: { title: 'Codex 授权', description: '管理 OAuth 凭证、归档与导出状态' },
  outlook: { title: '邮箱资源池', description: '统一维护注册邮箱素材及可用状态' },
  'proxy-traffic': { title: '代理与流量', description: '查看持久化线路租约、线路历史和请求流量' },
  config: { title: '运行配置', description: '调整安全的运行参数与服务集成' },
};
const NAV_ALLOWED_TABS = ['overview','register','bulk','teams','tasks','accounts','codex','outlook','proxy-traffic','config','extract-workbench','extract-stats'];
const NAV_HISTORY_KEY = 'gptConsoleNav';
let ACTIVE_TAB = 'overview';
let navigationHistoryBound = false;

function navigationModuleForTab(tab) {
  return ['register', 'accounts', 'codex', 'outlook', 'proxy-traffic'].includes(tab) ? tab : null;
}
function normalizeNavigationState(raw) {
  const tab = NAV_ALLOWED_TABS.includes(raw?.tab) ? raw.tab : 'overview';
  if (tab === 'bulk') {
    const nav = {tab, view: ['list','create','detail'].includes(raw?.view) ? raw.view : 'list'};
    for (const key of ['batch_id','round_id','result_state','reason_code','cursor','q','operation','state','created_from','created_to']) {
      if (raw?.[key]) nav[key] = String(raw[key]);
    }
    if (nav.view === 'detail' && !/^\d+$/.test(nav.batch_id || '')) return {tab, view:'list'};
    return nav;
  }
  if (tab === 'teams') {
    const view = raw?.view === 'detail' ? 'detail' : 'list';
    if (view === 'detail') {
      const teamId = typeof raw?.team_id === 'string' ? raw.team_id.trim() : '';
      if (!/^[1-9]\d*$/.test(teamId)) return {tab, view:'list'};
      const section = raw?.section === 'invitations' ? 'invitations' : 'members';
      return {tab, view:'detail', team_id: teamId, section};
    }
    return {tab, view:'list'};
  }
  const module = navigationModuleForTab(tab);
  const view = raw?.view;
  if (module && view && MODULE_VIEW_META[module]?.[view] !== undefined) return {tab, module, view};
  return {tab};
}
function currentNavigationState() {
  const tab = NAV_ALLOWED_TABS.includes(ACTIVE_TAB) ? ACTIVE_TAB : 'overview';
  if (tab === 'bulk' && window.BulkTasks) return normalizeNavigationState(BulkTasks.navigationState());
  if (tab === 'teams' && window.TeamsPage) return normalizeNavigationState(window.TeamsPage.navigationState());
  const module = navigationModuleForTab(tab);
  const view = module ? document.getElementById(`tab-${module}`)?.dataset.moduleView : null;
  return normalizeNavigationState({tab, view});
}
function navigationHash(state) {
  const nav = normalizeNavigationState(state);
  if (nav.tab === 'bulk') {
    const {tab, view, ...params} = nav;
    const query = new URLSearchParams(params).toString();
    return `#bulk/${view}${query ? `?${query}` : ''}`;
  }
  if (nav.tab === 'teams') {
    if (nav.view === 'detail' && nav.team_id) {
      const query = new URLSearchParams({team_id: nav.team_id, section: nav.section || 'members'}).toString();
      return `#teams/detail?${query}`;
    }
    return '#teams';
  }
  return `#${nav.tab}${nav.module && nav.view ? `/${encodeURIComponent(nav.view)}` : ''}`;
}
function parseNavigationHash(hash) {
  const bulk = String(hash || '').match(/^#bulk(?:\/(list|create|detail))?(?:\?(.*))?$/);
  if (bulk) return normalizeNavigationState({...Object.fromEntries(new URLSearchParams(bulk[2] || '')),tab:'bulk',view:bulk[1] || 'list'});
  const teams = String(hash || '').match(/^#teams(?:\/(list|detail))?(?:\?(.*))?$/);
  if (teams) return normalizeNavigationState({...Object.fromEntries(new URLSearchParams(teams[2] || '')),tab:'teams',view:teams[1] || 'list'});
  const parts = String(hash || '').replace(/^#/, '').split('/').filter(Boolean);
  if (!parts.length || !NAV_ALLOWED_TABS.includes(parts[0]) || parts.length > 2) return null;
  let view = '';
  if (parts[1]) {
    try { view = decodeURIComponent(parts[1]); } catch (_) { return null; }
  }
  const nav = normalizeNavigationState({tab: parts[0], view});
  return parts[1] && !nav.view ? null : nav;
}
function historyNavigationState() {
  if (history.state?.[NAV_HISTORY_KEY]) {
    if (history.state.gptConsoleNavTab === 'bulk') return normalizeNavigationState(history.state.gptConsoleBulkNav || {tab:'bulk',view:'list'});
    if (history.state.gptConsoleNavTab === 'teams') return normalizeNavigationState(history.state.gptConsoleTeamsNav || {tab:'teams',view:'list'});
    return normalizeNavigationState({tab: history.state.gptConsoleNavTab, view: history.state.gptConsoleNavView});
  }
  return parseNavigationHash(location.hash);
}
function updateNavigationBackButton() {
  const button = $('#navHistoryBack');
  if (!button) return;
  const index = Number(history.state?.gptConsoleNavIndex || 0);
  button.disabled = index <= 0;
}
function recordNavigationHistory(mode = 'push') {
  const nav = currentNavigationState();
  const hash = navigationHash(nav);
  const current = historyNavigationState();
  if (mode === 'push' && current && JSON.stringify(current) === JSON.stringify(nav) && location.hash === hash) {
    updateNavigationBackButton();
    return;
  }
  const currentIndex = history.state?.[NAV_HISTORY_KEY] ? Number(history.state.gptConsoleNavIndex || 0) : 0;
  const nextIndex = mode === 'push' ? currentIndex + 1 : currentIndex;
  const nextState = {
    ...(history.state || {}),
    [NAV_HISTORY_KEY]: true,
    gptConsoleNavTab: nav.tab,
    gptConsoleNavView: nav.view || '',
    gptConsoleBulkNav: nav.tab === 'bulk' ? nav : null,
    gptConsoleTeamsNav: nav.tab === 'teams' ? nav : null,
    gptConsoleNavIndex: nextIndex,
  };
  history[mode === 'push' ? 'pushState' : 'replaceState'](nextState, '', hash);
  updateNavigationBackButton();
}
function applyNavigationState(raw) {
  const nav = normalizeNavigationState(raw);
  if (nav.tab === 'bulk' && window.BulkTasks) BulkTasks.restoreNavigation(nav);
  if (nav.tab === 'teams' && window.TeamsPage) window.TeamsPage.restoreNavigation(nav);
  // 激活标签前先同步目标子视图与归档范围，避免历史恢复或直开 Hash 时先按旧视图发请求。
  if (nav.module && nav.view) {
    const tab = document.getElementById(`tab-${nav.module}`);
    if (tab && tab.dataset.moduleView !== nav.view && nav.tab === ACTIVE_TAB) closePageDialogsForNavigation();
    if (tab) tab.dataset.moduleView = nav.view;
    if (nav.module === 'accounts' && nav.view !== 'sales') {
      SHOW_ARCHIVED_ACCOUNTS = nav.view === 'archived';
      window.AccountsPage?.setAccountView?.(nav.view);
    }
    localStorage.setItem(`gpt_console_module_view_${nav.module}`, nav.view);
    document.querySelectorAll(`[data-module-subnav="${nav.module}"] [data-view]`).forEach(btn => {
      btn.classList.toggle('is-active', btn.dataset.view === nav.view);
    });
  }
  activateTab(nav.tab, true, 'none');
  updateNavigationBackButton();
}
function initializeNavigationHistory(fallbackTab = 'overview') {
  const fromLocation = parseNavigationHash(location.hash);
  if (fromLocation) applyNavigationState(fromLocation);
  else activateTab(fallbackTab, false, 'none');
  recordNavigationHistory('replace');
  if (navigationHistoryBound) return;
  navigationHistoryBound = true;
  $('#navHistoryBack')?.addEventListener('click', () => {
    if (!$('#navHistoryBack').disabled) history.back();
  });
  window.addEventListener('popstate', () => {
    applyNavigationState(historyNavigationState() || {tab: 'overview'});
  });
}
function closeMobileSidebar() {
  document.body.classList.remove('sidebar-open');
  const toggle = $('#mobileNavToggle');
  if (toggle) toggle.setAttribute('aria-expanded', 'false');
}
function toggleMobileSidebar() {
  const open = document.body.classList.toggle('sidebar-open');
  const toggle = $('#mobileNavToggle');
  if (toggle) toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
}
function containVerticalScroll(el) {
  if (!el || el.dataset.scrollContained === '1') return;
  el.dataset.scrollContained = '1';
  el.addEventListener('wheel', event => {
    const overflowY = getComputedStyle(el).overflowY;
    if (overflowY !== 'auto' && overflowY !== 'scroll') return;
    const canScroll = el.scrollHeight > el.clientHeight + 1;
    const atTop = el.scrollTop <= 0;
    const atBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 1;
    if (!canScroll || (event.deltaY < 0 && atTop) || (event.deltaY > 0 && atBottom)) {
      event.preventDefault();
    }
  }, { passive: false });
}
containVerticalScroll(document.querySelector('.sidebar-nav'));
containVerticalScroll(document.querySelector('#configNavV2'));
$('#mobileNavToggle')?.addEventListener('click', toggleMobileSidebar);
$('#sidebarScrim')?.addEventListener('click', closeMobileSidebar);
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMobileSidebar(); });
function updateTopbarClock() {
  const el = $('#topbarClock');
  if (!el) return;
  el.textContent = new Intl.DateTimeFormat('zh-CN', {
    month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', hour12:false
  }).format(new Date()).replace('/', ' / ');
}
updateTopbarClock();
setInterval(updateTopbarClock, 30000);

function closePageDialogsForNavigation() {
  window.DashboardPage?.closeDialogs?.();
  window.RegistrationPage?.closeDetail?.();
  window.ExtractWorkbenchPage?.closeDialogs?.();
  window.TeamsPage?.closeDialogs?.();
  window.SalesPage?.closeDialogs?.();
  window.EmailPage?.closeDialogs();
  window.ProxyTraffic?.closeDetail({restoreFocus:false});
  window.TaskCenter?.closeDetail();
  // 离开页面时走完整关闭逻辑，清理轮询、焦点状态和滚动锁。
  const dialogs = [
    ['accountDetailDrawer', typeof closeAccountDetail === 'function' ? () => closeAccountDetail(false) : null],
    ['emailChangeModal', typeof closeEmailChangeModal === 'function' ? () => closeEmailChangeModal({restoreFocus:false}) : null],
    ['liveLogPanel', typeof closeLiveLogModal === 'function' ? closeLiveLogModal : null],
    ['overviewCustomizer', typeof closeOverviewCustomizer === 'function' ? closeOverviewCustomizer : null],
  ];
  for (const [id, close] of dialogs) {
    const panel = document.getElementById(id);
    if (panel && !panel.classList.contains('hidden') && close) close();
  }
}

function activateTab(tab, persist=true, historyMode=persist ? 'push' : 'none') {
  if (!NAV_ALLOWED_TABS.includes(tab)) tab = 'overview';
  if (tab !== ACTIVE_TAB) closePageDialogsForNavigation();
  // 切换菜单时清理非键盘聚焦的残留焦点，避免旧菜单项留下背景高亮。
  const focusedSidebarBtn = document?.activeElement?.closest?.('.sidebar-nav button');
  if (focusedSidebarBtn) {
    let keepKeyboardFocus = false;
    try { keepKeyboardFocus = focusedSidebarBtn.matches?.(':focus-visible'); } catch (_) {}
    if (!keepKeyboardFocus) focusedSidebarBtn.blur?.();
  }
  ACTIVE_TAB = tab;
  const sidebarTab = tab === 'extract-stats' ? 'extract-workbench' : tab;
  $$('.sidebar-nav button[data-tab]').forEach(x => {
    const subnav = x.classList.contains('sidebar-subnav-item');
    const active = x.dataset.tab === (subnav ? tab : sidebarTab);
    const extractParent = !subnav && x.dataset.tab === 'extract-workbench';
    x.classList.toggle(subnav ? 'is-active' : 'active', active);
    if (extractParent) x.setAttribute('aria-expanded', String(active));
    if (active && !extractParent) x.setAttribute('aria-current', 'page');
    else x.removeAttribute('aria-current');
  });
  $$('.sidebar-module[data-sidebar-module]').forEach(item => {
    item.classList.toggle('is-open', item.dataset.sidebarModule === sidebarTab);
  });
  const contentTabs = ['overview','register','bulk','teams','accounts','codex','outlook','proxy-traffic','config','extract-workbench','extract-stats'];
  const accountTab = $('#tab-accounts');
  if (tab === 'tasks' && accountTab) accountTab.dataset.moduleView = 'tasks';
  if (tab === 'accounts' && accountTab?.dataset.moduleView === 'tasks') {
    const savedAccountsView = localStorage.getItem('gpt_console_module_view_accounts');
    accountTab.dataset.moduleView = Object.hasOwn(MODULE_VIEW_META.accounts, savedAccountsView)
      ? savedAccountsView : SHOW_ARCHIVED_ACCOUNTS ? 'archived' : 'active';
  }
  const contentTab = tab === 'tasks' ? 'accounts' : tab;
  contentTabs.forEach(t => $('#tab-'+t).classList.toggle('hidden', t !== contentTab));
  if (typeof updateModalScrollLock === 'function') updateModalScrollLock();
  const meta = TAB_META[tab];
  const currentView = document.getElementById(`tab-${contentTab}`)?.dataset.moduleView;
  const description = MODULE_VIEW_META[tab]?.[currentView] ?? meta.description;
  if ($('#topbarTitle')) $('#topbarTitle').textContent = meta.title;
  if ($('#topbarDescription')) $('#topbarDescription').textContent = description;
  document.title = `${meta.title} · Turb Console`;
  closeMobileSidebar();
  if (persist) localStorage.setItem('gpt_console_active_tab', tab);
  window.DashboardPage?.setVisible(tab === 'overview');
  if (tab === 'register') {
    window.RegistrationPage?.setView($('#tab-register')?.dataset.moduleView === 'tasks' ? 'tasks' : 'launch');
    if (!window.RegistrationPage) refreshJobs({coalesce: true});
  }
  window.RegistrationPage?.setVisible(tab === 'register');
  window.ExtractWorkbenchPage?.setVisible(tab === 'extract-workbench');
  window.ExtractStatsPage?.setVisible(tab === 'extract-stats');
  if (tab === 'overview' && !window.DashboardPage) ensureViewLoaded('overview', loadDashboard);
  if (tab === 'bulk' && window.BulkTasks) void BulkTasks.activate();
  window.BulkTasks?.setVisible(tab === 'bulk');
  if (tab === 'teams' && window.TeamsPage) void window.TeamsPage.activate();
  window.TeamsPage?.setVisible(tab === 'teams');
  window.TaskCenter?.setVisible(tab === 'tasks');
  if (tab === 'accounts') {
    const view = $('#tab-accounts')?.dataset.moduleView || 'active';
    if (view !== 'sales') {
      if (window.AccountsPage) {
        if (typeof window.AccountsPage.setAccountView === 'function') window.AccountsPage.setAccountView(view);
        else window.AccountsPage.setArchived(view === 'archived');
      }
      else ensureViewLoaded(`accounts:${view}`, loadAccounts);
    }
  }
  const salesVisible = tab === 'accounts' && $('#tab-accounts')?.dataset.moduleView === 'sales';
  $('#salesPanel')?.classList.toggle('hidden', !salesVisible);
  $('#accountsPanelV2')?.classList.toggle('hidden', salesVisible);
  window.SalesPage?.setVisible(salesVisible);
  window.AccountsPage?.setVisible(tab === 'accounts' && !salesVisible);
  if (tab === 'codex') {
    const archived = $('#tab-codex')?.dataset.moduleView === 'archived';
    window.CodexCredentials?.setArchived(archived);
  }
  window.CodexCredentials?.setVisible(tab === 'codex');
  window.EmailPage?.setView($('#tab-outlook')?.dataset.moduleView || 'overview');
  window.EmailPage?.setVisible(tab === 'outlook');
  window.ProxyTraffic?.setView($('#tab-proxy-traffic')?.dataset.moduleView || 'pool');
  window.ProxyTraffic?.setVisible(tab === 'proxy-traffic');
  window.ConfigPage?.setVisible(tab === 'config');
  if (tab === 'config') ensureViewLoaded('config', loadConfig, 30000);
  if (tab === 'extract-workbench' && !window.ExtractWorkbenchPage) ensureViewLoaded('extract-workbench', loadExtractWorkbench, 0);
  if (tab === 'extract-stats' && !window.ExtractStatsPage) ensureViewLoaded('extract-stats', loadExtractStats, 0);
  if (historyMode === 'push') recordNavigationHistory();
  else updateNavigationBackButton();
}
const _PREFETCHED_ASSET_URLS = new Set();
function _injectPreloadLink(url, rel, asType = '') {
  if (!url || _PREFETCHED_ASSET_URLS.has(url) || !document.head) return;
  _PREFETCHED_ASSET_URLS.add(url);
  const link = document.createElement('link');
  link.rel = rel;
  if (asType) link.as = asType;
  link.href = url;
  document.head.appendChild(link);
}
function prefetchTabAssets(tabName) {
  if (!tabName) return;
  const contentTab = tabName === 'tasks' ? 'accounts' : tabName;
  const panel = document.getElementById(`tab-${contentTab}`);
  if (!panel) return;
  const selector = tabName === 'tasks'
    ? '[data-module-url*="task-center"], [data-style-url]'
    : tabName === 'accounts'
      ? '[data-module-url*="accounts"], [data-style-url]'
      : '[data-module-url], [data-style-url]';
  panel.querySelectorAll(selector).forEach((node) => {
    const moduleUrl = node.dataset?.moduleUrl;
    const styleUrl = node.dataset?.styleUrl;
    if (moduleUrl) _injectPreloadLink(moduleUrl, 'modulepreload');
    if (styleUrl) _injectPreloadLink(styleUrl, 'preload', 'style');
  });
}
function _scheduleIdleModulePrefetch() {
  const queue = ['register', 'accounts', 'tasks', 'outlook', 'codex'];
  const run = () => queue.forEach((tab) => prefetchTabAssets(tab));
  if (typeof window.requestIdleCallback === 'function') {
    window.requestIdleCallback(run, { timeout: 2500 });
  } else {
    window.setTimeout(run, 1500);
  }
}
$$('.sidebar-nav button[data-tab]').forEach((b) => {
  b.addEventListener('pointerenter', () => prefetchTabAssets(b.dataset.tab), { passive: true });
  b.addEventListener('click', (event) => {
    if (event.detail > 0) b.blur();
    activateTab(b.dataset.tab);
  });
});
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', _scheduleIdleModulePrefetch, { once: true });
} else {
  _scheduleIdleModulePrefetch();
}

const MODULE_VIEW_META = {
  register: {
    launch: '配置邮箱来源、批次数量与并发线程',
    tasks: '查看自动化注册任务队列与验证码状态',
  },
  accounts: {
    active: '查询、筛选和批量维护活跃账号',
    plus: '查看当前套餐为 Plus 的未归档账号',
    team: '查看已归属本地 Team 工作区的未归档账号及其角色',
    archived: '集中查看和恢复已归档账号',
    sales: '管理待售账号、店铺库存与销售记录',
  },
  codex: {
    active: '查询、导出和批量维护未归档的 Codex 授权凭证',
    archived: '集中查看和恢复已归档的 Codex 授权凭证',
  },
  outlook: {
    overview: '查看邮箱供给、使用情况与 Email Butler 租约',
    list: '查询、导入和批量维护邮箱资源',
    derivations: '查看母邮箱派生的历史子邮箱与绑定记录',
  },
  'proxy-traffic': {
    pool: '查看独立代理池库存、容量和线路状态',
    records: '查看当前租约、线路历史和请求流量',
  },
};
function setModuleView(module, view, persist=true, historyMode='push') {
  const tab = document.getElementById(`tab-${module}`);
  if (!tab || MODULE_VIEW_META[module]?.[view] === undefined) return;
  if (tab.dataset.moduleView !== view) closePageDialogsForNavigation();
  tab.dataset.moduleView = view;
  if (typeof updateModalScrollLock === 'function') updateModalScrollLock();
  if (persist) localStorage.setItem(`gpt_console_module_view_${module}`, view);
  document.querySelectorAll(`[data-module-subnav="${module}"] [data-view]`).forEach(btn => {
    btn.classList.toggle('is-active', btn.dataset.view === view);
  });
  if ($('#topbarDescription')) $('#topbarDescription').textContent = MODULE_VIEW_META[module][view];
  if (module === 'accounts' && view === 'tasks') ensureViewLoaded('account-tasks', loadAccountTasks);
  else if (module === 'accounts' && view !== 'sales') {
    SHOW_ARCHIVED_ACCOUNTS = view === 'archived';
    if (typeof window.AccountsPage?.setAccountView === 'function') window.AccountsPage.setAccountView(view);
    else if (typeof applyAccountsArchivedFilter === 'function') applyAccountsArchivedFilter(view === 'archived');
  }
  if (module === 'accounts') {
    const salesVisible = ACTIVE_TAB === 'accounts' && view === 'sales';
    $('#salesPanel')?.classList.toggle('hidden', !salesVisible);
    $('#accountsPanelV2')?.classList.toggle('hidden', view === 'sales');
    window.SalesPage?.setVisible(salesVisible);
    window.AccountsPage?.setVisible(ACTIVE_TAB === 'accounts' && view !== 'tasks' && view !== 'sales');
  }
  if (module === 'register') {
    window.RegistrationPage?.setView(view === 'tasks' ? 'tasks' : 'launch');
    if (!window.RegistrationPage) refreshJobs({coalesce: true});
  }
  if (module === 'codex') {
    window.CodexCredentials?.setArchived(view === 'archived');
    window.CodexCredentials?.setVisible(ACTIVE_TAB === 'codex');
  }
  if (module === 'outlook') {
    window.EmailPage?.setView(view);
    window.EmailPage?.setVisible(ACTIVE_TAB === 'outlook');
  }
  if (module === 'proxy-traffic') {
    window.ProxyTraffic?.setView(view);
    window.ProxyTraffic?.setVisible(ACTIVE_TAB === 'proxy-traffic');
  }
  closeMobileSidebar();
  if (historyMode === 'push') recordNavigationHistory();
  else updateNavigationBackButton();
}
$$('[data-module-subnav]').forEach(nav => nav.addEventListener('click', event => {
  const btn = event.target.closest('[data-view]');
  if (!btn) return;
  if (event.detail > 0) btn.blur();
  const module = nav.dataset.moduleSubnav;
  const tab = document.getElementById(`tab-${module}`);
  if (tab?.classList.contains('hidden')) {
    // Apply the requested view before activating the tab. Otherwise
    // activation loads the old view and setModuleView immediately loads the
    // new view again, producing a visible waterfall on submenu clicks.
    tab.dataset.moduleView = btn.dataset.view;
    if (module === 'accounts' && btn.dataset.view !== 'sales') {
      SHOW_ARCHIVED_ACCOUNTS = btn.dataset.view === 'archived';
      window.AccountsPage?.setAccountView?.(btn.dataset.view);
    }
    if (module === 'register') localStorage.setItem('gpt_console_module_view_register', btn.dataset.view);
    if (module === 'accounts') localStorage.setItem('gpt_console_module_view_accounts', btn.dataset.view);
    if (module === 'codex') localStorage.setItem('gpt_console_module_view_codex', btn.dataset.view);
    if (module === 'outlook') localStorage.setItem('gpt_console_module_view_outlook', btn.dataset.view);
    if (module === 'proxy-traffic') localStorage.setItem('gpt_console_module_view_proxy-traffic', btn.dataset.view);
    nav.querySelectorAll('[data-view]').forEach(item => item.classList.toggle('is-active', item === btn));
    activateTab(module);
    return;
  }
  setModuleView(module, btn.dataset.view);
}));
function restoreModuleViewState() {
  Object.entries(MODULE_VIEW_META).forEach(([module, views]) => {
    const saved = localStorage.getItem(`gpt_console_module_view_${module}`);
    if (!saved || !views[saved]) return;
    const tab = document.getElementById(`tab-${module}`);
    if (!tab) return;
    tab.dataset.moduleView = saved;
    document.querySelectorAll(`[data-module-subnav="${module}"] [data-view]`).forEach(btn => {
      btn.classList.toggle('is-active', btn.dataset.view === saved);
    });
    if (module === 'accounts' && saved !== 'sales') {
      SHOW_ARCHIVED_ACCOUNTS = saved === 'archived';
      window.AccountsPage?.setAccountView?.(saved);
    }
    if (module === 'codex') window.CodexCredentials?.setArchived(saved === 'archived');
  });
}
