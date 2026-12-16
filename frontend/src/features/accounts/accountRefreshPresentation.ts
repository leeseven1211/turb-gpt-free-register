/** 刷新确认与账号菜单共用当前驱动说明，不读取已退役的协议版本。 */
export interface RefreshConfigField {
  key?: unknown;
  value?: unknown;
}

export interface AccountAtRefreshSettings {
  driver: 'browser_roxy' | 'protocol' | 'rust';
  debugEnabled: boolean;
  label: string;
  description: string;
  debugDescription: string;
  title: string;
}

export function accountRefreshPresentation(
  fields: readonly RefreshConfigField[] = [],
): AccountAtRefreshSettings {
  const items = Array.isArray(fields) ? fields : [];
  const driverField = items.find((item) => item?.key === 'ACCOUNT_AT_REFRESH_DRIVER');
  const selected = String(driverField?.value ?? 'protocol')
    .trim()
    .toLowerCase();
  const driver =
    selected === 'browser_roxy'
      ? 'browser_roxy'
      : ['rust', 'sentinel_rs', 'sentinel-rs'].includes(selected)
        ? 'rust'
        : 'protocol';
  const debugValue = items.find((item) => item?.key === 'ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED')?.value;
  const debugEnabled =
    debugValue === true ||
    String(debugValue ?? '')
      .trim()
      .toLowerCase() === 'true';
  const label = driverField
    ? driver === 'browser_roxy'
      ? 'Roxy 指纹浏览器'
      : driver === 'rust'
        ? 'Rust sentinel-rs'
        : '协议刷新'
    : '已保存的刷新驱动';
  const description = !driverField
    ? '使用已保存的刷新驱动完成账号认证，核对账号身份并保存最新 accessToken。'
    : driver === 'browser_roxy'
      ? `使用${label}重新登录，按实际挑战完成密码、2FA 或邮箱验证，并保存最新 accessToken。`
      : `使用${label}先复用该账号有效的登录会话；会话失效或尚未保存时，按实际挑战完成密码、2FA 或邮箱验证，核对账号身份并保存最新 accessToken。`;
  const debugDescription = debugEnabled
    ? 'Roxy 刷新调试已开启：实际使用 Roxy 时将显示浏览器并全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。'
    : '';
  return {
    driver,
    debugEnabled,
    label,
    description,
    debugDescription,
    title: description + (debugEnabled ? ' Roxy 调试已开启，失败保留窗口。' : ''),
  };
}
