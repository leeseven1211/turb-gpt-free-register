import { shallowRef } from 'vue';

export interface DiagnosticLabelCatalog {
  fallback: string;
  categoryLabels: Record<string, string>;
  reasonLabels: Record<string, string>;
  aliases: Record<string, string>;
  operationLabels: Record<string, string>;
}

const loadedCatalog = shallowRef<DiagnosticLabelCatalog | null>(null);
let inflight: Promise<DiagnosticLabelCatalog> | null = null;

export function getDiagnosticLabels(): DiagnosticLabelCatalog | null {
  return loadedCatalog.value;
}

export function ensureDiagnosticLabels(): Promise<DiagnosticLabelCatalog> {
  if (loadedCatalog.value) return Promise.resolve(loadedCatalog.value);
  if (!inflight) {
    inflight = import('../generated/task-diagnostic-labels.json')
      .then((mod) => {
        const catalog = (mod.default ?? mod) as DiagnosticLabelCatalog;
        loadedCatalog.value = catalog;
        return catalog;
      })
      .catch((error) => {
        inflight = null;
        throw error;
      });
  }
  return inflight;
}

export function seedDiagnosticLabelsForTests(catalog: DiagnosticLabelCatalog): void {
  loadedCatalog.value = catalog;
}

export function resetDiagnosticLabelsForTests(): void {
  loadedCatalog.value = null;
  inflight = null;
}
