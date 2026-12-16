import catalog from '../generated/task-error-labels.json';
import { ensureDiagnosticLabels, getDiagnosticLabels } from './diagnosticLabels';

/** 只消费既有结构化分类结果；目录由后端维护，不重新匹配日志文本。 */
export type ClassifiedError = Readonly<Record<string, unknown>>;
const codes: Record<string, string> = catalog.codeOverrides;
const displays: Record<string, string> = catalog.displayOverrides;
const categories: Record<string, string> = catalog.categoryLabels;
const rules = catalog.rules.map((rule) => ({ ...rule, match: new RegExp(rule.pattern) }));
const lookup = (labels: Record<string, string> | undefined, key: string) =>
  labels && Object.hasOwn(labels, key) ? labels[key] : undefined;

export function shortErrorLabel(info?: ClassifiedError | null): string {
  if (!info) return catalog.fallback;
  const diagnosticCatalog = getDiagnosticLabels();
  if (!diagnosticCatalog) void ensureDiagnosticLabels().catch(() => {});
  const reasons = diagnosticCatalog?.reasonLabels;
  const aliases = diagnosticCatalog?.aliases;
  for (const field of catalog.lookupFields) {
    const value = String(info[field] ?? '').trim();
    if (!value) continue;
    const exact = lookup(field.includes('display') ? displays : codes, value);
    if (exact) return exact;
    const canonical = lookup(aliases, value) || value;
    const diagnostic = lookup(reasons, canonical);
    if (diagnostic) return diagnostic;
    const rule = rules.find((rule) => rule.fields.includes(field) && rule.match.test(value));
    if (rule) return rule.label;
  }
  return (
    lookup(categories, String(info.category ?? '')) ||
    lookup(categories, String(info.source ?? '')) ||
    catalog.fallback
  );
}
