import { reactive, watch } from 'vue';
import { optionalTaskId, taskId } from '../../../api/taskIds';
import type { ConfigDraftOwner } from '../contracts';
import type { ConfigActionName, ConfigActionReceipt, ConfigActionState } from './configActionContracts';

export const CONFIG_ACTION_NAMES: ConfigActionName[] = [
  'roxy',
  'proxy',
  'butler',
  'sentinel',
  'sub2api',
  'c2a',
  'concurrency',
  'concurrencyPreview',
  'sub2apiGroups',
  'liandongBrowserToken',
];

export const TRACKED_CONFIG_SUBMISSIONS = new Set<ConfigActionName>(['sentinel', 'sub2api', 'c2a', 'proxy']);

export const CONFIG_ACTION_CREDENTIAL_KEYS: Partial<Record<ConfigActionName, string[]>> = {
  roxy: ['ROXY_API_BASE', 'ROXY_API_TOKEN'],
  proxy: [
    'PROXY_POOL_SOURCE',
    'PROXY_POOL_DEFAULT_COUNTRY',
    'PROXY_1024_API_URL',
    'PROXY_1024_PROTOCOL',
    'PROXY_1024_SESSION_MINUTES',
    'PROXY_1024_VALIDATE',
    'PROXY_711_API_URL',
    'PROXY_711_PROTOCOL',
    'PROXY_711_SESSION_MINUTES',
  ],
  butler: ['EMAIL_BUTLER_API_BASE', 'EMAIL_BUTLER_API_KEY'],
};

export function createInitialActionStates(): Record<ConfigActionName, ConfigActionState> {
  return reactive(
    Object.fromEntries(
      CONFIG_ACTION_NAMES.map((name) => [
        name,
        { loading: false, posting: false, text: '', error: '', snapshot: null, receipt: null },
      ]),
    ) as Record<ConfigActionName, ConfigActionState>,
  );
}

export function createInitialActionGenerations(): Record<ConfigActionName, number> {
  return Object.fromEntries(CONFIG_ACTION_NAMES.map((name) => [name, 0])) as Record<ConfigActionName, number>;
}

export function publishActionReceipt(raw: Record<string, unknown>): ConfigActionReceipt | null {
  if (raw.accepted !== true) return null;
  const receipt: ConfigActionReceipt = { accepted: true, task_id: taskId(raw.task_id) };
  if (raw.run_id != null) receipt.run_id = optionalTaskId(raw.run_id);
  return receipt;
}

export function bindConfigActionInvalidators(
  owner: ConfigDraftOwner,
  invalidate: (name: ConfigActionName, keepSnapshot?: boolean) => void,
  isApplyingLiandongToken: () => boolean,
): (() => void)[] {
  const stops: (() => void)[] = [];
  for (const [name, keys] of Object.entries(CONFIG_ACTION_CREDENTIAL_KEYS) as [
    ConfigActionName,
    string[],
  ][]) {
    stops.push(
      watch(
        () => keys.map((key) => [owner.readField(key), owner.isDirty(key), owner.secretDraft(key)]),
        () => invalidate(name),
        { deep: true, flush: 'sync' },
      ),
    );
  }
  // 同步观察每次草稿变更，编辑后改回原值也不能接受旧请求；自身回填保留成功反馈。
  stops.push(
    watch(
      () => [owner.readField('SALES_LIANDONG_TOKEN'), owner.secretDraft('SALES_LIANDONG_TOKEN')],
      () => {
        if (!isApplyingLiandongToken()) invalidate('liandongBrowserToken');
      },
      { deep: true, flush: 'sync' },
    ),
  );
  stops.push(
    watch(
      () => owner.saving.value,
      (saving) => {
        if (saving) invalidate('liandongBrowserToken');
      },
      { flush: 'sync' },
    ),
  );
  stops.push(
    owner.subscribeSaved((event) => {
      for (const [name, keys] of Object.entries(CONFIG_ACTION_CREDENTIAL_KEYS) as [
        ConfigActionName,
        string[],
      ][]) {
        if (keys.some((key) => event.keys.includes(key))) invalidate(name);
      }
      if (
        event.keys.some((key) => ['SUB2API_API_BASE', 'SUB2API_API_KEY', 'SUB2API_API_TIMEOUT'].includes(key))
      )
        invalidate('sub2apiGroups');
      if (event.keys.some((key) => key.startsWith('C2A_API_') || key.startsWith('C2A_MONITOR_')))
        invalidate('c2a');
      if (event.keys.some((key) => owner.field(key)?.group === '并发控制')) invalidate('concurrencyPreview');
      if (event.keys.includes('SALES_LIANDONG_TOKEN')) invalidate('liandongBrowserToken');
    }),
  );
  return stops;
}
