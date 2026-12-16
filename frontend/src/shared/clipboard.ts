import { notifyToast, type NotifyFn } from './toast';

/** 复制文本到剪贴板，在活跃对话框内降级时保持焦点不丢失。 */
export async function copyText(
  text: string,
  showFeedback = true,
  notify?: NotifyFn | null,
): Promise<boolean> {
  if (!text) return false;
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
    } else {
      const previousFocus = document.activeElement;
      const textarea = document.createElement('textarea');
      textarea.value = text;
      textarea.style.position = 'fixed';
      textarea.style.opacity = '0';
      const container = previousFocus?.closest('dialog[open], [role="dialog"]') || document.body;
      container.appendChild(textarea);
      try {
        textarea.select();
        if (!document.execCommand('copy')) throw new Error('复制失败');
      } finally {
        textarea.remove();
        if (previousFocus instanceof HTMLElement && previousFocus.isConnected) {
          previousFocus.focus({ preventScroll: true });
        }
      }
    }
    if (showFeedback) notifyToast('已复制', undefined, notify);
    return true;
  } catch {
    if (showFeedback) notifyToast('复制失败', undefined, notify);
    return false;
  }
}
