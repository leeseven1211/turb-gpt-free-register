import { computed, shallowRef, type Ref } from 'vue';
import type { OperationRun, OperationTask } from '../../../api/tasks';
import { optionalTaskId, sameTaskId, type TaskId } from '../../../api/taskIds';
import { object } from './model';

export interface DetailLocation {
  taskId: TaskId;
  runId: TaskId | null;
  filter: string | null;
}
interface DetailState {
  task: Ref<OperationTask | null>;
  taskId: Ref<TaskId | null>;
  runId: Ref<TaskId | null>;
  selectedRun: Ref<OperationRun | undefined>;
  stepFilter: Ref<string | null>;
}

function identifier(value: unknown): TaskId | null {
  try {
    return optionalTaskId(value);
  } catch {
    return null;
  }
}

/** Team 子任务导航保留进入时的主运行，历史引用缺失时不改用最新运行。 */
export function useTaskDetailNavigation(detail: DetailState) {
  const origin = shallowRef<DetailLocation | null>(null);
  const returnLocation = computed<DetailLocation | null>(() => {
    if (origin.value) return origin.value;
    const task = detail.task.value;
    if (task?.source_system !== 'team_management') return null;
    const parentId = identifier(task.parent_task_id || task.parent?.id);
    if (!parentId || sameTaskId(parentId, task.id)) return null;
    const data = object(detail.selectedRun.value?.data);
    const parentRunId = sameTaskId(data.parent_task_id, parentId) ? identifier(data.parent_run_id) : null;
    const coordinatorRunId = sameTaskId(data.coordinator_task_id, parentId)
      ? identifier(data.coordinator_run_id)
      : null;
    return { taskId: parentId, runId: parentRunId || coordinatorRunId, filter: null };
  });

  function rememberCurrent() {
    if (origin.value || detail.task.value?.source_system !== 'team_management' || !detail.taskId.value)
      return;
    origin.value = {
      taskId: detail.taskId.value,
      runId: detail.runId.value,
      filter: detail.stepFilter.value,
    };
  }
  function reset() {
    origin.value = null;
  }
  return { returnLocation, rememberCurrent, reset };
}
