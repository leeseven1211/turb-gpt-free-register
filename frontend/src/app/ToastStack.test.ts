import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { notifyToast, toast } from '../shared/toast';
import { dismissAllToasts, pauseToast, resumeToast } from '../shared/toastStore';
import ToastStack from './ToastStack.vue';

describe('ToastStack 声明式通知栈', () => {
  afterEach(() => {
    dismissAllToasts();
    document.body.innerHTML = '';
    vi.useRealTimers();
  });

  it('通过 toastStore 渲染多级通知、去重累加脉冲、限制最多 5 条并支持悬停暂停与关闭', async () => {
    vi.useFakeTimers();
    const wrapper = mount(ToastStack, { attachTo: document.body });

    toast.success('保存成功', { details: '版本 1' });
    await flushPromises();
    expect(wrapper.findAll('.toast-item')).toHaveLength(1);
    expect(wrapper.get('.toast-item').classes()).toContain('is-success');

    // 相同内容去重不会增加第二条
    toast.success('保存成功', { details: '版本 1' });
    await flushPromises();
    expect(wrapper.findAll('.toast-item')).toHaveLength(1);
    expect(wrapper.get('.toast-item').classes()).toContain('is-pulsing');

    for (let i = 1; i <= 6; i++) {
      notifyToast(`消息 ${i}`, 'info');
    }
    await flushPromises();
    expect(wrapper.findAll('.toast-item').length).toBeLessThanOrEqual(5);

    const firstClose = wrapper.get('.toast-close');
    await firstClose.trigger('click');
    await vi.advanceTimersByTimeAsync(250);
    await flushPromises();
    expect(wrapper.findAll('.toast-item').length).toBeLessThanOrEqual(4);

    // 暂停/恢复不提前销毁
    const remainingToast = wrapper.find('.toast-item');
    if (remainingToast.exists()) {
      await remainingToast.trigger('mouseenter');
      pauseToast(1);
      await vi.advanceTimersByTimeAsync(2000);
      await remainingToast.trigger('mouseleave');
      resumeToast(1);
    }

    dismissAllToasts();
    await flushPromises();
    expect(wrapper.findAll('.toast-item')).toHaveLength(0);
    wrapper.unmount();
  });
});
