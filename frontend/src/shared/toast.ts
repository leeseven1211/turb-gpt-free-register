import { pushToast } from './toastStore';

export type ToastTone = 'success' | 'error' | 'warning' | 'info';

export interface ToastOptions {
  tone?: ToastTone;
  title?: string;
  details?: string;
  duration?: number;
}

export type NotifyFn = (message: string, options?: ToastOptions) => void;

type GlobalToastWindow = typeof globalThis & {
  showToast?: (message: string, options?: ToastOptions | ToastTone) => unknown;
};

export function inferToastTone(text: string): ToastTone {
  const s = String(text || '').trim();
  if (!s) return 'info';
  if (
    /失败|错误|出错|无效|异常|不可用|超时|拒绝|不能为空|未能|无法|找不到|未找到|未就绪|缺少|不允许|不能|非法|超限|中断|崩溃/.test(
      s,
    )
  ) {
    return 'error';
  }
  if (
    /请先|注意|需重启|重启后生效|警告|部分|跳过|尚未|不足|上限|冲突|重复|为空|没有可|没有匹配|暂无|仍在执行|待处理/.test(
      s,
    )
  ) {
    return 'warning';
  }
  if (
    /成功|已保存|已复制|已启动|已开始|已恢复|已创建|已删除|已提交|已入队|已同步|已通过|已更新|已更换|已接受|已受理|已完成|已归档|已清空|已重置|已解绑|已绑定|已取消|已终止|已暂停|已停止|已发送|已导出|已上传|已释放|已加入|已移除|已标记|已刷新|已触发|已撤销|已应用|已写入|连接正常|测试通过|通过/.test(
      s,
    )
  ) {
    return 'success';
  }
  return 'info';
}

function normalizeOptions(options?: ToastOptions | ToastTone): ToastOptions | undefined {
  if (!options) return undefined;
  if (typeof options === 'string') return { tone: options };
  return options;
}

export function notifyToast(
  message: string,
  options?: ToastOptions | ToastTone,
  notify?: NotifyFn | null,
): void {
  const text = String(message ?? '').trim();
  const normalized = normalizeOptions(options);
  if (!text && !normalized?.title) return;
  if (typeof notify === 'function') {
    if (normalized) notify(text, normalized);
    else notify(text);
    return;
  }
  const showToast = (globalThis as GlobalToastWindow).showToast;
  if (typeof showToast === 'function') {
    if (normalized) showToast(text, normalized);
    else showToast(text);
    return;
  }
  pushToast(text, normalized);
}

export const toast = {
  show: notifyToast,
  success(message: string, options?: Omit<ToastOptions, 'tone'>, notify?: NotifyFn | null): void {
    notifyToast(message, { ...options, tone: 'success' }, notify);
  },
  error(message: string, options?: Omit<ToastOptions, 'tone'>, notify?: NotifyFn | null): void {
    notifyToast(message, { ...options, tone: 'error' }, notify);
  },
  warning(message: string, options?: Omit<ToastOptions, 'tone'>, notify?: NotifyFn | null): void {
    notifyToast(message, { ...options, tone: 'warning' }, notify);
  },
  info(message: string, options?: Omit<ToastOptions, 'tone'>, notify?: NotifyFn | null): void {
    notifyToast(message, { ...options, tone: 'info' }, notify);
  },
};
