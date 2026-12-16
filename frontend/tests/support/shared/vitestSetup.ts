import { afterEach } from 'vitest';
import diagnosticCatalog from '../../../src/generated/task-diagnostic-labels.json';
import { seedDiagnosticLabelsForTests } from '../../../src/shared/diagnosticLabels';
import { resetToastStoreForTests } from '../../../src/shared/toastStore';

seedDiagnosticLabelsForTests(diagnosticCatalog);

afterEach(() => {
  resetToastStoreForTests();
});
