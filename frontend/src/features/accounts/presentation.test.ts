import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import { accountHostSource } from '../../../tests/support/shared/legacyHostScriptsTestSupport';
import { runInNewContext } from 'node:vm';
import { runAccountScript } from '../../../tests/support/shared/legacyAccountScriptsTestSupport';
import { actionFromTarget, createAccountPresentation, type AccountCellModel } from './presentation';
import { accountRow } from '../../../tests/support/accounts/uiTestSupport';
import AccountRowMenu from './AccountRowMenu.vue';
import AccountTableCell from './AccountTableCell.vue';

function html(value: string | AccountCellModel) {
  const el = document.createElement('div');
  if (typeof value === 'string') {
    el.innerHTML = value;
  } else {
    const cell = mount(AccountTableCell, { props: { cell: value, stale: false } });
    el.appendChild(cell.element.cloneNode(true));
    cell.unmount();
  }
  return el;
}

describe('账号列表展示与行操作', () => {
  it('注册驱动名称跟随生成的筛选标签，兼容历史大小写和未知值', () => {
    const source = accountHostSource();
    const body = source.slice(
      source.indexOf('function accountRegistrationDriverLabel('),
      source.indexOf('function _accountEmailInvalidBadge('),
    );
    const sandbox = {
      window: {} as {
        AccountFilterMetadata: { fields: { registration_driver: { labels: Record<string, string> } } };
      },
      URLSearchParams,
    };
    runAccountScript('account-query.js', sandbox);
    sandbox.window.AccountFilterMetadata.fields.registration_driver.labels.future_driver = '新增历史驱动';
    const label = runInNewContext(`${body}\naccountRegistrationDriverLabel`, sandbox) as (
      value: unknown,
    ) => string;
    expect(label(' FUTURE_DRIVER ')).toBe('新增历史驱动');
    expect(label(' ClOaKbRoWsEr ')).toBe('CloakBrowser（历史）');
    expect(label(' unrecognized_driver ')).toBe('未记录');
    expect(label('constructor')).toBe('未记录');
    expect(label(null)).toBe('未记录');
  });
  it('实际菜单直接标记行操作和功能开关，拒绝内联处理器', () => {
    const attack = '"><button onclick="unexpected()">危险</button>';
    const view = createAccountPresentation();
    const menu = mount(AccountRowMenu, {
      props: { menu: view.menu(accountRow(7, { email: attack })), stale: false },
    });
    expect(menu.find('[onclick]').exists()).toBe(false);
    expect(menu.get('[data-account-task-history]').attributes('data-account-task-history')).toBe(attack);
    const live = menu.get('[data-account-live-check="7"]').element;
    const refresh = menu.get('[data-account-refresh-token="7"][data-account-token-refresh="7"]').element;
    expect(actionFromTarget(live)?.action).toBe('account-live-check');
    expect(actionFromTarget(refresh)?.action).toBe('account-refresh-token');
    menu.unmount();
  });
  it('长错误和执行结果均≤10字，全文留在title且优惠展示不改写', () => {
    const p = createAccountPresentation(),
      error = '这是一个包含完整原始诊断细节的长错误消息';
    const row = accountRow(1, {
      plan_type: 'free',
      codex_error: error,
      token_state: 'invalid_other',
      token_verification_cause_code: error,
      live_check_status: 'failed',
      live_check_error: error,
    });
    const codex = html(p.cell('codex', row)),
      status = html(p.cell('account_status', row)),
      plan = html(p.cell('plan', row));
    expect(
      Array.from(codex.querySelector('.account-cell-line--sub')?.textContent || '').length,
    ).toBeLessThanOrEqual(10);
    expect(codex.querySelector('[title]')?.getAttribute('title')).toBe(error);
    expect(
      Array.from(status.querySelector('.account-cell-line--sub')?.textContent || '').length,
    ).toBeLessThanOrEqual(10);
    expect(Array.from(status.querySelector('.is-fail')?.textContent || '').length).toBeLessThanOrEqual(10);
    expect(plan.textContent).toBe('free');
    const promotion = p.cell('promotion', row);
    expect(promotion.kind).toBe('promotion');
    if (promotion.kind === 'promotion') {
      const cell = html(promotion);
      for (const tag of promotion.tags) {
        const label = cell.querySelector(`[data-promotion-plan="${tag.plan}"]`);
        expect(label?.getAttribute('data-accounts-tooltip')).toBe(tag.tooltip);
      }
    }
  });
  it('真实旧账号状态已恢复查活时历史停用原因不覆盖成功时间', () => {
    const row = accountRow(1, {
      has_access_token: true,
      token_state: 'has',
      account_status: 'active',
      account_status_reason: '用户确认该账号已经成功恢复访问权限',
      live_check_status: 'live',
      token_verification_checked_at: '2026-11-15T10:20:00',
    });
    const result = html(createAccountPresentation().cell('account_status', row));
    expect(result.querySelector('.account-cell-line--sub')?.textContent).toBe('11-15 10:20');
    expect(result.textContent).toContain('Token 有效');
  });
  it('禁用和不可用的行操作不会派发', () => {
    const token = document.createElement('button');
    token.setAttribute('data-account-refresh-token', '7');
    expect(actionFromTarget(token)?.action).toBe('account-refresh-token');
    token.setAttribute('aria-disabled', 'true');
    expect(actionFromTarget(token)).toBeUndefined();
    token.removeAttribute('aria-disabled');
    token.disabled = true;
    expect(actionFromTarget(token)).toBeUndefined();
    token.disabled = false;
    token.classList.add('feature-unavailable');
    expect(actionFromTarget(token)).toBeUndefined();
  });
  it('真实多国优惠聚合为固定三标签并保留全部国家和历史tooltip内容', () => {
    const row = accountRow(1, {
      plan_check_status: 'failed',
      plan_check_country_results: [
        {
          country: 'US',
          status: 'success',
          checked_at: '2026-11-01T10:00:00Z',
          result: {
            account_promotions: [
              {
                plan: 'plus',
                kind: 'free_trial',
                eligible: true,
                duration_num_periods: 1,
                duration_period: 'month',
              },
            ],
          },
        },
        {
          country: 'JP',
          status: 'success',
          checked_at: '2026-11-14T10:00:00Z',
          result: {
            account_promotions: [
              {
                plan: 'plus',
                kind: 'discount',
                eligible: true,
                discount_percentage: 50,
                duration_num_periods: 2,
                duration_period: 'month',
              },
            ],
          },
        },
        {
          country: 'DE',
          status: 'failed',
          checked_at: '2026-11-15T10:00:00Z',
          error: '本次网络故障',
          last_success_at: '2026-11-12T10:00:00Z',
          result: {
            account_promotions: [
              {
                plan: 'plus',
                kind: 'discount',
                eligible: true,
                discount_percentage: 25,
                duration_num_periods: 1,
                duration_period: 'month',
              },
            ],
          },
        },
      ],
    });
    const value = createAccountPresentation().cell('promotion', row);
    const result = html(value);
    expect([...result.querySelectorAll('.account-promotion-label')].map((node) => node.textContent)).toEqual([
      'Team',
      'Plus',
      'Go',
    ]);
    expect(result.textContent).not.toMatch(/JP|DE|US/);
    const plus = result.querySelector('[data-promotion-plan="plus"]');
    expect(plus?.classList.contains('is-free')).toBe(true);
    expect(plus?.getAttribute('data-accounts-tooltip')).toMatch(
      /US[\s\S]*JP[\s\S]*DE（历史）[\s\S]*本次网络故障/,
    );
  });
  it('动态action保留动作和邮箱无关值，disabled不派发', () => {
    const el = html(
      '<button data-account-action="password">密码</button><button data-account-email-invalid="1" data-invalid="0">解除</button><button data-account-action="password" disabled>禁用</button>',
    );
    const buttons = el.querySelectorAll('button');
    expect(actionFromTarget(buttons[0]!)?.action).toBe('account-action:password');
    expect(actionFromTarget(buttons[1]!)?.action).toBe('account-email-invalid:0');
    expect(actionFromTarget(buttons[2]!)).toBeUndefined();
  });
  it('HTTP 状态、确认停用及历史执行态沿用账号状态和 Codex 的简明展示', () => {
    const view = createAccountPresentation();
    const health = html(
      view.cell(
        'account_status',
        accountRow(1, {
          has_access_token: true,
          token_state: 'invalid_403',
          token_verification_http_status: 403,
          token_verification_cause_code: 'token_rejected',
          live_check_status: 'failed',
          live_check_http_status: 401,
          live_check_error: 'historical failure',
        }),
      ),
    );
    expect(health.querySelector('.account-cell-line--sub')?.textContent).toBe('HTTP 403');
    expect(health.querySelector('.account-cell-line > span')?.textContent).toBe('Token 异常');
    expect(html(view.cell('codex', accountRow(1, { codex_status: 'completed' }))).textContent).toBe('已通过');
    expect(html(view.cell('codex', accountRow(1, { codex_status: 'running' }))).textContent).toContain(
      '补跑中',
    );
    expect(
      html(
        view.cell(
          'codex',
          accountRow(1, { account_status: 'deactivated', codex_execution_status: 'running' }),
        ),
      ).textContent,
    ).toContain('封号');
    expect(view.rowTone(accountRow(1, { account_status: 'deactivated' }))).toBe('bad');
  });
});
