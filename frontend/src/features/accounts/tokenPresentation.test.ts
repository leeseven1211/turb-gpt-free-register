import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import { accountRow } from '../../../tests/support/accounts/uiTestSupport';
import AccountTableCell from './AccountTableCell.vue';
import { accountHealthDisplay, tokenDisplayState } from './accountStatusPresentation';
import { createAccountPresentation, type AccountHtmlCellKey } from './presentation';

function renderCellHtml(key: AccountHtmlCellKey, fields: Record<string, unknown>) {
  const presentation = createAccountPresentation();
  const cell = presentation.cell(key, accountRow(7, fields));
  const wrapper = mount(AccountTableCell, { props: { cell, stale: false } });
  const html = wrapper.html();
  wrapper.unmount();
  return html;
}

describe('当前凭据状态的展示', () => {
  it.each([
    ['none', 'missing', '无 Token'],
    ['unverified', 'unverified', '待验证'],
    ['has', 'normal', '正常'],
    ['expired', 'expired', '过期'],
    ['invalid_401', 'invalid', '失效 · 401'],
    ['invalid_403', 'invalid', '失效 · 403'],
    ['invalid_other', 'invalid', '失效 · 未知'],
  ])('按服务端 %s 呈现，不从历史查活或到期字段覆盖', (token_state, key, label) => {
    const result = tokenDisplayState({
      has_access_token: true,
      token_state,
      token_expired: true,
      token_expires_at: '2000-01-01T00:00:00Z',
      live_check_status: 'failed',
      live_check_http_status: 403,
      live_check_error: 'old_credential_failure',
    });
    expect(result.key).toBe(key);
    expect(result.label).toBe(label);
    expect(result.title).not.toContain('old_credential_failure');
  });

  it('缺少或未知新状态时保守待验证，无凭据时仍显示无 Token', () => {
    expect(tokenDisplayState({ has_access_token: true, live_check_status: 'live' }).label).toBe('待验证');
    expect(tokenDisplayState({ has_access_token: true, token_state: 'future_state' }).label).toBe('待验证');
    expect(tokenDisplayState({ has_access_token: false }).label).toBe('无 Token');
    expect(tokenDisplayState({ has_access_token: false, token_state: 'has' }).label).toBe('正常');
  });

  it('失效原因和HTTP只使用当前凭据的核验证据', () => {
    const cell = renderCellHtml('token', {
      has_access_token: true,
      token_state: 'invalid_401',
      token_verification_http_status: 401,
      token_verification_cause_code: 'token_revoked',
      live_check_status: 'failed',
      live_check_http_status: 403,
      live_check_error: 'historical_403',
    });
    expect(cell).toContain('HTTP 401');
    expect(cell).toContain('token_revoked');
    expect(cell).not.toContain('403');
    expect(cell).not.toContain('historical_403');
    expect(cell).toContain('data-account-copy-secret="access_token"');
  });

  it('账号健康以当前凭据为准，历史失败不会覆盖已验证凭据', () => {
    const row = {
      has_access_token: true,
      token_state: 'has',
      token_verification_checked_at: '2026-11-15T10:20:00Z',
      live_check_status: 'failed',
      live_check_http_status: 401,
      live_check_error: 'historical_401',
    };
    expect(accountHealthDisplay(row).label).toBe('Token 有效');
    expect(accountHealthDisplay(row).style).toBe('ok');
    expect(renderCellHtml('account_status', row)).not.toContain('historical_401');
    expect(accountHealthDisplay({ ...row, token_state: 'unverified', live_check_status: 'live' }).label).toBe(
      '待验证',
    );
    expect(accountHealthDisplay({ ...row, token_state: 'expired', live_check_status: 'live' }).label).toBe(
      'Token 过期',
    );
    expect(accountHealthDisplay({ ...row, account_status: 'deactivated' }).label).toBe('已废号');
  });
});
