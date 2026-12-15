import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import AccountManualImport from './AccountManualImport.vue';
import { useAccountManualImport } from './useAccountManualImport';
import { deferred } from '../../../tests/support/accounts/uiTestSupport';
import type { AccountImportReceipt } from '../../api/accounts';

let wrapper: ReturnType<typeof mount> | undefined;
beforeEach(() => {
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value: function (this: HTMLDialogElement) {
      this.open = false;
      this.dispatchEvent(new Event('close'));
    },
  });
});
afterEach(() => {
  wrapper?.unmount();
  wrapper = undefined;
  document.body.replaceChildren();
  vi.restoreAllMocks();
});

function setup() {
  const owner = useAccountManualImport(
    {
      importAccounts: vi.fn(async () => ({
        ok: true as const,
        imported_count: 1,
        duplicate_count: 1,
        invalid_count: 1,
        rows: [
          { line: 1, status: 'imported' as const, reason: '' },
          { line: 2, status: 'duplicate' as const, reason: '已存在' },
          { line: 4, status: 'invalid' as const, reason: '邮箱取码链接缺失' },
        ],
      })),
    },
    { refresh: vi.fn(), notify: vi.fn() },
  );
  owner.setActive(true);
  wrapper = mount(AccountManualImport, { attachTo: document.body, props: { owner, active: true } });
  return owner;
}

describe('账号导入弹窗', () => {
  it('显示规则和结果行号原因，但不显示输入材料', async () => {
    const owner = setup();
    await wrapper!.get('#btnOpenAccountImport').trigger('click');
    expect(wrapper!.text()).toContain('邮箱----密码----2FA密钥');
    expect(wrapper!.get('textarea').attributes('placeholder')).toContain('邮箱----密码----2FA密钥');
    await wrapper!.get('textarea').setValue('secret@example.test----password----totp');
    await wrapper!.get('#btnSubmitAccountImport').trigger('click');
    await flushPromises();
    expect(wrapper!.text()).not.toContain('1新增');
    expect(wrapper!.text()).toContain('第 2 行');
    expect(wrapper!.text()).toContain('邮箱取码链接缺失');
    expect(wrapper!.text()).not.toContain('secret@example.test');
    expect(wrapper!.text()).not.toContain('password');
    expect(owner.state.text).toBe('');
  });

  it('关闭弹窗不保留输入内容，入口可再次打开', async () => {
    setup();
    await wrapper!.get('#btnOpenAccountImport').trigger('click');
    await wrapper!.get('textarea').setValue('secret@example.test----password----totp');
    await wrapper!.get('#btnCloseAccountImport').trigger('click');
    await wrapper!.get('#btnOpenAccountImport').trigger('click');
    expect(wrapper!.get('textarea').element.value).toBe('');
  });

  it('提交中按 Escape 或点击背景不会关闭弹窗或清空输入', async () => {
    const owner = setup();
    const pending = deferred<AccountImportReceipt>();
    const importAccounts = vi.fn(() => pending.promise);
    owner.dispose();
    const activeOwner = useAccountManualImport({ importAccounts }, { refresh: vi.fn(), notify: vi.fn() });
    activeOwner.setActive(true);
    wrapper!.unmount();
    wrapper = mount(AccountManualImport, {
      attachTo: document.body,
      props: { owner: activeOwner, active: true },
    });
    await wrapper.get('#btnOpenAccountImport').trigger('click');
    await wrapper.get('textarea').setValue('secret@example.test----password----totp');
    const submit = wrapper.get('#btnSubmitAccountImport').trigger('click');
    await flushPromises();
    const dialog = wrapper.get('dialog');
    await dialog.trigger('cancel');
    await dialog.trigger('click');
    expect(activeOwner.state.open).toBe(true);
    expect(activeOwner.state.text).toContain('secret@example.test');
    pending.resolve({ ok: true, imported_count: 1, duplicate_count: 0, invalid_count: 0, rows: [] });
    await submit;
    activeOwner.dispose();
  });
});
