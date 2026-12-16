import { useColumnWidths } from '../../shared/useColumnWidths';
import { accountColumnWeights, accountColumnWidths } from './presentation';

const storageKey = 'gpt_console_table_widths_accounts';
const totalStorageKey = 'gpt_console_table_total_accounts';
const versionKey = 'gpt_console_accounts_columns_v2';
const version = '3';

function migrateSavedWidths() {
  const saved = JSON.parse(localStorage.getItem(storageKey) || 'null');
  if (!Array.isArray(saved) || ![15, 16].includes(saved.length)) return;
  const layout = localStorage.getItem(versionKey);
  if (layout === version) return;
  const needsDriver = saved.length === 15;

  const storedTotal = Number(localStorage.getItem(totalStorageKey));
  const total = Number.isFinite(storedTotal) && storedTotal > 0 ? storedTotal : needsDriver ? 1396 : 1500;
  const weights = saved.map((value) => Math.max(0, Number(value) || 0));
  const sum = weights.reduce((a, b) => a + b, 0);
  const pixels = weights.map((value) => (sum > 0 ? (value / sum) * total : 0));
  const last = pixels.length - 1;
  const action = pixels[last];
  const defaultAction = accountColumnWeights.at(-1)!;
  // 旧布局曾把前一列缩小的空间转给操作列。新版用户主动拖宽的结果要保留。
  const transferred = layout === '1' && action > defaultAction;
  const blank = action > defaultAction * 2 && action > total * 0.2;
  if (layout !== '2' && (transferred || blank)) pixels[last] = defaultAction;
  if (needsDriver) pixels.splice(4, 0, accountColumnWeights[4]);
  // 先补齐旧版缺少的注册驱动列，再移除原第 13 列，保留其余列的像素宽度。
  pixels.splice(12, 1);
  const newTotal = Number(pixels.reduce((a, b) => a + b, 0).toFixed(4));
  if (!newTotal) return;
  const ratios = pixels.map((value) => Number((value / newTotal).toFixed(8)));
  localStorage.setItem(storageKey, JSON.stringify(ratios));
  localStorage.setItem(totalStorageKey, String(newTotal));
  localStorage.setItem(versionKey, version);
}

export function useAccountColumnWidths() {
  try {
    migrateSavedWidths();
  } catch {
    /* 无法读取旧布局时，按通用列宽规则回退。 */
  }
  return useColumnWidths({
    defaults: accountColumnWidths,
    storageKey,
    totalStorageKey,
    min: 28,
    max: 20000,
    ratioPrecision: 8,
    totalPrecision: 4,
    onPersist: () => localStorage.setItem(versionKey, version),
    onReset: () => localStorage.removeItem(versionKey),
  });
}
