import { describe, expect, it } from 'vitest';
import { context, fetchMock, messages, setup } from './queuedActionsTestSupport';

describe('queued action boundary', () => {
  it('requires opt-in dependencies and preserves already migrated secret support', async () => {
    const noQueued = setup({}, { queued: undefined });
    expect(noQueued.actions.isSupported('plan-check')).toBe(false);
    expect(noQueued.actions.isSupported('account-totp-copy')).toBe(true);
    const { actions } = setup();
    for (const name of [
      'plan-check',
      'checkSelectedPlans',
      'account-live-check',
      'checkSelectedLive',
      'account-refresh-token',
      'refreshSelectedToken',
    ])
      expect(actions.isSupported(name)).toBe(true);
    expect(actions.isSupported('plan-check:7')).toBe(false);
    expect(actions.isSupported('account-delete')).toBe(false);
    expect(fetchMock).not.toHaveBeenCalled();
  });
  it('blocks gated actions before config, confirmation or HTTP', async () => {
    const h = setup({}, { canInvoke: () => false });
    await h.actions.invoke('refreshSelectedToken', context());
    expect(h.q.readConfig).not.toHaveBeenCalled();
    expect(h.deps.confirm).not.toHaveBeenCalled();
    expect(fetchMock).not.toHaveBeenCalled();
  });
  it.each(['plan-check', 'account-live-check', 'account-refresh-token'])(
    'requires one ID for %s',
    async (name) => {
      const h = setup();
      await h.actions.invoke(name, context());
      expect(fetchMock).not.toHaveBeenCalled();
      expect(messages(h)).toContain('一个账号');
    },
  );
  it('invalid IDs and empty selection cannot create tasks', async () => {
    const h = setup();
    await h.actions.invoke('checkSelectedPlans', context([]));
    await h.actions.invoke('checkSelectedPlans', context(['9007199254740993']));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(messages(h)).toContain('请先选择账号');
    expect(messages(h)).toContain('账号 ID 无效');
  });
});
