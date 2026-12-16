import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { request } from '../api/client';
import App from './App.vue';

describe('SPA 根应用鉴权与壳层切换', () => {
  afterEach(() => {
    localStorage.clear();
    document.body.innerHTML = '';
    vi.unstubAllGlobals();
    window.history.replaceState(null, '', '/');
  });

  it('auto 模式下探测未登录时渲染安全登录页并在登录后切换至控制台', async () => {
    const fetchMock = vi.fn(async (path: string) => {
      if (path === '/api/auth/session') {
        return new Response(JSON.stringify({ ok: true, authenticated: false }), {
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (path === '/api/auth/login') {
        return new Response(JSON.stringify({ ok: true, authenticated: true }), {
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(JSON.stringify({ ok: true, features: {}, email_sources: {} }), {
        headers: { 'Content-Type': 'application/json' },
      });
    });
    vi.stubGlobal('fetch', fetchMock);

    const wrapper = mount(App, { attachTo: document.body });
    await flushPromises();
    expect(wrapper.find('#authCodeInput').exists()).toBe(true);
    expect(wrapper.find('aside.app-sidebar').exists()).toBe(false);

    await wrapper.get('#authCodeInput').setValue('valid-code');
    await wrapper.get('form.card').trigger('submit');
    await flushPromises();

    expect(wrapper.find('aside.app-sidebar').exists()).toBe(true);
    expect(wrapper.find('#authCodeInput').exists()).toBe(false);
    wrapper.unmount();
  });

  it('控制台态下非 auth 接口触发 401 时平滑回落到登录页并支持登出切换', async () => {
    const fetchMock = vi.fn(async (path: string) => {
      if (path === '/api/protected') {
        return new Response(JSON.stringify({ ok: false, error: '未授权' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (path === '/logout') {
        return new Response(JSON.stringify({ ok: true }), {
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(JSON.stringify({ ok: true, features: {}, email_sources: {} }), {
        headers: { 'Content-Type': 'application/json' },
      });
    });
    vi.stubGlobal('fetch', fetchMock);

    const wrapper = mount(App, {
      attachTo: document.body,
      props: { initialAuthMode: 'console' },
    });
    await flushPromises();
    expect(wrapper.find('aside.app-sidebar').exists()).toBe(true);

    await expect(request('/api/protected')).rejects.toThrow('未授权');
    await flushPromises();
    expect(wrapper.find('#authCodeInput').exists()).toBe(true);
    expect(wrapper.find('aside.app-sidebar').exists()).toBe(false);
    expect(window.location.pathname).toBe('/login');
    wrapper.unmount();
  });
});
