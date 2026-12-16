import type { Ref } from 'vue';
import type { TaskId } from '../../../api/tasks';

/** 详情 owner 提供同一 Task/Run 会话及取消边界，各读取窗口持有自己的请求状态。 */
export interface DetailReadContext {
  taskId: Ref<TaskId | null>;
  runId: Ref<TaskId | null>;
  canRead(): boolean;
  version(): number;
  current(version: number): boolean;
  signal(): AbortSignal;
}

export type EventReadMode = 'tail' | 'start' | 'next' | 'incremental';

export const detailReadMessage = (error: unknown): string =>
  error instanceof Error ? error.message : '读取失败，请重试';
