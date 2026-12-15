import { computed, nextTick, ref, shallowRef, type ComputedRef, type Ref } from 'vue';
import type BulkCreate from './BulkCreate.vue';
import {
  bulkId,
  findPendingBulkIntent,
  type BulkDraft,
  type BulkIntentRecord,
  type BulkNavigation,
  type BulkPageDependencies,
  type BulkRecord,
} from './contracts';
import type { AccountQuerySpec } from '../accounts/queryAdapter';

export type AccountSnapshot = {
  ids: readonly (string | number)[];
  query: AccountQuerySpec;
  name?: string;
};

export function useBulkShellRecovery(options: {
  deps: BulkPageDependencies;
  visible: ComputedRef<boolean>;
  create: Ref<InstanceType<typeof BulkCreate> | null>;
  pendingRevision: Ref<number>;
  epoch: () => number;
  isDisposed: () => boolean;
  navigate: (
    view: BulkNavigation['view'],
    extra?: Partial<BulkNavigation>,
    report?: boolean,
  ) => Promise<void>;
  notify: (message: string) => void;
}) {
  const { deps, visible, create, pendingRevision, epoch, isDisposed, navigate, notify } = options;
  const recovering = ref(false);
  const seed = shallowRef<BulkDraft | null>(null);

  const pending = computed(() => {
    void pendingRevision.value;
    try {
      return deps.intents.pending();
    } catch {
      return [];
    }
  });

  async function openDraft(
    query: AccountQuerySpec,
    source: BulkRecord | null,
    operationKey = 'plan_check',
    name = '',
  ) {
    const frozen = JSON.parse(JSON.stringify({ query, source })) as {
      query: AccountQuerySpec;
      source: BulkRecord | null;
    };
    seed.value = {
      name: String(name || ''),
      operation_key: operationKey,
      query: { ...frozen.query, limit: null },
      source: frozen.source,
      parameters: {},
      max_concurrency: 10,
    };
    await navigate('create');
  }

  async function fromAccounts(selected = false, operationKey = 'plan_check', snapshot?: AccountSnapshot) {
    if (!snapshot) {
      notify('账号范围未就绪，请返回账号页重试');
      return;
    }
    const ids = selected
      ? snapshot.ids.map((value) =>
          bulkId(typeof value === 'number' && Number.isSafeInteger(value) ? String(value) : value),
        )
      : [];
    if (selected && !ids.length) {
      notify('请先选择账号');
      return;
    }
    await openDraft(
      snapshot.query,
      selected ? { kind: 'ids', entity: 'account', ids } : null,
      operationKey,
      snapshot.name,
    );
  }

  async function newBatch() {
    await openDraft(deps.adapter.normalize(), null);
  }

  async function restoreSelectionRequest(body: BulkRecord, result: BulkRecord) {
    await nextTick();
    create.value?.restoreSelectionRequest(body, result);
  }

  async function recover(selected?: BulkIntentRecord) {
    if (recovering.value) return;
    recovering.value = true;
    const ticket = epoch();
    try {
      const saved = findPendingBulkIntent(deps.intents, selected);
      if (!saved) return;
      const result = await deps.intents.recover(saved);
      if (isDisposed() || ticket !== epoch() || !visible.value) {
        const id = result.id || result.batch_id || result.round_id;
        notify(
          saved.path === '/batches'
            ? `原批次 #${bulkId(id)} 已创建`
            : `原请求回执已找回${id ? '，编号 #' + String(id) : ''}。`,
        );
        return;
      }
      if (saved.path === '/selections') {
        seed.value = null;
        await restoreSelectionRequest(saved.body, result);
        await navigate('create');
        notify('已找回原账号范围，新批次使用配置页已保存的设置。');
      } else if (saved.path === '/batches') {
        try {
          deps.storage.removeItem('turb_bulk_selection_v1');
        } catch {
          /* The accepted receipt is authoritative even when local cleanup is unavailable. */
        }
        await navigate('detail', { batch_id: bulkId(result.id || result.batch_id) });
      } else {
        const match = saved.path.match(/^\/batches\/([1-9]\d*)\//);
        if (match) await navigate('detail', { batch_id: match[1] });
        notify('原请求回执已找回。');
      }
    } catch (cause) {
      const msg = cause instanceof Error ? cause.message : String(cause);
      deps.callbacks.notify(/失败|错误/.test(msg) ? msg : `找回请求失败：${msg}`);
    } finally {
      recovering.value = false;
      pendingRevision.value++;
    }
  }

  return {
    seed,
    recovering,
    pending,
    openDraft,
    fromAccounts,
    newBatch,
    restoreSelectionRequest,
    recover,
  };
}
