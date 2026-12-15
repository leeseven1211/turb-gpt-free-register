import { requestConfigTool } from '../../../api/config/tools';
import { notifyToast, type ToastTone } from '../../../shared/toast';
import type { ConfigDraftOwner } from '../contracts';
import type {
  ConfigActionName,
  ConfigActionReceipt,
  ConfigActionDependencies,
  ConfigActions,
  PollingAction,
} from './configActionContracts';
import { credential, record } from './configActionValues';
import {
  bindConfigActionInvalidators,
  CONFIG_ACTION_NAMES,
  createInitialActionGenerations,
  createInitialActionStates,
  publishActionReceipt,
  TRACKED_CONFIG_SUBMISSIONS,
} from './configActionWatchers';

/** 统一拥有动作结果、请求归属和轮询生命周期；编辑值仍归原草稿 owner。 */
export function createConfigActionRuntime(
  owner: ConfigDraftOwner,
  dependencies: ConfigActionDependencies,
  polling: Pick<ConfigActions, 'refreshSentinel' | 'refreshConcurrency'>,
) {
  const { refreshSentinel, refreshConcurrency } = polling;
  const request = dependencies.request || requestConfigTool;
  const states = createInitialActionStates();
  const generations = createInitialActionGenerations();
  const inflight = new Map<
    ConfigActionName,
    { generation: number; promise: Promise<void>; controller?: AbortController; posting: boolean }
  >();
  const submissions = new Map<ConfigActionName, Promise<void>>();
  const visible = { sentinel: false, concurrency: false };
  const timers = new Map<PollingAction, ReturnType<typeof setTimeout>>();
  let foreground = true,
    pageActive = true,
    disposed = false,
    applyingLiandongToken = false;
  const value = (key: string, fallback: unknown = '') => owner.readField(key) ?? fallback;

  function secretValue(key: string): string {
    const draft = owner.secretDraft(key);
    return draft.mode === 'set'
      ? credential(draft.value)
      : draft.mode === 'clear'
        ? ''
        : credential(value(key));
  }
  function clearTimer(name: PollingAction) {
    const timer = timers.get(name);
    if (timer !== undefined) clearTimeout(timer);
    timers.delete(name);
  }
  function invalidate(name: ConfigActionName, keepSnapshot = false) {
    generations[name]++;
    const running = inflight.get(name);
    if (!running?.posting) running?.controller?.abort();
    states[name].loading = false;
    states[name].posting = false;
    states[name].error = '';
    states[name].text = '';
    if (!keepSnapshot) {
      states[name].snapshot = null;
      states[name].receipt = null;
    }
  }
  const stops = bindConfigActionInvalidators(owner, invalidate, () => applyingLiandongToken);

  function emitToast(message: string, tone?: ToastTone) {
    if (disposed || !message) return;
    notifyToast(message, tone ? { tone } : undefined, dependencies.notify);
  }
  function schedule(name: PollingAction) {
    clearTimer(name);
    if (
      disposed ||
      !foreground ||
      !pageActive ||
      !visible[name] ||
      states[name].loading ||
      states[name].posting
    )
      return;
    if (name === 'sentinel' && (!states.sentinel.snapshot?.running || states.sentinel.error)) return;
    timers.set(
      name,
      setTimeout(
        () => {
          timers.delete(name);
          void (name === 'sentinel'
            ? refreshSentinel({ silent: true })
            : refreshConcurrency({ silent: true }));
        },
        name === 'sentinel' ? 1500 : 3000,
      ),
    );
  }
  interface RunOptions {
    posting?: boolean;
    label?: string;
    silent?: boolean;
    inlineError?: boolean;
    error?: (error: unknown) => string;
    apply: (response: Record<string, unknown>, receipt: ConfigActionReceipt | null) => ToastTone | void;
  }
  function run(
    name: ConfigActionName,
    path: string,
    options: RequestInit,
    behavior: RunOptions,
  ): Promise<void> {
    if (disposed) return Promise.resolve();
    // 排队刷新可能替换读取代次，已提交的 POST 仍单独跟踪。
    const tracksSubmission = behavior.posting && TRACKED_CONFIG_SUBMISSIONS.has(name);
    const submitted = tracksSubmission ? submissions.get(name) : undefined;
    if (submitted) return submitted;
    const previous = inflight.get(name);
    if (previous?.generation === generations[name] || (previous?.posting && tracksSubmission))
      return previous.promise;
    const generation = ++generations[name];
    const controller = behavior.posting ? undefined : new AbortController();
    states[name].loading = !behavior.posting;
    states[name].posting = !!behavior.posting;
    states[name].error = '';
    if (name === 'sentinel' || name === 'concurrency') clearTimer(name);
    const current = () => !disposed && generations[name] === generation;
    const promise = (async () => {
      try {
        // 凭证失效后仍串行执行同一动作，避免复用旧凭证的在途读取。
        if (previous) await previous.promise;
        if (!current()) return;
        const response = record(
          await Promise.resolve().then(() =>
            request(path, { ...options, ...(controller ? { signal: controller.signal } : {}) }),
          ),
        );
        if (response.ok === false) throw response;
        const receipt = behavior.label ? publishActionReceipt(response) : null;
        if (!current()) return;
        states[name].receipt = receipt;
        const tone = behavior.apply(response, receipt);
        if (!behavior.silent && current()) {
          if (states[name].error) {
            if (!behavior.inlineError) emitToast(states[name].error, 'error');
          } else if (states[name].text) emitToast(states[name].text, tone || 'success');
        }
      } catch (error) {
        if (!current()) return;
        states[name].error = behavior.error?.(error) || '请求未完成，请稍后重试。';
        states[name].text = states[name].error;
        if (!behavior.silent && !behavior.inlineError) emitToast(states[name].error, 'error');
      } finally {
        if (tracksSubmission) submissions.delete(name);
        if (inflight.get(name)?.generation === generation) inflight.delete(name);
        if (current()) {
          states[name].loading = false;
          states[name].posting = false;
          if (name === 'sentinel' || name === 'concurrency') schedule(name);
        }
      }
    })();
    inflight.set(name, { generation, promise, controller, posting: !!behavior.posting });
    if (tracksSubmission) submissions.set(name, promise);
    return promise;
  }
  function refuse(name: ConfigActionName, message: string): Promise<void> {
    states[name].text = message;
    states[name].error = '';
    emitToast(message, 'warning');
    return Promise.resolve();
  }
  function setVisible(name: PollingAction, enabled: boolean) {
    if (disposed || visible[name] === enabled) return;
    visible[name] = enabled;
    if (!enabled) {
      clearTimer(name);
      invalidate(name, true);
      if (name === 'concurrency') invalidate('concurrencyPreview', true);
    } else if (foreground && pageActive)
      void (name === 'sentinel' ? refreshSentinel({ silent: true }) : refreshConcurrency({ silent: true }));
  }
  function setForeground(enabled: boolean) {
    if (disposed || foreground === enabled) return;
    foreground = enabled;
    for (const name of ['sentinel', 'concurrency'] as const) {
      clearTimer(name);
      if (!enabled) {
        invalidate(name, true);
        if (name === 'concurrency') invalidate('concurrencyPreview', true);
      } else if (pageActive && visible[name])
        void (name === 'sentinel' ? refreshSentinel({ silent: true }) : refreshConcurrency({ silent: true }));
    }
  }
  function setPageActive(enabled: boolean) {
    if (disposed || pageActive === enabled) return;
    pageActive = enabled;
    clearTimer('sentinel');
    clearTimer('concurrency');
    if (!enabled) {
      for (const name of CONFIG_ACTION_NAMES) invalidate(name, true);
    } else if (foreground) {
      if (visible.sentinel) void refreshSentinel({ silent: true });
      if (visible.concurrency) void refreshConcurrency({ silent: true });
    }
  }
  function dispose() {
    if (disposed) return;
    disposed = true;
    stops.forEach((stop) => stop());
    clearTimer('sentinel');
    clearTimer('concurrency');
    for (const name of CONFIG_ACTION_NAMES) invalidate(name, true);
  }
  function applyLiandongToken(token: string) {
    applyingLiandongToken = true;
    try {
      owner.setSecret('SALES_LIANDONG_TOKEN', { mode: 'set', value: token });
    } finally {
      applyingLiandongToken = false;
    }
  }
  return {
    states,
    value,
    secretValue,
    run,
    refuse,
    emitToast,
    applyLiandongToken,
    get disposed() {
      return disposed;
    },
    setVisible,
    setForeground,
    setPageActive,
    dispose,
  };
}
export type ConfigActionRuntime = ReturnType<typeof createConfigActionRuntime>;
