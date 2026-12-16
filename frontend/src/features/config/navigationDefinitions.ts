/** 菜单、别名与字段分组定义；保持旧导航映射和声明顺序。 */
export const menus: Record<string, string[]> = {
  注册与账号: ['注册主链路', '账号补全', '注册与账号', '查活', '刷新 AT', '补密码', '补 2FA', '邮箱换绑'],
  代理与网络: ['代理与网络'],
  邮箱与验证码: ['邮箱 / OTP', '接码平台'],
  浏览器: ['RoxyBrowser', '浏览器画像', '人工节奏'],
  服务集成: ['Codex 授权路由', 'CPA', 'Sub2API', 'C2A', '链动小铺'],
  系统与维护: ['并发控制', '通用配置', 'WebUI 授权', '定时任务', '任务历史保留', '注册调试'],
};

export const aliases: Record<string, string> = {
  注册设置: '注册主链路',
  账号设置: '账号补全',
  注册与账号: '注册主链路',
  执行方式: '注册主链路',
  '邮箱 / OTP': '邮箱 / OTP',
  接码平台: '接码平台',
  邮箱: '邮箱 / OTP',
  浏览器设置: 'RoxyBrowser',
  Codex: 'Codex 授权路由',
  'Codex 授权': 'Codex 授权路由',
  sub2api: 'Sub2API',
  cpa: 'CPA',
  任务中心: '任务历史保留',
  系统设置: '通用配置',
  网站配置: 'WebUI 授权',
};

export const plans: string[] = [
  'ACCOUNT_PLAN_CHECK_DRIVER',
  'PLAN_CHECK_AUTO_REFRESH_AT_ENABLED',
  'PLAN_CHECK_PAYMENT_METHODS_ENABLED',
  'PLAN_CHECK_COUNTRIES',
  'PLAN_CHECK_COUNTRY_WAIT_TIMEOUT',
  'PLAN_CHECK_TIMEOUT',
  'PLAN_CHECK_MAX_ATTEMPTS',
  'PLAN_CHECK_RETRY_DELAY',
  'PLAN_CHECK_REGISTRATION_RECHECK_DELAY',
  'PLAN_CHECK_MIN_INTERVAL',
  'PLAN_CHECK_JITTER',
];

export const actions: Record<string, [string, string[]][]> = {
  查活: [['查活策略', ['ACCOUNT_LIVE_CHECK_DRIVER', 'ACCOUNT_LIVE_CHECK_BROWSER_ENABLED']]],
  '刷新 AT': [
    [
      '刷新 AT 策略',
      [
        'ACCOUNT_AT_REFRESH_DRIVER',
        'SENTINEL_RS_REFRESH_BIN',
        'ACCOUNT_AT_REFRESH_COUNTRY',
        'OPENAI_PROTOCOL_VERSION',
        'ACCOUNT_AT_REFRESH_NETWORK_RETRIES',
        'ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS',
        'LIVE_CHECK_ROXY_FALLBACK_ENABLED',
        'ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED',
      ],
    ],
    ['协议认证策略', ['ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK', 'ACCOUNT_AUTH_PROFILE_MODE']],
  ],
  补密码: [
    [
      '密码补全策略',
      [
        'ACCOUNT_PASSWORD_DRIVER',
        'ACCOUNT_PASSWORD_RESET_ENABLED',
        'ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET',
      ],
    ],
  ],
  '补 2FA': [
    [
      '2FA 补全策略',
      ['ACCOUNT_2FA_DRIVER', 'ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED', 'ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED'],
    ],
    ['2FA 重认证参数', ['TWOFA_REAUTH_MAX_ATTEMPTS', 'TWOFA_REAUTH_RETRY_DELAY']],
  ],
  邮箱换绑: [
    ['邮箱换绑策略', ['ACCOUNT_EMAIL_CHANGE_ENABLED', 'ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS']],
  ],
};

export const menuStorageKey = 'gpt_console_config_group';

export const proxyPrefixes: Record<string, string> = { '1024proxy': 'PROXY_1024_', '711proxy': 'PROXY_711_' };

