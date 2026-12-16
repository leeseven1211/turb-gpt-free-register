import { computed, ref } from 'vue';
import { tasksApi, type OperationTask, type TaskAction, type TaskId } from '../../api/tasks';
import { BulkMutationPendingError } from '../../api/bulkMutations';
import { confirmDialog } from '../../shared/dialogService';
import { eligible, isActive, record } from './presentation';
import type { useTaskList } from './useTaskList';

interface TaskActionDeps {
  list: ReturnType<typeof useTaskList>;
  refresh: () => Promise<void>;
  changed: () => void;
  notify: (message: string) => void;
  confirm?: (message: string) => boolean | Promise<boolean>;
}

/** 命令沿用原接口和回执规则，与列表查询调度分开维护。 */
export function useTaskActions({ list, refresh, changed, notify, confirm = confirmDialog }: TaskActionDeps) {
  const { items, selected } = list;
  const busy = ref(false);
  const skipped = ref<{ id: TaskId; message: string }[]>([]);
  const selectedRows = computed(() => items.value.filter((task) => selected.value.has(task.id)));
  const counts = computed(() =>
    Object.fromEntries(
      (['retry', 'cancel', 'terminate', 'delete'] as TaskAction[]).map((action) => [
        action,
        selectedRows.value.filter((task) => eligible(task, action)).length,
      ]),
    ),
  );
  const labels: Record<TaskAction, string> = {
    retry: '重跑',
    cancel: '取消排队',
    terminate: '终止运行',
    delete: '删除',
  };
  async function action(task: OperationTask, action: TaskAction) {
    if (busy.value) return;
    if (action === 'delete' && isActive(task)) return;
    if (action !== 'retry') {
      const text =
        action === 'delete'
          ? `确定删除任务 #${task.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。`
          : task.status === 'queued'
            ? `确定取消排队中的任务 #${task.id}？`
            : `确定终止任务 #${task.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
      if (!(await confirm(text))) return;
    }
    busy.value = true;
    skipped.value = [];
    try {
      const result = await tasksApi.action(task.id, action);
      const response = record(result.data || result);
      const msg =
        action === 'retry'
          ? response.round_id || response.bulk_round_id
            ? '重跑已受理，已创建所属批次的新轮次'
            : '任务已重新入队'
          : action === 'delete'
            ? '任务已删除'
            : result.state === 'cancelled'
              ? '任务已取消'
              : '任务已终止，原请求证据已保留';
      notify(msg);
      selected.value.delete(task.id);
      await refresh();
      changed();
    } catch (cause) {
      notify(`${labels[action]}失败：${cause instanceof Error ? cause.message : String(cause)}`);
    } finally {
      busy.value = false;
    }
  }
  async function bulk(action: TaskAction) {
    if (busy.value) return;
    const targets = selectedRows.value.filter((task) => eligible(task, action));
    if (!targets.length) return;
    const help =
      action === 'retry'
        ? '原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。'
        : action === 'cancel'
          ? '只取消尚未开始的排队任务。'
          : action === 'delete'
            ? '任务会从任务中心隐藏，历史审计记录仍会保留。'
            : '运行中的任务会立即收口，已发出的远端请求证据会保留。';
    if (!(await confirm(`确定${labels[action]}选中的 ${targets.length} 个任务吗？\n\n${help}`))) return;
    busy.value = true;
    skipped.value = [];
    try {
      const ids = targets.map((task) => task.id);
      const result =
        action === 'terminate'
          ? await tasksApi.bulk(action, ids, {
              onAccepted: (receipt) => {
                notify(`终止请求已受理，正在等待结果（命令 ${receipt.command_id}）`);
              },
            })
          : await tasksApi.bulk(action, ids);
      const accepted = Array.isArray(result.accepted) ? result.accepted : [];
      skipped.value = (result.skipped || []).map((item) => ({
        id: item.task_id,
        message: item.error || item.message || '操作未接受',
      }));
      const acceptedCount = Number(result.accepted_count ?? accepted.length);
      let msg = '';
      if (action === 'cancel') {
        const cancelled = accepted.filter((item) => item.state === 'cancelled').length;
        const cancelling = accepted.filter((item) => item.state === 'cancelling').length;
        msg = `已取消 ${cancelled} 个，取消中 ${cancelling} 个${acceptedCount - cancelled - cancelling > 0 ? `，已受理 ${acceptedCount - cancelled - cancelling} 个` : ''}`;
      } else {
        msg = `已${labels[action]} ${acceptedCount} 个`;
      }
      const acceptedIds = new Set(accepted.map((item) => String(item.task_id)));
      selected.value = new Set([...selected.value].filter((id) => !acceptedIds.has(String(id))));
      if (skipped.value.length) msg += `，跳过 ${skipped.value.length} 个`;
      notify(msg);
      await refresh();
      changed();
    } catch (cause) {
      notify(
        cause instanceof BulkMutationPendingError
          ? cause.message
          : `${labels[action]}失败：${cause instanceof Error ? cause.message : String(cause)}`,
      );
    } finally {
      busy.value = false;
    }
  }
  return { busy, skipped, selectedRows, counts, labels, action, bulk };
}
