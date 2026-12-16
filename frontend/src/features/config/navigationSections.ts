/** 按配置键投影分类名称与说明，不读取或写入配置值。 */
const PROXY_PROVIDER_CONFIG_V2 = {
  '1024proxy': { prefix: 'PROXY_1024_' },
  '711proxy': { prefix: 'PROXY_711_' },
};

export function emailConfigSectionForKey(key: string): string[] {
  if (
    [
      'USE_EMAIL_SERVICE',
      'REGISTER_EMAIL',
      'OTP_MAX_WAIT',
      'OTP_RESEND_COUNT',
      'OTP_POLL_INTERVAL',
      'EMAIL_SOURCE',
    ].includes(key)
  ) {
    return ['通用邮箱 / OTP', '邮箱来源选择、OTP 等待参数、手动邮箱等通用设置'];
  }
  if (key.startsWith('EMAIL_BUTLER_')) return ['Email Butler', '已导入邮箱的租约连接与取码权限'];
  if (key.startsWith('REMAIL_'))
    return ['Remail', '历史 Remail 原订单收码连接；新邮箱请在邮箱服务中准备后导入'];
  if (key.startsWith('ICLOUD_HME_'))
    return ['iCloud 隐藏邮箱', '已导入与历史隐藏邮箱的固定收件连接；邮箱管理在邮箱服务完成'];
  return ['其他邮箱配置', ''];
}

export function proxyConfigSectionForKey(key: string): string[] {
  if (['REGISTRATION_PROXY_RETRIES', 'REGISTRATION_PROXY_RETRY_DELAY'].includes(key)) {
    return ['注册主链路', '注册任务重试参数已归入注册主链路；线路本身由统一代理池按国家需求领取。'];
  }
  if (['ACCOUNT_ACTION_PROXY_RETRIES', 'ACCOUNT_ACTION_PROXY_RETRY_DELAY'].includes(key)) {
    return ['账号补全', '账号动作重试参数已归入账号补全；新任务不在这里选择代理供应商。'];
  }
  if (
    [
      'PROXY_1024_REGION',
      'PROXY_1024_ROTATE_SESSION_TIME',
      'PROXY_1024_VALIDATE',
      'PROXY_1024_MAX_ATTEMPTS',
    ].includes(key)
  ) {
    return ['高级兼容', '1024Proxy 的历史区域值仅用于读取旧配置；新任务按各自业务国家向代理池申请。'];
  }
  if (['PROXY_POOL_SOURCE', 'PROXY_POOL_DEFAULT_COUNTRY', 'PROXY_POOL'].includes(key)) {
    return ['代理来源', '统一代理池的当前供给来源与默认国家。业务任务只提出国家和用途需求。'];
  }
  if (key === 'PROXY_POOL_WAIT_TIMEOUT') {
    return ['库存策略', '库存不足时持续等待或按配置时限等待，不在业务线程直接调用供应商。'];
  }
  if (['PLAN_CHECK_PROXY_ALLOW_REUSE', 'PLAN_CHECK_PROXY_REUSE_LIMIT'].includes(key)) {
    return ['库存策略', '仅套餐查询用途允许按策略复用已检测出口，其他认证链路仍保持租约隔离。'];
  }
  if (key.startsWith('PROXY_POOL_')) {
    return ['库存策略', '统一代理池的容量、预热、领取和回收策略。'];
  }
  const legacyProxyKeys = new Set([
    'REGISTRATION_PROXY_MODE',
    'ACCOUNT_PASSWORD_PROXY_MODE',
    'ACCOUNT_2FA_PROXY_MODE',
    'ACCOUNT_PLAN_CHECK_PROXY_MODE',
    'ACCOUNT_LIVE_CHECK_PROXY_MODE',
    'ACCOUNT_REFRESH_AT_PROXY_MODE',
    'ACCOUNT_CODEX_PROXY_MODE',
    'ACCOUNT_EMAIL_CHANGE_PROXY_MODE',
    'PLAN_CHECK_PROXY_MODE',
    'PLAN_CHECK_PROXY',
    'REGISTRATION_PROXY_PROVIDER',
    'REGISTRATION_PROXY_REGION',
    'ACCOUNT_PLAN_CHECK_PROVIDER',
    'ACCOUNT_PLAN_CHECK_REGION',
  ]);
  if (legacyProxyKeys.has(key) || key.endsWith('_PROXY_MODE')) {
    return ['高级兼容', '旧版逐动作来源字段仅用于读取历史快照，不参与新任务的代理池选择。'];
  }
  if (
    [
      'ACCOUNT_PASSWORD_PROXY_MODE',
      'ACCOUNT_2FA_PROXY_MODE',
      'ACCOUNT_PLAN_CHECK_PROXY_MODE',
      'PLAN_CHECK_PROXY_ALLOW_REUSE',
      'PLAN_CHECK_PROXY_REUSE_LIMIT',
      'PLAN_CHECK_PAYMENT_METHODS_ENABLED',
      'PLAN_CHECK_COUNTRIES',
      'PLAN_CHECK_COUNTRY_WAIT_TIMEOUT',
      'ACCOUNT_LIVE_CHECK_PROXY_MODE',
      'ACCOUNT_REFRESH_AT_PROXY_MODE',
      'ACCOUNT_CODEX_PROXY_MODE',
      'ACCOUNT_EMAIL_CHANGE_PROXY_MODE',
      'PLAN_CHECK_TIMEOUT',
      'PLAN_CHECK_MAX_ATTEMPTS',
      'PLAN_CHECK_RETRY_DELAY',
      'PLAN_CHECK_REGISTRATION_RECHECK_DELAY',
      'PLAN_CHECK_MIN_INTERVAL',
      'PLAN_CHECK_JITTER',
    ].includes(key)
  ) {
    return [
      '高级兼容',
      '旧版逐动作来源字段仅用于读取历史快照；新任务按账号国家和业务用途从统一代理池领取线路。',
    ];
  }
  if (
    Object.values(PROXY_PROVIDER_CONFIG_V2).some((provider) => key.startsWith(provider.prefix)) ||
    key.startsWith('REGISTRATION_PROXY_')
  ) {
    return ['代理来源', '当前供应商的提取、检测和粘性参数；切换来源会保留各供应商配置。'];
  }
  return ['高级兼容', '历史代理配置保留供兼容读取；新任务统一向代理池申请线路。'];
}

