import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import LoginView from './LoginView.vue';

describe('LoginView', () => {
  afterEach(() => {
    localStorage.clear();
    document.body.innerHTML = '';
    vi.unstubAllGlobals();
  });

  it('恢复记住的授权码并支持显隐切换与声明式提交', async () => {
    localStorage.setItem('webui_auth_code', 'saved-code');
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true, authenticated: true }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const wrapper = mount(LoginView, {
      attachTo: document.body,
      props: { nextUrl: '/#accounts' },
    });
    await flushPromises();

    const input = wrapper.get<HTMLInputElement>('#authCodeInput');
    const remember = wrapper.get<HTMLInputElement>('#rememberAuthCode');
    expect(input.element.value).toBe('saved-code');
    expect(remember.element.checked).toBe(true);
    expect(input.attributes('type')).toBe('password');

    await wrapper.get('#togglePassword').trigger('click');
    expect(input.attributes('type')).toBe('text');
    await wrapper.get('#togglePassword').trigger('click');
    expect(input.attributes('type')).toBe('password');

    await input.setValue('new-code');
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    expect(localStorage.getItem('webui_auth_code')).toBe('new-code');
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/auth/login',
      expect.objectContaining({ method: 'POST', credentials: 'same-origin' }),
    );
    expect(wrapper.emitted('authenticated')).toEqual([['/#accounts']]);
    wrapper.unmount();
  });

  it('授权码校验失败时保留输入并展示错误提示', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ ok: false, error: '授权码错误' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    );
    const wrapper = mount(LoginView, { attachTo: document.body });
    await wrapper.get('#authCodeInput').setValue('wrong-code');
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    expect(wrapper.get('.err[role="alert"]').text()).toBe('授权码错误');
    expect(wrapper.emitted('authenticated')).toBeUndefined();
    wrapper.unmount();
  });
});
