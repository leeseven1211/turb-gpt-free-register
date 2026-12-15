import type { BulkRecord } from './contracts';

export interface BulkConfirmation {
  title: string;
  description: string;
  label: string;
  count: number;
  scopeLabel: string;
  path: string;
  intentScope: string;
  body: BulkRecord;
  navigationKey: string;
  kind: 'retry' | 'control';
}

export const retryStates = ['failed', 'partial_success', 'not_executed', 'cancelled'];

export function errorMessage(cause: unknown) {
  return cause instanceof Error ? cause.message : String(cause);
}