export function smsConfigSectionForKey(key: string): string[] {
  if (
    [
      'CODEX_PHONE_ENABLED',
      'SMS_PROVIDER',
      'SMS_COUNTRY',
      'SMS_SERVICE',
      'SMS_MAX_PRICE',
      'SMS_AUTO_SELECT_COUNTRY',
      'SMS_AUTO_COUNTRY_MIN_RATIO',
      'SMS_MAX_RETRIES',
      'SMS_CODE_WAIT',
      'CODEX_PHONE_TOTAL_TIMEOUT',
    ].includes(key)
  ) {
    return [
      '通用接码',
      '手机接码关闭时，Codex OAuth 遇到手机验证会报错退出；接码配置只在开启且实际需要时检查。H 通道可复用 SMS_SERVICE/SMS_COUNTRY 作为 projectId/country',
    ];
  }
  if (key === 'SMS_API_KEY') return ['GrizzlySMS', 'GrizzlySMS 平台 API Key 配置'];
  if (key.startsWith('H_')) return ['H 接码', 'H_API.md 本地 H 取号服务配置；项目ID/国家留空时复用通用字段'];
  if (key.startsWith('L_')) return ['L 接码', '本地 L 取号服务配置，接口约定见 README'];
  return ['其他接码配置', ''];
}

export function cpaConfigSectionForKey(key: string): string[] {
  if (['CPA_MANAGEMENT_URL', 'CPA_MANAGEMENT_KEY', 'CPA_REQUEST_TIMEOUT'].includes(key)) {
    return ['连接', 'CPA 管理接口的地址、密钥和请求超时'];
  }
  return ['凭证确认', 'Callback 后等待 CPA 生成真实凭证，以及是否保存回执'];
}

export function sub2apiConfigSectionForKey(key: string): string[] {
  if (['SUB2API_API_BASE', 'SUB2API_API_KEY', 'SUB2API_API_TIMEOUT'].includes(key)) {
    return ['连接', 'Sub2API 管理接口的地址、密钥和请求超时'];
  }
  if (key.startsWith('SUB2API_UPLOAD_')) {
    return ['上传目标', '上传到 Sub2API 后的分组、代理、调度属性和模型映射'];
  }
  if (['CODEX_OAUTH_AUTO_UPLOAD_SUB2API', 'CODEX_TOKEN_AUTO_SYNC_SUB2API'].includes(key)) {
    return ['自动同步', '授权完成或 Token 刷新后，是否自动把凭证同步到 Sub2API'];
  }
  if (key === 'SUB2API_MONITOR_GROUP_IDS') {
    return ['巡检范围', '异常巡检只扫描这些分组；留空扫描全部账号'];
  }
  return ['连接', ''];
}
