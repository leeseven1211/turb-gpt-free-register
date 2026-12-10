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
  ...Object.fromEntries(Object.values(window.AccountFilterMetadata.fields).map(field => [field.group, field.labels])),
  status: {
    queued:'排队中', pending:'排队中', running:'运行中', waiting:'等待中', stopping:'停止中', cancelling:'停止中', settling:'收尾中',
    failed:'失败', partial_success:'部分成功', password_confirmation_pending:'失败', success:'成功', stopped:'已停止', cancelled:'已取消', interrupted:'执行中断',
    deactivated:'已停用', unsupported:'不支持', attention_required:'失败', request_unknown:'失败', manual_reconcile:'失败',
    available:'可用', used:'已使用', pending_sync:'导入处理中', tombstone:'本地已删除', replaced:'换绑后邮箱', disabled:'停用', exported:'已导出', unexported:'未导出', archived:'已归档',
  },
  token: {has:'有 Token', none:'无 Token'},
  task_type: {
    registration:'注册', registration_resume:'继续邮箱验证', twofa_retry:'2FA 配置补跑',
    account_setup_retry:'账号配置补跑', password_setup:'补密码', twofa_setup:'补 2FA', account_completion:'补全账号',
    email_change:'换绑邮箱', password_change:'修改密码', twofa_change:'修改 2FA',
    codex_retry:'Codex 补跑', codex_token_refresh:'Codex Token 刷新', sub2api_sync:'sub2api 凭据同步',
    live_check:'查活', token_refresh:'AT 刷新', plan_check:'查套餐', deactivation_mail:'查封号邮件',
    c2a_scan:'C2A 异常巡检', c2a_session_reimport:'C2A 定向同步',
    sub2api_scan:'Sub2API 异常巡检', sub2api_manual_upload:'Sub2API 手动上传',
    bulk_mutation:'批量账号变更', bulk_terminate:'批量任务终止', task_terminate_bulk:'批量终止任务',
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
    mailbox_scan:'扫描邮件', login_mfa:'TOTP 验证', complete:'完成', interrupted:'执行中断', event:'事件',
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

// ---------- 分页状态 ----------
const PAGERS = {
  jobs:     { page: 1, size: 20 },
  accounts: { page: 1, size: 10 },
};
const PAGER_LAYOUTS = new WeakMap();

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

// ---------- 统一列表表头筛选 ----------
const COLUMN_FILTER_RESET_IDS = {
  jobs: 'btnResetJobFiltersV2',
  accounts: 'btnResetAccountFiltersV2',
};

initColumnFilters();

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
let CAPABILITIES = {features:{}, email_sources:{}};
const FEATURE_SELECTORS = {
  register: '#btnStartV2,#btnStart',
  live_check: '#btnCheckSelectedLiveTopV2,#btnCheckSelectedLiveV2,#btnCheckSelectedLiveTop,#btnCheckSelectedLive,[data-account-live-check]',
  token_refresh: '#btnRefreshSelectedTokenV2,#btnRefreshSelectedTokenTopV2,#btnRefreshSelectedTokenTop,#btnRefreshSelectedToken,[data-account-token-refresh]',
  password_setup: '#btnAddPasswordSelectedAccountsV2,#btnChangePasswordSelectedAccountsV2,[data-account-action="password"],[data-account-action="password_change"]',
  twofa_change: '#btnChangeTwofaSelectedAccountsV2,[data-account-action="twofa_change"]',
  account_setup: '#btnSetupSelectedAccountsV2,[data-account-setup]',
  plan_check: '#btnCheckSelectedPlansV2,#btnCheckSelectedPlans,[data-plan-check]',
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
document.addEventListener('click', (event) => {
  const blocked = event.target.closest('button.feature-unavailable');
  if (!blocked) return;
  event.preventDefault(); event.stopImmediatePropagation();
  const item = (CAPABILITIES.features || {})[blocked.dataset.feature] || {};
  showToast(item.reason || '功能缺少必要配置');
}, true);
new MutationObserver(() => applyFeatureGates()).observe(document.body, {childList:true, subtree:true});

// ---------- Tab 切换与浏览器历史 ----------
const TAB_META = {
  overview: { title: '平台总览', description: '账号、邮箱、任务和网络资源运行状态' },
  register: { title: '注册中心', description: '发起批次并追踪自动化注册流程' },
  bulk: { title: '批量任务', description: '按筛选范围创建、暂停和追踪批量账号操作' },
  teams: { title: 'Team 管理', description: '管理工作区成员、批量拉人与席位边界' },
  tasks: { title: '任务中心', description: '统一查看注册、恢复、Codex 补跑和账号操作的任务链路' },
  accounts: { title: '账号资产', description: '查询、筛选和批量维护已注册账号' },
  codex: { title: 'Codex 授权', description: '管理 OAuth 凭证、归档与导出状态' },
  outlook: { title: '邮箱资源池', description: '统一维护注册邮箱素材及可用状态' },
  'proxy-traffic': { title: '代理与流量', description: '查看持久化线路租约、线路历史和请求流量' },
  config: { title: '运行配置', description: '调整安全的运行参数与服务集成' },
};
const NAV_ALLOWED_TABS = ['overview','register','bulk','teams','tasks','accounts','codex','outlook','proxy-traffic','config'];
const NAV_HISTORY_KEY = 'gptConsoleNav';
let ACTIVE_TAB = 'overview';
let navigationHistoryBound = false;

containVerticalScroll(document.querySelector('.sidebar-nav'));
containVerticalScroll(document.querySelector('#configNavV2'));
$('#mobileNavToggle')?.addEventListener('click', toggleMobileSidebar);
$('#sidebarScrim')?.addEventListener('click', closeMobileSidebar);
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMobileSidebar(); });
updateTopbarClock();
setInterval(updateTopbarClock, 30000);

const _PREFETCHED_ASSET_URLS = new Set();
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
    list: '查询、导入和批量维护邮箱资源',
  },
  'proxy-traffic': {
    pool: '查看独立代理池库存、容量和线路状态',
    records: '查看当前租约、线路历史和请求流量',
  },
};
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
