import type { Ref } from 'vue';
import { ConfigApiError } from '../../api/config';
import { notifyToast, type NotifyFn, type ToastTone } from '../../shared/toast';
import { normalizeConfigReceipt } from './configState';
import type {
  ConfigDraftDependencies,
  ConfigField,
  ConfigFieldErrors,
  ConfigSavedEvent,
  ConfigSaveOutcome,
  ConfigSaveReceipt,
  ConfigUpdates,
  ConfigValue,
} from './contracts';
import { cloneDraftValue, type DraftEntry } from './configDraftValues';

export function formatSaveToast(saved: ConfigSaveReceipt): { message: string; tone: ToastTone } {
  const dbPart =
    saved.persistedDbRevision !== null ? `数据库保存版本 ${saved.persistedDbRevision}` : '数据库保存成功';
  const workerPart =
    saved.workerApplication.state === 'applied'
      ? 'Worker 已应用'
      : saved.workerApplication.state === 'error'
        ? 'Worker 应用异常'
        : saved.workerApplication.state === 'pending'
          ? 'Worker 等待应用'
          : 'Worker 应用状态待确认';
  const parts = ['配置已保存', dbPart, workerPart];
  if (saved.restartRequired.length) parts.push(`需重启：${saved.restartRequired.join('、')}`);
  const tone: ToastTone =
    saved.restartRequired.length || saved.workerApplication.state === 'error' ? 'warning' : 'success';
  return { message: parts.join(' · '), tone };
}

function applySavedSnapshotToFields(
  fields: readonly ConfigField[],
  snapshot: Map<string, DraftEntry>,
  savedSet: Set<string>,
): ConfigField[] {
  return fields.map((schema) => {
    const entry = snapshot.get(schema.key);
    if (!entry || !savedSet.has(schema.key)) return schema;
    return schema.secret
      ? {
          ...schema,
          value: '' as ConfigValue,
          configured: entry.secret?.mode !== 'clear',
          configured_value: '' as ConfigValue,
          published_effective_value: '' as ConfigValue,
        }
      : { ...schema, value: cloneDraftValue(entry.value), configured_value: cloneDraftValue(entry.value) };
  });
}

function filterCurrentValidationErrors(
  found: ConfigFieldErrors,
  snapshot: Map<string, DraftEntry>,
  generations: Map<string, number>,
): ConfigFieldErrors {
  return Object.fromEntries(
    Object.entries(found).filter(([key]) => {
      const submitted = snapshot.get(key);
      return !submitted || generations.get(key) === submitted.generation;
    }),
  );
}

export interface SaveExecutionContext {
  deps: ConfigDraftDependencies;
  fields: Ref<readonly ConfigField[]>;
  entries: Record<string, DraftEntry>;
  errors: ConfigFieldErrors;
  saving: Ref<boolean>;
  error: Ref<string>;
  receipt: Ref<ConfigSaveReceipt | null>;
  generations: Map<string, number>;
  listeners: Set<(event: ConfigSavedEvent) => void>;
  isDisposed(): boolean;
  bumpReadGeneration(): void;
  setSubmittedKeys(keys: Set<string>): void;
  validate(updates: ConfigUpdates): ConfigFieldErrors;
  showErrors(found: ConfigFieldErrors): void;
  refresh(options: { force?: boolean }): Promise<void>;
}

export async function executeConfigDraftSave(
  ctx: SaveExecutionContext,
  keys: readonly string[],
  options: { notify?: NotifyFn | false } = {},
): Promise<ConfigSaveOutcome> {
  if (ctx.isDisposed()) return { status: 'disposed' };
  if (ctx.saving.value) return { status: 'busy' };
  const snapshot = new Map<string, DraftEntry>();
  const updates: ConfigUpdates = {};
  for (const key of keys) {
    if (!ctx.entries[key]) continue;
    snapshot.set(key, cloneDraftValue(ctx.entries[key]!));
    updates[key] = cloneDraftValue(ctx.entries[key]!.value);
  }
  if (!snapshot.size) return { status: 'noop' };
  const invalid = ctx.validate(updates);
  if (Object.keys(invalid).length) {
    ctx.showErrors(invalid);
    return { status: 'validation-error', fields: invalid };
  }
  ctx.saving.value = true;
  ctx.error.value = '';
  ctx.setSubmittedKeys(new Set(snapshot.keys()));
  const emitToast = (message: string, tone: ToastTone) => {
    if (options.notify === false) return;
    notifyToast(message, { tone }, options.notify ?? ctx.deps.notify);
  };
  try {
    const response = await ctx.deps.api.save(updates);
    if (ctx.isDisposed()) return { status: 'disposed' };
    // Suppress any older GET before applying the authoritative save receipt.
    ctx.bumpReadGeneration();
    const saved = normalizeConfigReceipt(response, [...snapshot.keys()]);
    const savedSet = new Set(saved.savedKeys);
    ctx.fields.value = applySavedSnapshotToFields(ctx.fields.value, snapshot, savedSet);
    for (const [key, entry] of snapshot) {
      if (!savedSet.has(key)) continue;
      if (ctx.generations.get(key) === entry.generation) {
        delete ctx.entries[key];
        delete ctx.errors[key];
      }
    }
    ctx.deps.api.invalidate();
    ctx.receipt.value = saved;
    try {
      await ctx.refresh({ force: true });
    } catch {
      saved.refreshFailed = true;
      ctx.receipt.value = { ...saved };
    }
    if (!ctx.isDisposed()) {
      const toastSpec = formatSaveToast(saved);
      emitToast(toastSpec.message, toastSpec.tone);
      const event = {
        keys: saved.savedKeys,
        receipt: cloneDraftValue(saved),
        fields: cloneDraftValue(ctx.fields.value),
      };
      for (const callback of ctx.listeners) {
        try {
          callback(event);
        } catch {
          /* A consumer cannot turn committed persistence into a failed save. */
        }
      }
    }
    return { status: 'saved', receipt: cloneDraftValue(saved) };
  } catch (failure) {
    if (ctx.isDisposed()) return { status: 'disposed' };
    const found = failure instanceof ConfigApiError ? failure.fields : {};
    if (Object.keys(found).length) {
      const current = filterCurrentValidationErrors(found, snapshot, ctx.generations);
      ctx.showErrors(current);
      return { status: 'validation-error', fields: cloneDraftValue(current) };
    }
    const message = failure instanceof ConfigApiError ? failure.message : '配置保存失败，草稿已保留';
    ctx.error.value = message;
    emitToast(message, 'error');
    return { status: 'error' };
  } finally {
    ctx.saving.value = false;
    ctx.setSubmittedKeys(new Set());
  }
}
