// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import AppConfirmDialog from './AppConfirmDialog.vue';
import { confirmDialog, promptDialog, resetDialogStateForTests } from './dialogService';

const wrappers: ReturnType<typeof mount>[] = [];

beforeEach(() => {
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value(this: HTMLDialogElement) {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value(this: HTMLDialogElement) {
      this.open = false;
    },
  });
});

afterEach(() => {
  resetDialogStateForTests();
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  document.body.classList.remove('em-native-dialog-lock');
  document.body.removeAttribute('style');
  document.documentElement.removeAttribute('style');
});

describe('AppConfirmDialog & dialogService', () => {
  it('resolves confirmDialog true on confirm and false on cancel/escape', async () => {
    const wrapper = mount(AppConfirmDialog, { attachTo: document.body });
    wrappers.push(wrapper);

    const accepted = confirmDialog({ title: '删除任务', message: '确定删除？', tone: 'danger' });
    await flushPromises();

    const dialog = wrapper.find('[data-app-confirm-dialog]');
    expect((dialog.element as HTMLDialogElement).open).toBe(true);
    expect(dialog.classes()).toContain('is-danger');
    expect(wrapper.text()).toContain('删除任务');
    expect(wrapper.text()).toContain('确定删除？');

    await wrapper.find('form').trigger('submit');
    await flushPromises();
    expect(await accepted).toBe(true);
    expect((dialog.element as HTMLDialogElement).open).toBe(false);

    const cancelled = confirmDialog('确定取消？');
    await flushPromises();
    await dialog.trigger('cancel');
    await flushPromises();
    expect(await cancelled).toBe(false);
  });

  it('queues sequential requests and auto-mounts host when unmounted', async () => {
    const first = promptDialog({ message: '输入名称', initialValue: 'alpha' });
    const second = confirmDialog('第二条确认');
    await flushPromises();

    const input = document.body.querySelector<HTMLInputElement>('[data-app-confirm-input]');
    expect(input?.value).toBe('alpha');
    if (input) {
      input.value = 'beta';
      input.dispatchEvent(new Event('input'));
    }
    await flushPromises();

    document.body
      .querySelector<HTMLFormElement>('.app-confirm-dialog__form')
      ?.dispatchEvent(new Event('submit', { cancelable: true }));
    await flushPromises();
    expect(await first).toBe('beta');

    await flushPromises();
    expect(document.body.querySelector('#appConfirmDialogMessage')?.textContent).toBe('第二条确认');
    document.body.querySelector<HTMLButtonElement>('[data-app-confirm-cancel]')?.click();
    await flushPromises();
    expect(await second).toBe(false);
  });
});
