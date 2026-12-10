import {reactive, watch} from 'vue';
import {requestConfigTool} from '../../../api/config/tools';
import {optionalTaskId, taskId} from '../../../api/taskIds';
import {notifyToast, type ToastTone} from '../../../shared/toast';
import type {ConfigDraftOwner} from '../contracts';
import type {ConfigActionName, ConfigActionState, ConfigActionReceipt, ConfigActionDependencies, ConfigActions, PollingAction} from './configActionContracts';
import {credential, record} from './configActionValues';

const NAMES: ConfigActionName[] = ['roxy', 'proxy', 'butler', 'sentinel', 'sub2api', 'c2a', 'concurrency', 'concurrencyPreview', 'sub2apiGroups', 'liandongBrowserToken'];
const TRACKED_SUBMISSIONS = new Set<ConfigActionName>(['sentinel', 'sub2api', 'c2a', 'proxy']);
const CREDENTIAL_KEYS: Partial<Record<ConfigActionName, string[]>> = {
  roxy: ['ROXY_API_BASE', 'ROXY_API_TOKEN'],
  proxy: ['PROXY_POOL_SOURCE', 'PROXY_POOL_DEFAULT_COUNTRY', 'PROXY_1024_API_URL', 'PROXY_1024_PROTOCOL', 'PROXY_1024_SESSION_MINUTES', 'PROXY_1024_VALIDATE', 'PROXY_711_API_URL', 'PROXY_711_PROTOCOL', 'PROXY_711_SESSION_MINUTES'],
  butler: ['EMAIL_BUTLER_API_BASE', 'EMAIL_BUTLER_API_KEY'],
};

