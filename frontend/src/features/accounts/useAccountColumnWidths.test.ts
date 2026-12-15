import {effectScope} from 'vue';
import {afterEach, expect, it} from 'vitest';
import {useAccountColumnWidths} from './useAccountColumnWidths';

const widths = 'gpt_console_table_widths_accounts';
const total = 'gpt_console_table_total_accounts';
const version = 'gpt_console_accounts_columns_v2';

function readWidths() {
  const scope = effectScope();
  try {
    return scope.run(() => useAccountColumnWidths().widths.value)!;
  } finally {
    scope.stop();
  }
}
afterEach(() => localStorage.clear());

it('插入注册驱动列时保留其他列的像素宽度，反复挂载不再次迁移', () => {
  localStorage.setItem(widths, JSON.stringify([...Array(14).fill(90), 136]));
  const result = readWidths();
  expect(result).toHaveLength(16);
  expect(result[4]).toBeCloseTo(104);
  expect(result[5]).toBeCloseTo(90);
  expect(result[15]).toBeCloseTo(136);
  expect(localStorage.getItem(total)).toBe('1500');
  expect(localStorage.getItem(version)).toBe('2');
  expect(readWidths()).toEqual(result);
});

it.each([['1', 180], [null, 500]] as const)('修复旧版转移至末列的多余宽度 %s', (layout, last) => {
  if (layout) localStorage.setItem(version, layout);
  localStorage.setItem(widths, JSON.stringify([...Array(15).fill(80), last]));
  localStorage.setItem(total, String(1200 + last));
  const result = readWidths();
  expect(result[0]).toBeCloseTo(80);
  expect(result[15]).toBeCloseTo(108);
  expect(localStorage.getItem(total)).toBe('1308');
});

it('新版主动拖宽末列仍生效，无效存储回退默认值', () => {
  localStorage.setItem(version, '2');
  localStorage.setItem(widths, JSON.stringify([...Array(15).fill(80), 500]));
  localStorage.setItem(total, '1700');
  expect(readWidths()[15]).toBeCloseTo(500);
  localStorage.setItem(widths, '{');
  expect(readWidths().reduce((a, b) => a + b, 0)).toBeCloseTo(1500);
});
