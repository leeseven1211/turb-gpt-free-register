import { computed, type ComputedRef, type Ref, type ShallowRef } from 'vue';
import {
  bulkId,
  type BulkDetailDependencies,
  type BulkNavigation,
  type BulkPageData,
  type BulkRecord,
} from './contracts';
import type { AccountQuerySpec } from '../accounts/queryAdapter';
import { object, operationKey, targetId } from './bulkDetailPresentation';
import { errorMessage, retryStates, type BulkConfirmation } from './bulkDetailTypes';
import type { BulkDetailRequestTracker } from './useBulkDetailRequests';

export function useBulkDetailActions(options: {
  deps: BulkDetailDependencies;
  navigation: Ref<BulkNavigation>;
  targetQuery: Ref<string>;
  setTargetQueryValue: (value: string) => void;
  visible: Ref<boolean>;
  detail: ShallowRef<BulkRecord | null>;
  targets: ShallowRef<BulkPageData | null>;
  selected: Ref<Set<string>>;
  previousCursors: Ref<string[]>;
  pendingRound: Ref<string | null>;
  targetsLoading: Ref<boolean>;
  writing: Ref<boolean>;
  confirmation: ShallowRef<BulkConfirmation | null>;
  counts: ComputedRef<Record<string, number>>;
  controlState: ComputedRef<BulkRecord>;
  ended: ComputedRef<boolean>;
  paused: ComputedRef<boolean>;
  navigationKey: () => string;
  requests: BulkDetailRequestTracker;
  refresh: (force?: boolean) => Promise<void>;
}) {
  const {
    deps,
    navigation,
    visible,
    detail,
    targets,
    selected,
    previousCursors,
    pendingRound,
    targetsLoading,
    writing,
    confirmation,
    counts,
    controlState,
    ended,
    paused,
    requests,
  } = options;

  const hasPrevious = computed(() => previousCursors.value.length > 0);
  const nextCursor = computed(() =>
    targets.value?.page?.has_more ? targets.value.page.next_cursor || null : null,
  );

  function controlDisabled(action: string) {
    if (!detail.value || writing.value || confirmation.value || ended.value || controlState.value.pending)
      return true;
    if (action === 'pause') return paused.value;
    if (action === 'resume') return !paused.value;
    return object(detail.value.capabilities || object(detail.value.operation).capabilities)[action] === false;
  }

  function change(extra: Partial<BulkNavigation>, keepHistory = false) {
    if (!keepHistory) previousCursors.value = [];
    navigation.value = { ...navigation.value, ...extra };
    deps.callbacks.updateNavigation(extra);
  }

  async function next() {
    if (!nextCursor.value || targetsLoading.value) return;
    previousCursors.value.push(navigation.value.cursor || '');
    change({ cursor: nextCursor.value }, true);
  }

  async function previous() {
    if (!hasPrevious.value || targetsLoading.value) return;
    change({ cursor: previousCursors.value.pop() || '' }, true);
  }

  async function first() {
    change({ cursor: '' });
  }

  async function setFilter(state: string) {
    change({ result_state: state, cursor: '' });
  }

  async function setRound(id: string) {
    change({ round_id: id === 'current' ? '' : bulkId(id), cursor: '' });
  }

  function setTargetQuery(value: string) {
    const next = value.trim();
    if (next === options.targetQuery.value) return;
    previousCursors.value = [];
    clearSelection();
    if (navigation.value.cursor) {
      options.setTargetQueryValue(next);
      change({ cursor: '' });
      return;
    }
    options.setTargetQueryValue(next);
  }

  function toggleTarget(id: string, checked: boolean) {
    const nextSelected = new Set(selected.value);
    if (checked) nextSelected.add(bulkId(id));
    else nextSelected.delete(id);
    selected.value = nextSelected;
  }

  function selectPage(checked: boolean) {
    for (const row of targets.value?.items || []) toggleTarget(targetId(row), checked);
  }

  function clearSelection() {
    selected.value = new Set();
  }

  function retryCount(choice: string) {
    return (choice === 'unsuccessful' ? retryStates : [choice]).reduce(
      (total, state) => total + (counts.value[state] || 0),
      0,
    );
  }

  function cancelConfirmation() {
    confirmation.value = null;
  }

  async function execute(intent: BulkConfirmation) {
    if (
      writing.value ||
      requests.isDisposed() ||
      !visible.value ||
      navigation.value.view !== 'detail' ||
      intent.navigationKey !== options.navigationKey()
    )
      return;
    writing.value = true;
    confirmation.value = null;
    try {
      const result = await deps.intents.submit<BulkRecord>(intent.intentScope, intent.path, intent.body);
      deps.callbacks.notify(
        intent.kind === 'retry'
          ? '重跑已受理，正在按固定时点的结果准备新轮次。'
          : '控制请求已受理，正在读取批次最新状态。',
      );
      if (requests.isDisposed() || intent.navigationKey !== options.navigationKey()) return;
      if (intent.kind === 'retry') {
        pendingRound.value = bulkId(result.round_id || result.id);
        clearSelection();
      }
      await options.refresh(true);
    } catch (cause) {
      if (!requests.isDisposed() && intent.navigationKey === options.navigationKey()) {
        const msg = errorMessage(cause);
        deps.callbacks.notify(
          /失败|错误/.test(msg) ? msg : `${intent.kind === 'retry' ? '重跑失败' : '操作失败'}：${msg}`,
        );
        const code = object(cause).code;
        if (['control_revision_conflict', 'control_revision_changed'].includes(String(code)))
          await options.refresh(true);
      }
    } finally {
      writing.value = false;
    }
  }

  async function confirm() {
    const intent = confirmation.value;
    if (intent) await execute(intent);
  }

  async function retry(choice: string) {
    if (!detail.value || writing.value || confirmation.value) return;
    const checked = choice === 'selected';
    if (!checked && choice !== 'unsuccessful' && !retryStates.includes(choice)) return;
    const ids = checked ? [...selected.value] : [],
      amount = checked ? ids.length : retryCount(choice);
    if (!amount) return;
    const batch = bulkId(navigation.value.batch_id),
      round = navigation.value.round_id ? bulkId(navigation.value.round_id) : null;
    const intent: BulkConfirmation = {
      title: '确认重跑',
      description: `将在当前批次下新建一轮，重跑 ${amount} 个账号；不会覆盖历史轮次。`,
      label: `重跑 ${amount} 个`,
      count: amount,
      scopeLabel: round ? '当前轮' : '当前结果',
      path: `/batches/${batch}/rounds`,
      intentScope: `retry:${batch}`,
      navigationKey: options.navigationKey(),
      kind: 'retry',
      body: {
        source: {
          view: round ? 'round' : 'current',
          round_id: round,
          observed_summary_revision: detail.value.summary_revision,
          observed_target_count: amount,
        },
        selection: checked
          ? { kind: 'targets', target_ids: ids }
          : { kind: 'result_filter', states: choice === 'unsuccessful' ? [...retryStates] : [choice] },
        retry_mode: 'automatic',
      },
    };
    if (amount >= 10 || choice === 'unsuccessful') confirmation.value = intent;
    else await execute(intent);
  }

  async function control(action: string) {
    if (
      !['pause', 'resume', 'cancel_not_started', 'request_stop'].includes(action) ||
      controlDisabled(action)
    )
      return;
    const reversible = ['pause', 'resume'].includes(action),
      stop = action === 'request_stop',
      batch = bulkId(navigation.value.batch_id),
      round = navigation.value.round_id ? bulkId(navigation.value.round_id) : null;
    const amount = (
      stop ? ['running', 'waiting'] : ['pending_submit', 'waiting_account', 'queued', 'waiting']
    ).reduce((total, key) => total + (counts.value[key] || 0), 0);
    const intent: BulkConfirmation = {
      title: stop ? '停止正在执行' : '取消排队账号',
      description: stop
        ? '已开始执行的账号会收到协作停止请求，正在收尾的步骤会完成，不会立即强制中断。'
        : '尚未开始的目标会取消；已开始账号链的必要步骤会继续收尾。',
      label: stop ? '停止执行' : '取消排队',
      count: amount,
      scopeLabel: !reversible && round ? '当前轮' : '整个批次',
      path: `/batches/${batch}/control`,
      intentScope: `control:${batch}:${action}`,
      navigationKey: options.navigationKey(),
      kind: 'control',
      body: {
        action,
        expected_control_revision: controlState.value.revision ?? detail.value?.control_revision,
        scope: !reversible && round ? { kind: 'round', round_id: round } : { kind: 'batch' },
      },
    };
    if (reversible) await execute(intent);
    else confirmation.value = intent;
  }

  function copyBatch(fixed: boolean) {
    if (!detail.value) return;
    const query =
      object(detail.value.selection_summary).query ||
      detail.value.query_spec ||
      object(detail.value.selection).query_spec;
    if (!fixed && !query) return;
    deps.callbacks.copyBatch?.(
      (query || {}) as AccountQuerySpec,
      fixed
        ? { kind: 'batch_targets', batch_id: bulkId(navigation.value.batch_id), selection: { kind: 'all' } }
        : null,
      operationKey(detail.value),
    );
  }

  return {
    hasPrevious,
    nextCursor,
    controlDisabled,
    next,
    previous,
    first,
    setFilter,
    setRound,
    setTargetQuery,
    toggleTarget,
    selectPage,
    clearSelection,
    retryCount,
    retry,
    control,
    confirm,
    cancelConfirmation,
    copyBatch,
  };
}
