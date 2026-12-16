import { readonly, ref } from 'vue';

export type DialogTone = 'default' | 'danger';

export interface ConfirmDialogOptions {
  title?: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: DialogTone;
}

export interface PromptDialogOptions extends ConfirmDialogOptions {
  initialValue?: string;
  placeholder?: string;
  inputLabel?: string;
}

export interface ActiveDialogRequest {
  id: number;
  kind: 'confirm' | 'prompt';
  title: string;
  message: string;
  confirmLabel: string;
  cancelLabel: string;
  tone: DialogTone;
  placeholder: string;
  inputLabel: string;
  value: string;
  resolve: (result: boolean | string | null) => void;
}

const activeDialog = ref<ActiveDialogRequest | null>(null);
const dialogQueue: ActiveDialogRequest[] = [];
let nextDialogId = 0;
let registeredHostCount = 0;
let autoHostTeardown: (() => void) | null = null;
let advancing = false;

function scheduleAdvance(): void {
  if (advancing) return;
  advancing = true;
  queueMicrotask(() => {
    advancing = false;
    if (!activeDialog.value && dialogQueue.length > 0) {
      activeDialog.value = dialogQueue.shift() ?? null;
    }
  });
}

export function enqueueDialogRequest(request: Omit<ActiveDialogRequest, 'id'>): void {
  const entry: ActiveDialogRequest = { ...request, id: ++nextDialogId };
  if (!activeDialog.value) {
    activeDialog.value = entry;
    return;
  }
  dialogQueue.push(entry);
}

export function submitActiveDialog(inputValue?: string): void {
  const current = activeDialog.value;
  if (!current) return;
  activeDialog.value = null;
  current.resolve(current.kind === 'prompt' ? String(inputValue ?? current.value) : true);
  scheduleAdvance();
}

export function cancelActiveDialog(): void {
  const current = activeDialog.value;
  if (!current) return;
  activeDialog.value = null;
  current.resolve(current.kind === 'prompt' ? null : false);
  scheduleAdvance();
}

export function useDialogState() {
  return readonly(activeDialog);
}

export function hasRegisteredDialogHost(): boolean {
  return registeredHostCount > 0;
}

export function registerDialogHost(): () => void {
  registeredHostCount += 1;
  let released = false;
  return () => {
    if (released) return;
    released = true;
    registeredHostCount = Math.max(0, registeredHostCount - 1);
  };
}

export function setAutoDialogHostTeardown(teardown: (() => void) | null): void {
  autoHostTeardown = teardown;
}

export function resetDialogStateForTests(): void {
  const pending = [...(activeDialog.value ? [activeDialog.value] : []), ...dialogQueue.splice(0)];
  activeDialog.value = null;
  advancing = false;
  for (const entry of pending) {
    entry.resolve(entry.kind === 'prompt' ? null : false);
  }
  const teardown = autoHostTeardown;
  autoHostTeardown = null;
  teardown?.();
  registeredHostCount = 0;
}
