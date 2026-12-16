import { computed, getCurrentScope, onScopeDispose, reactive, readonly, ref, shallowRef } from 'vue';
import { sanitizeConfigFields } from '../../api/config';
import type { NotifyFn } from '../../shared/toast';
import { validateConfigUpdates } from './configState';
import {
  cloneDraftValue,
  draftValuesEqual,
  resolveCompositeFieldValue,
  validateCompositeDrafts,
  type DraftEntry,
} from './configDraftValues';
import { executeConfigDraftSave } from './configDraftSave';
import type {
  ConfigCompositeDraft,
  ConfigDraftDependencies,
  ConfigDraftOwner,
  ConfigField,
  ConfigFieldErrors,
  ConfigSavedEvent,
  ConfigSaveOutcome,
  ConfigSaveReceipt,
  ConfigUpdates,
  ConfigValue,
  SecretDraft,
} from './contracts';

/** One owner for every configuration menu and action. No draft is persisted in browser storage. */
export function createConfigDraft(deps: ConfigDraftDependencies): ConfigDraftOwner {
  const fields = shallowRef<readonly ConfigField[]>(sanitizeConfigFields(deps.initialFields || []));
  const entries = reactive<Record<string, DraftEntry>>({});
  const errors = reactive<ConfigFieldErrors>({});
  const loading = ref(false),
    saving = ref(false),
    error = ref(''),
    refreshError = ref('');
  const receipt = ref<ConfigSaveReceipt | null>(null);
  const navigationTarget = ref<{ key: string; generation: number } | null>(null);
  const generations = new Map<string, number>();
  const listeners = new Set<(event: ConfigSavedEvent) => void>();
  const activeReads = new Set<AbortController>();
  let disposed = false,
    readGeneration = 0,
    navigationGeneration = 0;
  let initialPromise: Promise<void> | null = null;
  let submittedKeys = new Set<string>();
  const index = computed(() => new Map(fields.value.map((field) => [field.key, field])));
  const dirtyKeys = computed(() => Object.keys(entries));
  const dirtyCount = computed(() => dirtyKeys.value.length);
  const field = (key: string) => index.value.get(key);
  const nextGeneration = (key: string) => {
    const generation = (generations.get(key) || 0) + 1;
    generations.set(key, generation);
    return generation;
  };
  function readField(key: string, source: 'effective' | 'saved' = 'effective') {
    const value = source === 'effective' && entries[key] ? entries[key]!.value : field(key)?.value;
    return cloneDraftValue(value);
  }
  function requireField(key: string): ConfigField {
    const found = field(key);
    if (!found) throw new Error(`未知配置字段：${key}`);
    return found;
  }
  function secretDraft(key: string): SecretDraft {
    return cloneDraftValue(entries[key]?.secret || { mode: 'retain' });
  }
  function setSecret(key: string, draft: SecretDraft) {
    if (disposed) return;
    const schema = requireField(key);
    if (!schema.secret) throw new Error(`字段不是密钥：${key}`);
    const generation = nextGeneration(key);
    if (schema.group !== '并发控制') Object.keys(errors).forEach((errorKey) => delete errors[errorKey]);
    delete errors[key];
    if (draft.mode === 'retain') {
      delete entries[key];
      return;
    }
    const value =
      draft.mode === 'clear'
        ? schema.type === 'list_str_multiline'
          ? []
          : ''
        : cloneDraftValue(draft.value);
    entries[key] = { value, generation, secret: cloneDraftValue(draft) };
  }
  function setField(key: string, value: ConfigValue, options: { force?: boolean } = {}) {
    if (disposed) return;
    const schema = requireField(key);
    if (schema.group !== '并发控制') Object.keys(errors).forEach((errorKey) => delete errors[errorKey]);
    if (schema.secret) {
      const empty =
        value === null ||
        (typeof value === 'string' && value.trim() === '') ||
        (Array.isArray(value) && !value.length);
      setSecret(
        key,
        empty ? { mode: 'retain' } : { mode: 'set', value: cloneDraftValue(value) as string | string[] },
      );
      return;
    }
    const generation = nextGeneration(key);
    delete errors[key];
    const forced = !!options.force || !!entries[key]?.forced;
    if (!forced && !submittedKeys.has(key) && draftValuesEqual(value, schema.value)) {
      delete entries[key];
      return;
    }
    entries[key] = { value: cloneDraftValue(value), generation, forced };
  }
  function setComposite(key: string, draft: ConfigCompositeDraft) {
    if (disposed) return;
    const schema = requireField(key);
    const value = resolveCompositeFieldValue(key, draft);
    const generation = nextGeneration(key);
    if (schema.group !== '并发控制') Object.keys(errors).forEach((errorKey) => delete errors[errorKey]);
    delete errors[key];
    entries[key] = { value, generation, composite: cloneDraftValue(draft) };
  }
  function reset(keys: readonly string[] = dirtyKeys.value) {
    for (const key of keys) {
      nextGeneration(key);
      delete entries[key];
      delete errors[key];
    }
    error.value = '';
  }
  function navigateField(key: string) {
    navigationTarget.value = { key, generation: ++navigationGeneration };
    deps.onNavigateField?.(key);
  }
  async function refresh(options: { force?: boolean } = {}) {
    if (disposed) return;
    const generation = ++readGeneration;
    const controller = new AbortController();
    activeReads.add(controller);
    loading.value = true;
    try {
      const updated = await deps.api.getSchema({ ...options, signal: controller.signal });
      if (disposed || generation !== readGeneration || controller.signal.aborted) return;
      fields.value = sanitizeConfigFields(updated);
      refreshError.value = '';
    } catch (failure) {
      if (!disposed && generation === readGeneration && !controller.signal.aborted) {
        refreshError.value = '配置读取失败，当前草稿已保留';
        throw failure;
      }
    } finally {
      activeReads.delete(controller);
      if (generation === readGeneration) loading.value = false;
    }
  }
  async function initialize() {
    if (disposed || fields.value.length) return;
    if (!initialPromise)
      initialPromise = refresh().finally(() => {
        initialPromise = null;
      });
    return initialPromise;
  }
  function validate(updates: ConfigUpdates): ConfigFieldErrors {
    return {
      ...validateConfigUpdates(updates, fields.value),
      ...deps.validate?.(updates, fields.value),
      ...validateCompositeDrafts(updates, entries),
    };
  }
  function showErrors(found: ConfigFieldErrors) {
    Object.assign(errors, found);
    const first = Object.keys(found)[0];
    if (first) navigateField(first);
  }
  const saveContext = {
    deps,
    fields,
    entries,
    errors,
    saving,
    error,
    receipt,
    generations,
    listeners,
    isDisposed: () => disposed,
    bumpReadGeneration: () => {
      readGeneration++;
    },
    setSubmittedKeys: (keys: Set<string>) => {
      submittedKeys = keys;
    },
    validate,
    showErrors,
    refresh,
  };
  function save(
    keys: readonly string[],
    options: { notify?: NotifyFn | false } = {},
  ): Promise<ConfigSaveOutcome> {
    return executeConfigDraftSave(saveContext, keys, options);
  }
  async function saveSubset(keysOrUpdates: readonly string[] | ConfigUpdates): Promise<ConfigSaveOutcome> {
    if (disposed) return { status: 'disposed' };
    if (saving.value) return { status: 'busy' };
    if (Array.isArray(keysOrUpdates)) return save(keysOrUpdates, { notify: false });
    for (const [key, value] of Object.entries(keysOrUpdates)) setField(key, value, { force: true });
    return save(Object.keys(keysOrUpdates), { notify: false });
  }
  function dispose() {
    disposed = true;
    readGeneration++;
    for (const read of activeReads) read.abort();
    activeReads.clear();
    listeners.clear();
    for (const key of Object.keys(entries)) delete entries[key];
    loading.value = false;
  }
  return {
    fields,
    dirtyKeys,
    dirtyCount,
    fieldErrors: readonly(errors),
    loading,
    saving,
    error,
    refreshError,
    receipt,
    navigationTarget,
    field,
    readField,
    isDirty: (key) => Boolean(entries[key]),
    secretDraft,
    readComposite: (key) => cloneDraftValue(entries[key]?.composite),
    setField,
    setSecret,
    clearSecret: (key) => setSecret(key, { mode: 'clear' }),
    setComposite,
    reset,
    initialize,
    refresh,
    saveAll: (options?: { notify?: NotifyFn | false }) => save(dirtyKeys.value, options),
    saveSubset,
    navigateField,
    subscribeSaved(callback) {
      listeners.add(callback);
      return () => listeners.delete(callback);
    },
    dispose,
  };
}

export function useConfigDraft(deps: ConfigDraftDependencies): ConfigDraftOwner {
  const owner = createConfigDraft(deps);
  if (getCurrentScope()) onScopeDispose(owner.dispose);
  return owner;
}
