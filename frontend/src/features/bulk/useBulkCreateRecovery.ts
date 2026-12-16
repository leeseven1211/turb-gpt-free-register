import type { Ref } from 'vue';
import {
  bulkId,
  findPendingBulkIntent,
  type BulkCreateDependencies,
  type BulkIntentRecord,
  type BulkRecord,
} from './contracts';
import { defaultBulkDraft, record, type Selection } from './bulkCreatePresentation';
import type { BulkCreateRuntime } from './useBulkCreateDraft';

export function useBulkCreateRecovery(options: {
  deps: BulkCreateDependencies;
  selection: Ref<Selection | null>;
  creating: Ref<boolean>;
  recovering: Ref<boolean>;
  pendingRevision: Ref<number>;
  runtime: BulkCreateRuntime;
  clearError: () => void;
  report: (value: unknown, prefix?: string) => void;
  saveSelection: () => void;
  restoreDraft: (raw: unknown, saved: unknown) => void;
  invalidate: () => void;
  isVisible: () => boolean;
}) {
  const { deps, selection, creating, recovering, pendingRevision, runtime } = options;

  function restoreSelectionRequest(body: BulkRecord, result: BulkRecord) {
    const source = record(body.source),
      op = record(body.operation),
      query = source.kind === 'query' ? record(source.query) : {};
    const recovered = {
      ...defaultBulkDraft(deps.adapter),
      operation_key: String(op.key || 'plan_check'),
      query,
      source: source.kind === 'query' ? null : source,
    };
    options.invalidate();
    options.restoreDraft(recovered, {
      ...result,
      request_parameters: record(body.parameters),
      config_revision: body.expected_config_revision,
    });
  }

  async function recover(selected?: BulkIntentRecord) {
    if (recovering.value || creating.value || runtime.disposed) return;
    recovering.value = true;
    options.clearError();
    const currentEpoch = runtime.epoch;
    try {
      const saved = findPendingBulkIntent(deps.intents, selected);
      if (!saved) return;
      const result = await deps.intents.recover(saved);
      if (runtime.disposed || currentEpoch !== runtime.epoch || !options.isVisible()) {
        deps.callbacks.notify(
          saved.path === '/batches'
            ? `原批次 #${bulkId(result.id || result.batch_id)} 已创建`
            : '原请求回执已找回，当前草稿保留。',
        );
        return;
      }
      if (saved.path === '/selections') {
        restoreSelectionRequest(saved.body, result);
        deps.callbacks.navigate('create');
        deps.callbacks.notify('已找回原账号范围，新批次使用配置页已保存的设置。');
      } else if (saved.path === '/batches') {
        selection.value = null;
        options.saveSelection();
        deps.callbacks.navigate('detail', { batch_id: bulkId(result.id || result.batch_id) });
      } else {
        const match = saved.path.match(/^\/batches\/(\d+)\//);
        if (match) deps.callbacks.navigate('detail', { batch_id: bulkId(match[1]) });
        deps.callbacks.notify('原请求回执已找回。');
      }
    } catch (failure) {
      options.report(failure, '找回请求失败：');
    } finally {
      recovering.value = false;
      pendingRevision.value++;
    }
  }

  return { restoreSelectionRequest, recover };
}
