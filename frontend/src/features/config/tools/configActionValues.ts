export function record(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}
export function text(value: unknown, fallback = ''): string {
  return typeof value === 'string' || typeof value === 'number' ? String(value).slice(0, 1000) : fallback;
}
export function credential(value: unknown): string {
  return typeof value === 'string' ? value.trim() : '';
}
export function list(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}
export function count(value: unknown): boolean {
  return Number.isSafeInteger(value) && Number(value) >= 0;
}
export function invalid(): never {
  throw { code: 'invalid_response' };
}
export function liandongBrowserError(error: unknown): string {
  const code = text(record(error).code || record(error).error_code).toLowerCase();
  const messages: Record<string, string> = {
    sales_browser_unsupported: '当前部署无法读取本机 Chrome，请手动填写商户 Token。',
    sales_browser_unavailable: '无法连接 Chrome，请先打开本机 Chrome 并登录链动小铺后重试。',
    sales_browser_permission_denied:
      'Chrome 自动化权限不足，请在 Chrome「开发者」菜单勾选「允许 Apple Events 中的 JavaScript」，并允许系统自动化访问后重试。',
    sales_browser_timeout: '从 Chrome 获取超时，请检查链动小铺页面后重试。',
    sales_browser_tab_missing: '未找到链动小铺页面，请在 Chrome 打开并登录后重试。',
    sales_browser_token_missing: '未找到链动小铺登录凭证，请在 Chrome 重新登录链动小铺后重试。',
    sales_browser_response_invalid: 'Chrome 返回的凭证或商户信息无效，请刷新链动小铺页面后重试。',
    sales_browser_multiple_accounts:
      '关联了多个站点或商户，请检查店铺 Token 环境变量及 Chrome 中的登录页面。',
    shop_auth_invalid: '链动小铺登录凭证无效或已过期，请在 Chrome 重新登录后重试。',
    shop_identity_mismatch: '链动小铺商户身份不一致，请检查 Chrome 中登录的商户后重试。',
    shop_network_error: '链动小铺商户身份校验遇到网络连接异常，请检查网络后重试。',
    shop_timeout: '链动小铺商户身份校验超时，请稍后重试。',
    shop_http_error: '链动小铺服务暂时无法完成商户身份校验，请稍后重试。',
    shop_response_invalid: '链动小铺商户身份响应无效，请稍后重试。',
    shop_url_invalid: '链动小铺店铺地址无效，请检查店铺地址后重试。',
    shop_protocol_error: '链动小铺商户身份响应的业务码无法识别，请检查店铺接口后重试。',
    invalid_response: 'Chrome 返回的凭证或商户信息无效，请刷新链动小铺页面后重试。',
  };
  return messages[code] || '从浏览器获取失败，请检查 Chrome 登录状态后重试。';
}
