import { useColumnWidths } from '../../shared/useColumnWidths';
import { codexColumns } from './filterDefinitions';

const workspaceColumn = { key: 'workspace_name', label: '空间名称' } as const;
export const codexTableColumns = [codexColumns[0]!, workspaceColumn, ...codexColumns.slice(1)];

const storageKey = 'gpt_console_table_widths_codex';
const totalStorageKey = 'gpt_console_table_total_codex';
const legacyDefaults = [42, 228, 78, 98, 98, 168, 96, 134, 134, 138];
const workspaceWidth = 160;
const workspaceIndex = codexTableColumns.indexOf(workspaceColumn) + 1;

function withWorkspaceWidth(widths: number[]): number[] {
  return [...widths.slice(0, workspaceIndex), workspaceWidth, ...widths.slice(workspaceIndex)];
}

function legacyColumnWidths(): number[] | undefined {
  try {
    const ratios: unknown = JSON.parse(localStorage.getItem(storageKey) || 'null');
    if (
      !Array.isArray(ratios) ||
      ratios.length !== legacyDefaults.length ||
      !ratios.every((value) => typeof value === 'number' && Number.isFinite(value) && value > 0)
    )
      return;
    const savedTotal = Number(localStorage.getItem(totalStorageKey));
    const pixelTotal =
      Number.isFinite(savedTotal) && savedTotal > 0
        ? savedTotal
        : legacyDefaults.reduce((sum, width) => sum + width, 0);
    const ratioTotal = ratios.reduce((sum, ratio) => sum + ratio, 0);
    const pixels = ratios.map((ratio) => (ratio / ratioTotal) * pixelTotal);
    if (pixels.every((width) => Number.isFinite(width) && width > 0)) return withWorkspaceWidth(pixels);
  } catch {
    /* 本地存储不可用时使用默认列宽。 */
  }
}

export function useCodexColumnWidths() {
  const columns = useColumnWidths({
    defaults: withWorkspaceWidth(legacyDefaults),
    storageKey,
    totalStorageKey,
    min: 28,
    max: 2000,
  });
  const legacy = legacyColumnWidths();
  if (legacy) columns.widths.value = legacy;
  return columns;
}
