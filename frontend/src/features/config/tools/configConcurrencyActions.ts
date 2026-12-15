import { configToolRequests } from '../../../api/config/tools';
import type { ConfigDraftOwner } from '../contracts';
import type { ConfigActionDependencies } from './configActionContracts';
import type { ConfigActionRuntime } from './useConfigActionState';
import { record, text, list, count } from './configActionValues';

export function createConfigConcurrencyActions(
  owner: ConfigDraftOwner,
  dependencies: ConfigActionDependencies,
  runtime: ConfigActionRuntime,
) {
  const { states, run, emitToast } = runtime;
  function loadConcurrencyPreview(options: { silent?: boolean } = {}) {
    return run('concurrencyPreview', ...configToolRequests.concurrencyPreview(), {
      silent: Boolean(options.silent),
      inlineError: true,
      apply: (response) => {
        states.concurrencyPreview.snapshot = response;
        if (!options.silent) states.concurrencyPreview.text = '迁移预览已刷新';
        return 'success';
      },
      error: () => '迁移预览暂不可用，请刷新重试。',
    });
  }
  async function refreshConcurrency(options: { details?: boolean; silent?: boolean } = {}) {
    const preview = states.concurrencyPreview.snapshot
      ? Promise.resolve()
      : loadConcurrencyPreview({ silent: true });
    await Promise.all([
      preview,
      run('concurrency', ...configToolRequests.concurrency(options.details), {
        silent: Boolean(options.silent),
        apply: (response) => {
          states.concurrency.snapshot = response;
          const global = record(response.global);
          states.concurrency.text = `当前占用 ${global.occupied ?? 0} / ${global.limit ?? '—'}${global.draining ? '，等待现有任务结束' : ''}；预约 ${global.reserved ?? 0} · 执行 ${global.executing ?? 0} · 清理 ${global.cleaning ?? 0} · 调试保留 ${global.debug_hold ?? 0}；排队 ${response.queued ?? 0}`;
          return 'info';
        },
        error: () => '状态读取失败，请重试；显示的数据为上次观察结果。',
      }),
    ]);
  }
  function applyConcurrencyPreview(): string[] {
    if (runtime.disposed) return [];
    const changed: string[] = [];
    for (const [key, proposed] of Object.entries(
      record(states.concurrencyPreview.snapshot?.proposed_values),
    )) {
      const field = owner.field(key);
      if (
        !field ||
        field.group !== '并发控制' ||
        field.type !== 'int' ||
        owner.isDirty(key) ||
        !count(proposed) ||
        Number(proposed) <= 0
      )
        continue;
      owner.setField(key, Number(proposed), { force: true });
      changed.push(key);
    }
    const message = changed.length
      ? '迁移建议已填入草稿；核对全局和各类型上限后点击保存。'
      : '没有可填入的迁移建议，或相关字段已有未保存修改。';
    states.concurrencyPreview.text = message;
    emitToast(message, changed.length ? 'success' : 'warning');
    return changed;
  }
  function locateConcurrencyTasks(key: string) {
    if (runtime.disposed) return;
    if (key.startsWith('REGISTRATION_')) {
      dependencies.onNavigateTasks?.({ registration: true });
      return;
    }
    const type = list(states.concurrency.snapshot?.types)
      .map(record)
      .find((item) => item.config_key === key || item.key === key);
    const types = type
      ? list(type.task_types).length
        ? list(type.task_types).map((item) => text(item))
        : [text(type.key)]
      : [];
    dependencies.onNavigateTasks?.({ types: [...new Set(types.filter(Boolean))] });
  }
  return { refreshConcurrency, loadConcurrencyPreview, applyConcurrencyPreview, locateConcurrencyTasks };
}