/** 统一拥有动作结果、请求归属和轮询生命周期；编辑值仍归原草稿 owner。 */
export function createConfigActionRuntime(owner: ConfigDraftOwner, dependencies: ConfigActionDependencies, polling: Pick<ConfigActions, 'refreshSentinel' | 'refreshConcurrency'>) {
  const {refreshSentinel, refreshConcurrency} = polling;
  const request = dependencies.request || requestConfigTool;
  const states = reactive(Object.fromEntries(NAMES.map(name => [name, {loading: false, posting: false, text: '', error: '', snapshot: null, receipt: null}])) as Record<ConfigActionName, ConfigActionState>);
  const generations = Object.fromEntries(NAMES.map(name => [name, 0])) as Record<ConfigActionName, number>;
  const inflight = new Map<ConfigActionName, {generation: number; promise: Promise<void>; controller?: AbortController; posting: boolean}>();
  const submissions = new Map<ConfigActionName, Promise<void>>();
  const visible = {sentinel: false, concurrency: false};
  const timers = new Map<PollingAction, ReturnType<typeof setTimeout>>();
  let foreground = true, pageActive = true, disposed = false, applyingLiandongToken = false;
  const stops: (() => void)[] = [];
  const value = (key: string, fallback: unknown = '') => owner.readField(key) ?? fallback;
  function secretValue(key: string): string {
    const draft = owner.secretDraft(key);
    return draft.mode === 'set' ? credential(draft.value) : draft.mode === 'clear' ? '' : credential(value(key));
  }
  function clearTimer(name: PollingAction) {const timer = timers.get(name); if (timer !== undefined) clearTimeout(timer); timers.delete(name);}
  function invalidate(name: ConfigActionName, keepSnapshot = false) {
    generations[name]++;
    const running = inflight.get(name);
    if (!running?.posting) running?.controller?.abort();
    states[name].loading = false; states[name].posting = false; states[name].error = ''; states[name].text = '';
    if (!keepSnapshot) {states[name].snapshot = null; states[name].receipt = null;}
  }
  for (const [name, keys] of Object.entries(CREDENTIAL_KEYS) as [ConfigActionName, string[]][]) {
    stops.push(watch(() => keys.map(key => [owner.readField(key), owner.isDirty(key), owner.secretDraft(key)]), () => invalidate(name), {deep: true, flush: 'sync'}));
  }
  // 同步观察每次草稿变更，编辑后改回原值也不能接受旧请求；自身回填保留成功反馈。
  stops.push(watch(() => [owner.readField('SALES_LIANDONG_TOKEN'), owner.secretDraft('SALES_LIANDONG_TOKEN')], () => {
    if (!applyingLiandongToken) invalidate('liandongBrowserToken');
  }, {deep: true, flush: 'sync'}));
  stops.push(watch(() => owner.saving.value, saving => {
    if (saving) invalidate('liandongBrowserToken');
  }, {flush: 'sync'}));
  stops.push(owner.subscribeSaved(event => {
    for (const [name, keys] of Object.entries(CREDENTIAL_KEYS) as [ConfigActionName, string[]][]) {
      if (keys.some(key => event.keys.includes(key))) invalidate(name);
    }
    if(event.keys.some(key=>['SUB2API_API_BASE','SUB2API_API_KEY','SUB2API_API_TIMEOUT'].includes(key)))invalidate('sub2apiGroups');
    if (event.keys.some(key => key.startsWith('C2A_API_') || key.startsWith('C2A_MONITOR_'))) invalidate('c2a');
    if (event.keys.some(key => owner.field(key)?.group === '并发控制')) invalidate('concurrencyPreview');
    if (event.keys.includes('SALES_LIANDONG_TOKEN')) invalidate('liandongBrowserToken');
  }));

  function publishReceipt(raw: Record<string, unknown>): ConfigActionReceipt | null {
    if (raw.accepted !== true) return null;
    const receipt: ConfigActionReceipt = {accepted: true, task_id: taskId(raw.task_id)};
    if (raw.run_id != null) receipt.run_id = optionalTaskId(raw.run_id);
    return receipt;
  }
  function emitToast(message: string, tone?: ToastTone) {
    if (disposed || !message) return;
    notifyToast(message, tone ? {tone} : undefined, dependencies.notify);
  }
  function schedule(name: PollingAction) {
    clearTimer(name);
    if (disposed || !foreground || !pageActive || !visible[name] || states[name].loading || states[name].posting) return;
    if (name === 'sentinel' && (!states.sentinel.snapshot?.running || states.sentinel.error)) return;
    timers.set(name, setTimeout(() => {timers.delete(name); void (name === 'sentinel' ? refreshSentinel({silent: true}) : refreshConcurrency({silent: true}));}, name === 'sentinel' ? 1500 : 3000));
  }
  interface RunOptions {
    posting?: boolean; label?: string; silent?: boolean; inlineError?: boolean; error?: (error: unknown) => string;
    apply: (response: Record<string, unknown>, receipt: ConfigActionReceipt | null) => ToastTone | void;
  }
  function run(name: ConfigActionName, path: string, options: RequestInit, behavior: RunOptions): Promise<void> {
    if (disposed) return Promise.resolve();
    // 排队刷新可能替换读取代次，已提交的 POST 仍单独跟踪。
    const tracksSubmission = behavior.posting && TRACKED_SUBMISSIONS.has(name);
    const submitted = tracksSubmission ? submissions.get(name) : undefined;
    if (submitted) return submitted;
    const previous = inflight.get(name);
    if (previous?.generation === generations[name] || (previous?.posting && tracksSubmission)) return previous.promise;
    const generation = ++generations[name];
    const controller = behavior.posting ? undefined : new AbortController();
    states[name].loading = !behavior.posting; states[name].posting = !!behavior.posting; states[name].error = '';
    if (name === 'sentinel' || name === 'concurrency') clearTimer(name);
    const current = () => !disposed && generations[name] === generation;
    const promise = (async () => {
      try {
        // 凭证失效后仍串行执行同一动作，避免复用旧凭证的在途读取。
        if (previous) await previous.promise;
        if (!current()) return;
        const response = record(await Promise.resolve().then(() => request(path, {...options, ...(controller ? {signal: controller.signal} : {})})));
        if (response.ok === false) throw response;
        const receipt = behavior.label ? publishReceipt(response) : null;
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
          states[name].loading = false; states[name].posting = false;
          if (name === 'sentinel' || name === 'concurrency') schedule(name);
        }
      }
    })();
    inflight.set(name, {generation, promise, controller, posting: !!behavior.posting});
    if (tracksSubmission) submissions.set(name, promise);
    return promise;
  }
  function refuse(name: ConfigActionName, message: string): Promise<void> {
    states[name].text = message; states[name].error = '';
    emitToast(message, 'warning');
    return Promise.resolve();
  }
  function setVisible(name: PollingAction, enabled: boolean) {
    if (disposed || visible[name] === enabled) return;
    visible[name] = enabled;
    if (!enabled) {clearTimer(name); invalidate(name, true); if (name === 'concurrency') invalidate('concurrencyPreview', true);}
    else if (foreground && pageActive) void (name === 'sentinel' ? refreshSentinel({silent: true}) : refreshConcurrency({silent: true}));
  }
  function setForeground(enabled: boolean) {
    if (disposed || foreground === enabled) return;
    foreground = enabled;
    for (const name of ['sentinel', 'concurrency'] as const) {
      clearTimer(name);
      if (!enabled) {invalidate(name, true); if (name === 'concurrency') invalidate('concurrencyPreview', true);}
      else if (pageActive && visible[name]) void (name === 'sentinel' ? refreshSentinel({silent: true}) : refreshConcurrency({silent: true}));
    }
  }
  function setPageActive(enabled: boolean) {
    if (disposed || pageActive === enabled) return;
    pageActive = enabled;
    clearTimer('sentinel'); clearTimer('concurrency');
    if (!enabled) {
      for (const name of NAMES) invalidate(name, true);
    } else if (foreground) {
      if (visible.sentinel) void refreshSentinel({silent: true});
      if (visible.concurrency) void refreshConcurrency({silent: true});
    }
  }
  function dispose() {
    if (disposed) return;
    disposed = true; stops.forEach(stop => stop());
    clearTimer('sentinel'); clearTimer('concurrency');
    for (const name of NAMES) invalidate(name, true);
  }
  function applyLiandongToken(token: string) {
    applyingLiandongToken = true;
    try {owner.setSecret('SALES_LIANDONG_TOKEN', {mode: 'set', value: token});}
    finally {applyingLiandongToken = false;}
  }
  return {states, value, secretValue, run, refuse, emitToast, applyLiandongToken,
    get disposed() {return disposed;}, setVisible, setForeground, setPageActive, dispose};
}
export type ConfigActionRuntime = ReturnType<typeof createConfigActionRuntime>;
