import { createApp, type App } from 'vue';
import AppConfirmDialog from './AppConfirmDialog.vue';
import {
  enqueueDialogRequest,
  hasRegisteredDialogHost,
  resetDialogStateForTests,
  setAutoDialogHostTeardown,
  type ConfirmDialogOptions,
  type DialogTone,
  type PromptDialogOptions,
} from './dialogState';

export type { ConfirmDialogOptions, DialogTone, PromptDialogOptions };
export { resetDialogStateForTests };

const DANGER_PATTERN = /删除|终止|移除|撤销|覆盖|清空|禁用/;

function inferTone(message: string, tone?: DialogTone): DialogTone {
  if (tone) return tone;
  return DANGER_PATTERN.test(message) ? 'danger' : 'default';
}

function ensureDialogHost(): void {
  if (typeof document === 'undefined' || hasRegisteredDialogHost()) return;
  const host = document.createElement('div');
  host.setAttribute('data-app-dialog-host', '');
  document.body.appendChild(host);
  let mounted: App | null = createApp(AppConfirmDialog);
  setAutoDialogHostTeardown(() => {
    mounted?.unmount();
    mounted = null;
    host.remove();
  });
  mounted.mount(host);
}

/** 声明式确认弹窗，替代浏览器原生 `window.confirm`。 */
export function confirmDialog(options: string | ConfirmDialogOptions): Promise<boolean> {
  const normalized: ConfirmDialogOptions = typeof options === 'string' ? { message: options } : options;
  ensureDialogHost();
  return new Promise<boolean>((resolve) => {
    enqueueDialogRequest({
      kind: 'confirm',
      title: normalized.title || '确认操作',
      message: normalized.message,
      confirmLabel: normalized.confirmLabel || '确定',
      cancelLabel: normalized.cancelLabel || '取消',
      tone: inferTone(normalized.message, normalized.tone),
      placeholder: '',
      inputLabel: '',
      value: '',
      resolve: (result) => resolve(Boolean(result)),
    });
  });
}

/** 声明式输入确认弹窗，替代浏览器原生 `window.prompt`。 */
export function promptDialog(
  options: string | PromptDialogOptions,
  initialValue = '',
): Promise<string | null> {
  const normalized: PromptDialogOptions =
    typeof options === 'string' ? { message: options, initialValue } : options;
  const seed = normalized.initialValue ?? initialValue;
  ensureDialogHost();
  return new Promise<string | null>((resolve) => {
    enqueueDialogRequest({
      kind: 'prompt',
      title: normalized.title || '请输入内容',
      message: normalized.message,
      confirmLabel: normalized.confirmLabel || '确定',
      cancelLabel: normalized.cancelLabel || '取消',
      tone: inferTone(normalized.message, normalized.tone),
      placeholder: normalized.placeholder || '',
      inputLabel: normalized.inputLabel || normalized.message,
      value: seed,
      resolve: (result) => resolve(typeof result === 'string' ? result : null),
    });
  });
}
