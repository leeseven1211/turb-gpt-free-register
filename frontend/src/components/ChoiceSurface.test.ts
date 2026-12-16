import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { defineComponent, ref } from 'vue';
import ChoiceSurface from './ChoiceSurface.vue';

const wrappers: ReturnType<typeof mount>[] = [];
const Example = defineComponent({
  components: { ChoiceSurface },
  setup() {
    const open = ref(false),
      input = ref<HTMLInputElement>();
    function focus() {
      input.value?.focus();
    }
    return { open, input, focus };
  },
  template: `<ChoiceSurface label="多选" v-model:open="open" sheet keep-input @open-auto-focus="focus">
    <template #trigger><button data-open>打开</button></template>
    <div><input ref="input" type="search"><label><input type="checkbox"><span>选项</span></label></div>
  </ChoiceSurface>`,
});
function fixture() {
  const w = mount(Example, { attachTo: document.body });
  wrappers.push(w);
  const trigger = w.get<HTMLButtonElement>('[data-open]').element;
  const dialog = document.querySelector<HTMLDialogElement>('dialog.choice-sheet')!;
  const input = dialog.querySelector<HTMLInputElement>('input[type=search]')!;
  return { trigger, dialog, input };
}
beforeEach(() => {
  vi.stubGlobal('matchMedia', () => ({
    matches: true,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  vi.stubGlobal('scrollTo', vi.fn());
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
    configurable: true,
    value: function () {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, 'close', {
    configurable: true,
    value: function () {
      this.open = false;
    },
  });
});
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal');
  Reflect.deleteProperty(HTMLDialogElement.prototype, 'close');
  Reflect.deleteProperty(document, 'hidden');
});
describe('手机触控弹层', () => {
  it('点击调用结束前真实输入框已聚焦，点内容不关闭，点遮罩才关闭', async () => {
    const { trigger, dialog, input } = fixture();
    trigger.click();
    expect(dialog.open).toBe(true);
    expect(document.activeElement).toBe(input);
    await flushPromises();
    expect(document.activeElement).toBe(input);
    dialog.querySelector('span')!.click();
    await flushPromises();
    expect(dialog.querySelector<HTMLInputElement>('input[type=checkbox]')!.checked).toBe(true);
    expect(dialog.open).toBe(true);
    expect(document.body.style.overflow).toBe('hidden');
    dialog.click();
    await flushPromises();
    expect(dialog.open).toBe(false);
    expect(document.activeElement).toBe(trigger);
    expect(document.body.style.overflow).not.toBe('hidden');
  });
  it('重新打开沿用同一输入框，完成和原生取消均可关闭', async () => {
    const { trigger, dialog, input } = fixture();
    trigger.click();
    await flushPromises();
    dialog.querySelector('button')!.click();
    await flushPromises();
    expect(dialog.open).toBe(false);
    trigger.click();
    expect(document.activeElement).toBe(input);
    await flushPromises();
    dialog.dispatchEvent(new Event('cancel', { cancelable: true }));
    await flushPromises();
    expect(dialog.open).toBe(false);
    expect(trigger.getAttribute('aria-expanded')).toBe('false');
  });
});
