import { describe, expect, it } from 'vitest';
import { accountRefreshPresentation } from './accountRefreshPresentation';
import { accountAtRefreshUiSettings } from './accountFilterLabels';
import { tokenRefreshSettings } from './queuedActionSupport';

describe('统一协议刷新驱动说明', () => {
  it.each(['v1', 'v2', 'v3', 'unknown'])('遗留版本 %s 不改变当前协议驱动与复用说明', (version) => {
    const fields = [
      { key: 'ACCOUNT_AT_REFRESH_DRIVER', value: 'protocol' },
      { key: 'OPENAI_PROTOCOL_VERSION', value: version },
    ];
    const menu = accountAtRefreshUiSettings(fields);
    const confirmation = tokenRefreshSettings(fields);
    expect(menu.driver).toBe('protocol');
    expect(menu.label).toBe('协议刷新');
    expect(menu.description).toContain('先复用该账号有效的登录会话');
    expect(menu.description).toBe(confirmation.description);
    expect(menu.description).not.toMatch(/v[123]/);
  });

  it.each(['rust', 'sentinel_rs', 'sentinel-rs'])('Rust 别名 %s 在菜单和确认中显示相同驱动', (value) => {
    const fields = [{ key: 'ACCOUNT_AT_REFRESH_DRIVER', value }];
    const settings = accountRefreshPresentation(fields);
    expect(settings.driver).toBe('rust');
    expect(settings.label).toBe('Rust sentinel-rs');
    expect(settings.description).toContain('先复用该账号有效的登录会话');
    expect(accountAtRefreshUiSettings(fields).description).toBe(tokenRefreshSettings(fields).description);
  });

  it('Roxy 描述重新登录并沿用调试说明', () => {
    const settings = accountRefreshPresentation([
      { key: 'ACCOUNT_AT_REFRESH_DRIVER', value: 'browser_roxy' },
      { key: 'ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED', value: 'true' },
    ]);
    expect(settings.driver).toBe('browser_roxy');
    expect(settings.description).toContain('Roxy 指纹浏览器重新登录');
    expect(settings.description).not.toContain('先复用');
    expect(settings.debugDescription).toContain('HAR');
  });

  it('没有可读取的驱动配置时使用中性说明', () => {
    const settings = accountRefreshPresentation([]);
    expect(settings.label).toBe('已保存的刷新驱动');
    expect(settings.description).toContain('完成账号认证');
    expect(settings.description).not.toContain('先复用');
    expect(tokenRefreshSettings(null).description).toBe(settings.description);
  });
});
