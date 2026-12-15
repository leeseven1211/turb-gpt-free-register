import { describe, expect, it } from 'vitest';
import { legacyFacetLabel } from '../../../tests/support/shared/legacyAccountScriptsTestSupport';
import { accountFilters, facetOptions, filterChips } from './filterDefinitions';
import { accountColumns } from './presentation';
import { realAdapter } from '../../../tests/support/accounts/uiTestSupport';

describe('额度列筛选', () => {
  it('额度列提供动态窗口组合，保留零命中的已选条件与可读摘要', () => {
    const adapter = realAdapter();
    const query = adapter.normalize({ filters: { quota: ['five_hour+daily', 'daily'] } });
    const column = accountFilters.find((column) => column.key === ('quota' as string));
    expect(accountColumns.find((column) => column.key === 'quota')?.filter).toBe('quota');
    expect(column).toBeDefined();
    const facets = {
      quota: [
        { value: 'five_hour+daily', count: 2 },
        { value: 'failed', count: 1 },
      ],
    };
    const label = legacyFacetLabel();
    const options = facetOptions(query, facets as never, column!, label);
    expect(options).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ value: 'five_hour+daily', count: 2, label: '5H + DAY' }),
        expect.objectContaining({ value: 'daily', count: 0, label: 'DAY' }),
        expect.objectContaining({ value: 'failed', count: 1, label: '查询失败' }),
      ]),
    );
    expect(filterChips(query, label, facets as never)).toContainEqual(
      expect.objectContaining({ key: 'quota', label: '额度：DAY、5H + DAY' }),
    );
  });

  it('URL、跨页查询和批量范围保留同一额度多选', () => {
    const adapter = realAdapter();
    const query = adapter.fromLegacy('archived=all&quota=daily%2Cfive_hour%2Bdaily');
    expect((query.filters as unknown as { quota: string[] }).quota).toEqual(['daily', 'five_hour+daily']);
    expect(adapter.toLegacy(query, { page: 2 }).get('quota')).toBe('daily,five_hour+daily');
    expect(JSON.parse(JSON.stringify(adapter.normalize(query))).filters.quota).toEqual([
      'daily',
      'five_hour+daily',
    ]);
  });

  it('窗口与空窗口状态使用和额度单元格一致的标签', () => {
    const label = legacyFacetLabel();
    for (const [value, expected] of Object.entries({
      'five_hour+weekly': '5H + WEEKLY',
      monthly: 'MONTH',
      custom: 'CUSTOM',
      other: '其他额度窗口',
      pending: '查询中',
      failed: '查询失败',
      empty: '未返回窗口',
      unqueried: '未查询',
    }))
      expect(label('quota', value)).toBe(expected);
  });
});
