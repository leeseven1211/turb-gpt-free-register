import { DOMWrapper, flushPromises, type VueWrapper } from '@vue/test-utils';
import { expect, onTestFinished, vi } from 'vitest';

export function mockTeamPhone() {
  let width = 680;
  const media = new Set<EventTarget>();
  vi.stubGlobal('matchMedia', (query: string) => {
    const limit = Number(query.match(/max-width:\s*(\d+)px/)?.[1]);
    const result = new EventTarget();
    Object.defineProperty(result, 'matches', { get: () => width <= limit });
    media.add(result);
    return result;
  });
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  const prototype = HTMLDialogElement.prototype;
  for (const method of ['showModal', 'close'] as const) {
    const original = Object.getOwnPropertyDescriptor(prototype, method);
    prototype[method] = function (this: HTMLDialogElement) {
      this.open = method === 'showModal';
    };
    onTestFinished(() => {
      if (original) Object.defineProperty(prototype, method, original);
      else Reflect.deleteProperty(prototype, method);
    });
  }
  onTestFinished(() => {
    vi.unstubAllGlobals();
  });
  return async (nextWidth: number) => {
    width = nextWidth;
    for (const list of media) list.dispatchEvent(new Event('change'));
    await flushPromises();
  };
}

export function teamPhoneTools(wrapper: VueWrapper, label: string, fields: string[]) {
  const tools = wrapper.get('.mobile-list-tools');
  expect(tools.findAll('button').map((button) => button.attributes('aria-label'))).toEqual(
    fields.map((field) => `筛选${field}`),
  );
  expect(wrapper.findAll('thead button[aria-label^="筛选"], thead input[type=checkbox]')).toHaveLength(0);
  expect(wrapper.findAll(`input[aria-label="${label}"]`)).toHaveLength(1);
  const selection = tools.get<HTMLInputElement>(`input[aria-label="${label}"]`);
  async function open(field: string) {
    await tools.get(`button[aria-label="筛选${field}"]`).trigger('click');
    await flushPromises();
    expect(document.querySelectorAll('dialog[open]')).toHaveLength(1);
    return new DOMWrapper(document.body).get(`dialog[open][aria-label="筛选${field}"]`);
  }
  return { selection, open };
}
