import type {
  DiagnosticActionFact,
  DiagnosticLocation,
  OperationTask,
  TaskDiagnostic,
} from '../../api/tasks';
import { ensureDiagnosticLabels, getDiagnosticLabels } from '../../shared/diagnosticLabels';

function loadedCatalog() {
  const catalog = getDiagnosticLabels();
  if (!catalog) void ensureDiagnosticLabels().catch(() => {});
  return catalog;
}

export const diagnosticCategoryLabels: Record<string, string> = new Proxy({} as Record<string, string>, {
  get(_target, prop) {
    if (typeof prop !== 'string') return undefined;
    const labels = loadedCatalog()?.categoryLabels;
    return labels && Object.hasOwn(labels, prop) ? labels[prop] : undefined;
  },
  ownKeys() {
    return Reflect.ownKeys(loadedCatalog()?.categoryLabels ?? {});
  },
  getOwnPropertyDescriptor(_target, prop) {
    if (typeof prop !== 'string') return undefined;
    const labels = loadedCatalog()?.categoryLabels;
    if (!labels || !Object.hasOwn(labels, prop)) return undefined;
    return { configurable: true, enumerable: true, value: labels[prop] };
  },
});

export function reasonLabel(code: string): string {
  const catalog = loadedCatalog();
  const labels = catalog?.reasonLabels;
  return (
    (labels && Object.hasOwn(labels, code) ? labels[code] : undefined) || catalog?.fallback || '失败诊断缺失'
  );
}
export function operationLabel(operation: string): string {
  const labels = loadedCatalog()?.operationLabels;
  return (labels && Object.hasOwn(labels, operation) ? labels[operation] : undefined) || '';
}
export function diagnosticLocation(
  location: DiagnosticLocation | null | undefined,
  stageLabel: (value: string) => string,
): string {
  if (!location) return '';
  const step = location.step_id ? stageLabel(location.step_id) : '';
  const operation = location.operation ? operationLabel(location.operation) : '';
  const stage = location.stage ? stageLabel(location.stage) : '';
  return [step || stage, operation || (stage !== step ? stage : '')]
    .filter((value, index, values) => value && values.indexOf(value) === index)
    .join(' · ');
}
export function actionFacts(action: DiagnosticActionFact): { axis: string; text: string }[] {
  return [
    {
      axis: '提交',
      text: {
        not_submitted: action.operation === 'mfa_activate' ? '本次未提交新配置' : '本次未提交',
        submitted: '已提交',
        unobserved: '提交情况未记录',
      }[action.submission],
    },
    {
      axis: '响应',
      text: {
        received: '已收到响应',
        not_received: '未收到响应',
        unobserved: '响应情况未记录',
        not_applicable: '不适用',
      }[action.response],
    },
    {
      axis: '远端结果',
      text: {
        confirmed_success: '已确认成功',
        confirmed_failure: '已确认失败',
        unconfirmed: '结果待确认',
        not_applicable: '不适用',
      }[action.business_result],
    },
    {
      axis: '本地保存',
      text: {
        saved: '已保存',
        save_failed: '保存失败',
        not_attempted: '未执行保存',
        unobserved: '保存情况未记录',
        not_applicable: '不适用',
      }[action.local_result],
    },
  ];
}
export function diagnosticFacts(diagnostic: TaskDiagnostic): string[] {
  return [
    ...new Set(
      diagnostic.actions.flatMap((action) =>
        actionFacts(action)
          .filter(
            (fact) => !['不适用', '提交情况未记录', '响应情况未记录', '保存情况未记录'].includes(fact.text),
          )
          .map((fact) => (fact.axis === '远端结果' ? `远端${fact.text}` : fact.text)),
      ),
    ),
  ];
}
export function diagnosticSummary(
  task: OperationTask,
): { label: string; secondary?: string; tone: 'danger' | 'warning' | 'neutral' } | null {
  if (
    ['queued', 'pending', 'running', 'waiting', 'stopping', 'cancelling', 'settling'].includes(
      String(task.status),
    )
  )
    return null;
  if (task.diagnostic_state === 'stale')
    return { label: '诊断已过期', secondary: '来源已变化，待重新核对', tone: 'warning' };
  if (task.diagnostic_state !== 'ready' || !task.diagnostic) return null;
  const diagnostic = task.diagnostic;
  if (!diagnostic.primary) {
    if (diagnostic.issues.length)
      return {
        label: reasonLabel(diagnostic.issues[0]!.reason_code),
        secondary: '存在独立步骤问题',
        tone: 'warning',
      };
    if (
      ['failed', 'partial_success', 'interrupted', 'request_unknown', 'attention_required'].includes(
        String(task.status),
      )
    )
      return { label: '失败原因未记录', tone: 'warning' };
    return null;
  }
  return {
    label: reasonLabel(diagnostic.primary.reason_code),
    secondary: [diagnosticCategoryLabels[diagnostic.primary.category], ...diagnosticFacts(diagnostic)]
      .filter(Boolean)
      .join(' · '),
    tone: diagnostic.primary.category === 'diagnostics' ? 'warning' : 'danger',
  };
}
