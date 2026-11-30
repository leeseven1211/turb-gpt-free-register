import { afterEach, describe, expect, it, vi } from 'vitest';
import { inferToastTone, notifyToast, toast } from './toast';

describe('toast helper', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('根据中文文案自动推断通知语义级别', () => {
    expect(inferToastTone('配置已保存 · 数据库版本 3')).toBe('success');
    expect(inferToastTone('配置已保存 · 需重启服务生效')).toBe('warning');
    expect(inferToastTone('保存配置失败：代理格式错误')).toBe('error');
    expect(inferToastTone('请先选择账号')).toBe('warning');
    expect(inferToastTone('正在同步配置')).toBe('info');
  });

  it('优先调用注入的 notify 回调，无 options 时保持单参数兼容', () => {
    const notify = vi.fn();
    notifyToast('已复制', undefined, notify);
    expect(notify).toHaveBeenCalledWith('已复制');

    notify.mockClear();
    toast.success('任务已启动', { details: '并发 4' }, notify);
    expect(notify).toHaveBeenCalledWith('任务已启动', { tone: 'success', details: '并发 4' });
  });

  it('未注入 notify 时回退调用全局 window.showToast', () => {
    const showToast = vi.fn();
    vi.stubGlobal('showToast', showToast);

    toast.error('连接测试失败');
    expect(showToast).toHaveBeenCalledWith('连接测试失败', { tone: 'error' });

    showToast.mockClear();
    notifyToast('   ');
    expect(showToast).not.toHaveBeenCalled();
  });
});
