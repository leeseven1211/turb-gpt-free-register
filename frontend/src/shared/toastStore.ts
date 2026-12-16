import { readonly, ref } from 'vue';
import { inferToastTone, type ToastOptions, type ToastTone } from './toast';

export const TOAST_MAX_VISIBLE = 5;
export const TOAST_DEFAULT_DURATION: Readonly<Record<ToastTone, number>> = {
  success: 3200,
  info: 3400,
  warning: 4500,
  error: 5500,
};

export interface ToastItem {
  readonly id: number;
  readonly key: string;
  readonly tone: ToastTone;
  readonly title: string;
  readonly message: string;
  readonly details: string;
  readonly duration: number;
  readonly visible: boolean;
  readonly leaving: boolean;
  readonly pulseSeq: number;
}

interface InternalToast {
  item: ToastItem;
  timerId: ReturnType<typeof setTimeout> | null;
  remaining: number;
  deadline: number;
  paused: boolean;
  dismissed: boolean;
}

const entries: InternalToast[] = [];
const visibleItems = ref<ToastItem[]>([]);
let nextToastId = 0;

function syncPublic(): void {
  visibleItems.value = entries.map((entry) => entry.item);
}

function scheduleEntryDismiss(entry: InternalToast, delay: number): void {
  if (entry.timerId) clearTimeout(entry.timerId);
  entry.timerId = null;
  if (!(delay > 0) || entry.dismissed) return;
  entry.remaining = delay;
  entry.deadline = Date.now() + delay;
  entry.timerId = setTimeout(() => dismissToast(entry.item.id, false), delay);
}

export function dismissToast(id: number, immediate = false): void {
  const index = entries.findIndex((entry) => entry.item.id === id);
  if (index < 0) return;
  const entry = entries[index]!;
  if (entry.dismissed && !immediate) return;
  entry.dismissed = true;
  if (entry.timerId) {
    clearTimeout(entry.timerId);
    entry.timerId = null;
  }
  if (immediate) {
    entries.splice(index, 1);
    syncPublic();
    return;
  }
  entry.item = { ...entry.item, visible: false, leaving: true };
  syncPublic();
  setTimeout(() => {
    const currentIndex = entries.indexOf(entry);
    if (currentIndex >= 0) {
      entries.splice(currentIndex, 1);
      syncPublic();
    }
  }, 200);
}

export function dismissAllToasts(): void {
  for (const entry of entries) {
    if (entry.timerId) clearTimeout(entry.timerId);
  }
  entries.splice(0);
  syncPublic();
}

export function pauseToast(id: number): void {
  const entry = entries.find((item) => item.item.id === id);
  if (!entry || entry.paused || entry.dismissed || !(entry.remaining > 0)) return;
  entry.paused = true;
  if (entry.timerId) {
    clearTimeout(entry.timerId);
    entry.timerId = null;
  }
  entry.remaining = Math.max(1200, entry.deadline - Date.now());
}

export function resumeToast(id: number): void {
  const entry = entries.find((item) => item.item.id === id);
  if (!entry || !entry.paused || entry.dismissed) return;
  entry.paused = false;
  if (entry.remaining > 0) scheduleEntryDismiss(entry, entry.remaining);
}

export function pushToast(
  input: string | (ToastOptions & { message?: string }),
  options?: ToastOptions | ToastTone,
): () => void {
  const payload =
    input && typeof input === 'object' && !Array.isArray(input)
      ? { ...input }
      : {
          message: input == null ? '' : String(input),
          ...(typeof options === 'string' ? { tone: options } : options || {}),
        };
  const message = String(payload.message ?? '').trim();
  const title = String(payload.title ?? '').trim();
  const details = String(payload.details ?? '').trim();
  if (!message && !title) return () => {};
  const tone: ToastTone =
    payload.tone && ['success', 'error', 'warning', 'info'].includes(payload.tone)
      ? payload.tone
      : inferToastTone(`${title} ${message} ${details}`);
  const duration =
    Number.isFinite(Number(payload.duration)) && Number(payload.duration) >= 0
      ? Number(payload.duration)
      : TOAST_DEFAULT_DURATION[tone];
  const key = `${tone}|${title}|${message}|${details}`;

  const existingIndex = entries.findIndex((entry) => !entry.item.leaving && entry.item.key === key);
  if (existingIndex >= 0) {
    const existing = entries.splice(existingIndex, 1)[0]!;
    existing.paused = false;
    existing.item = {
      ...existing.item,
      duration: duration > 0 ? duration : existing.item.duration,
      pulseSeq: existing.item.pulseSeq + 1,
      visible: true,
    };
    entries.unshift(existing);
    syncPublic();
    if (existing.item.duration > 0) scheduleEntryDismiss(existing, existing.item.duration);
    return () => dismissToast(existing.item.id);
  }

  const active = entries.filter((entry) => !entry.item.leaving);
  while (active.length >= TOAST_MAX_VISIBLE) {
    const oldest = active.pop();
    if (oldest) dismissToast(oldest.item.id, true);
  }

  const id = ++nextToastId;
  const entry: InternalToast = {
    item: { id, key, tone, title, message, details, duration, visible: false, leaving: false, pulseSeq: 0 },
    timerId: null,
    remaining: duration,
    deadline: 0,
    paused: false,
    dismissed: false,
  };
  entries.unshift(entry);
  syncPublic();
  const reveal = () => {
    if (entry.dismissed) return;
    entry.item = { ...entry.item, visible: true };
    syncPublic();
  };
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(reveal);
  else queueMicrotask(reveal);
  if (duration > 0) scheduleEntryDismiss(entry, duration);
  return () => dismissToast(id);
}

export function useToastItems() {
  return readonly(visibleItems);
}

export function resetToastStoreForTests(): void {
  dismissAllToasts();
  nextToastId = 0;
}