export const subsectionOrder: Record<string, string[]> = {
  '邮箱 / OTP': ['通用邮箱 / OTP', 'iCloud 隐藏邮箱', 'Email Butler', 'Remail', '其他邮箱配置'],
  接码平台: ['通用接码', 'GrizzlySMS', 'H 接码', 'L 接码', '其他接码配置'],
  代理与网络: ['任务用池', '代理来源', '库存策略', '高级兼容'],
  CPA: ['连接', '凭证确认'],
  Sub2API: ['连接', '上传目标', '自动同步', '巡检范围'],
};

export const sectionKeys: Record<string, [string, string[]][]> = {
  ...actions,
  C2A: [['连接', ['C2A_API_BASE', 'C2A_API_KEY', 'C2A_API_TIMEOUT']]],
  CPA: [
    ['连接', ['CPA_MANAGEMENT_URL', 'CPA_MANAGEMENT_KEY', 'CPA_REQUEST_TIMEOUT']],
    ['凭证确认', ['CPA_CREDENTIAL_CONFIRM_TIMEOUT', 'CPA_SAVE_CALLBACK_RECEIPT']],
  ],
  Sub2API: [
    ['连接', ['SUB2API_API_BASE', 'SUB2API_API_KEY', 'SUB2API_API_TIMEOUT']],
    [
      '上传目标',
      [
        'SUB2API_UPLOAD_GROUP_IDS',
        'SUB2API_UPLOAD_PROXY_ID',
        'SUB2API_UPLOAD_CONCURRENCY',
        'SUB2API_UPLOAD_PRIORITY',
        'SUB2API_UPLOAD_LOAD_FACTOR',
        'SUB2API_UPLOAD_MODELS',
      ],
    ],
    ['自动同步', ['CODEX_OAUTH_AUTO_UPLOAD_SUB2API', 'CODEX_TOKEN_AUTO_SYNC_SUB2API']],
    ['巡检范围', ['SUB2API_MONITOR_GROUP_IDS']],
  ],
  注册主链路: [
    [
      '注册基础流程',
      [
        'REGISTRATION_DRIVER',
        'REGISTRATION_COUNTRY',
        'REGISTRATION_AUTH_MODE',
        'REGISTER_NAME',
        'REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS',
      ],
    ],
    [
      '注册后能力',
      [
        'REGISTRATION_PLAN_CHECK_ENABLED',
        'ENABLE_2FA',
        'TWOFA_DRIVER',
        'ENABLE_CODEX_AUTO',
        'CODEX_OAUTH_DRIVER',
        'ENABLE_FLOW_TRIGGER',
      ],
    ],
  ],
  账号补全: [
    [
      '补全项目',
      [
        'ACCOUNT_COMPLETION_PASSWORD_ENABLED',
        'ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED',
        'ACCOUNT_COMPLETION_2FA_ENABLED',
        'ACCOUNT_COMPLETION_CODEX_ENABLED',
        'ACCOUNT_COMPLETION_REFRESH_AT_ENABLED',
      ],
    ],
    [
      '账号处理策略',
      [
        'ACCOUNT_AUTH_V2_ENABLED',
        'ACCOUNT_AUTH_RAW_CONTEXT_ENABLED',
        'ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS',
        'ACCOUNT_CODEX_DRIVER',
      ],
    ],
  ],
  注册调试: [
    [
      '失败诊断',
      [
        'REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED',
        'REGISTRATION_FAILURE_DIAGNOSTICS_RESOURCE_LIMIT',
        'REGISTRATION_FAILURE_DIAGNOSTICS_TEXT_MAX_KB',
      ],
    ],
    ['失败现场运行', ['REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS', 'REGISTRATION_DEBUG_MAX_HELD_SESSIONS']],
    [
      '抓包存储与清理',
      [
        'REGISTRATION_DEBUG_BODY_MAX_KB',
        'REGISTRATION_DEBUG_BODY_BUDGET_MB',
        'REGISTRATION_DEBUG_GLOBAL_BUDGET_MB',
        'REGISTRATION_DEBUG_RETENTION_DAYS',
        'REGISTRATION_DEBUG_QUEUE_SIZE',
      ],
    ],
  ],
};

export interface Destination {
  menu: string;
  domain: string;
  section: string;
}
