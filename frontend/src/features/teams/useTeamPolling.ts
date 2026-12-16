import {
  useVisibilityPolling,
  type UseVisibilityPollingHandle,
  type UseVisibilityPollingOptions,
} from '../../shared/useVisibilityPolling';

export type UseTeamPollingOptions = UseVisibilityPollingOptions;
export type UseTeamPollingHandle = UseVisibilityPollingHandle;

export function useTeamPolling(options: UseTeamPollingOptions): UseTeamPollingHandle {
  return useVisibilityPolling(options);
}
