import type { DailyRegistrationRow, DailyRegistrationStatsState } from './contracts';

export type RangeMode = '3' | '7' | '30' | 'custom';

export const PRESENCE_KINDS = [
  { key: 'eligible', label: '有优惠', color: '#5b5ce2' },
  { key: 'none', label: '无优惠', color: '#8b95a7' },
  { key: 'unknown', label: '待确认', color: '#c9a45c' },
] as const;

export const SHARE_TICKS = [100, 75, 50, 25, 0] as const;

export interface ChartSegment {
  key: string;
  label: string;
  color: string;
  count: number;
  percent: number;
}

export interface ChartRow {
  row: DailyRegistrationRow;
  index: number;
  total: number | null;
  segments: ChartSegment[];
  share: number | null;
}

export interface ShareMarker {
  date: string;
  share: number;
  left: number;
  top: number;
}

export function knownNumber(value: unknown): number | null {
  if (value === null || value === undefined) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function displayCount(value: unknown): string {
  const parsed = knownNumber(value);
  return parsed === null ? '—' : new Intl.NumberFormat('zh-CN').format(parsed);
}

export function shareLabel(value: number | null): string {
  if (value === null) return '—';
  if (value > 0 && value < 0.01) return '<0.01%';
  return `${new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 }).format(value)}%`;
}

export function presenceCounts(values: unknown, total: number | null) {
  if (!values || typeof values !== 'object' || total === null || total < 0) return null;
  const record = values as Record<string, unknown>;
  const counts = PRESENCE_KINDS.map((kind) => knownNumber(record[kind.key]));
  if (
    counts.some((value) => value === null || value < 0) ||
    counts.reduce<number>((sum, value) => sum + (value ?? 0), 0) !== total
  )
    return null;
  return PRESENCE_KINDS.map((kind, index) => ({ ...kind, count: counts[index]! }));
}

export function buildChartRows(rows: readonly DailyRegistrationRow[]): ChartRow[] {
  return rows
    .filter((row) => {
      const total = knownNumber(row.accounts_total);
      return total !== null && total > 0;
    })
    .map((row, index) => {
      const total = knownNumber(row.accounts_total);
      const values = presenceCounts(row.promotion_presence, total);
      const segments =
        values && total !== null && total > 0
          ? values.map((item) => ({ ...item, percent: (item.count / total) * 100 }))
          : [];
      const eligible = segments.find((item) => item.key === 'eligible')?.count ?? null;
      const share = eligible !== null && total ? (eligible / total) * 100 : null;
      return { row, index, total, segments, share };
    });
}

export function computeAxisScale(chartRows: readonly ChartRow[]) {
  const maxTotal = Math.max(0, ...chartRows.map((item) => item.total ?? 0));
  const step = Math.max(1, Math.ceil(maxTotal / 4));
  return {
    axisMax: step * 4,
    axisTicks: [4, 3, 2, 1, 0].map((value) => value * step),
  };
}

export function buildShareMarkers(chartRows: readonly ChartRow[]): ShareMarker[] {
  return chartRows.flatMap((item) => {
    if (item.share === null || !chartRows.length) return [];
    return [
      {
        date: item.row.date,
        share: item.share,
        left: ((item.index + 0.5) / chartRows.length) * 100,
        top: 100 - item.share,
      },
    ];
  });
}

export function buildLineSegments(chartRows: readonly ChartRow[]): string[] {
  const groups: Array<Array<{ left: number; top: number }>> = [];
  let current: Array<{ left: number; top: number }> = [];
  for (const item of chartRows) {
    if (item.share === null || !chartRows.length) {
      if (current.length) groups.push(current);
      current = [];
      continue;
    }
    current.push({ left: ((item.index + 0.5) / chartRows.length) * 100, top: 100 - item.share });
  }
  if (current.length) groups.push(current);
  return groups
    .filter((group) => group.length > 1)
    .map((group) => group.map((point) => `${point.left},${point.top}`).join(' '));
}

export function buildActiveKinds(chartRows: readonly ChartRow[]) {
  const totals = new Map<string, number>();
  for (const item of chartRows) {
    for (const segment of item.segments)
      totals.set(segment.key, (totals.get(segment.key) || 0) + segment.count);
  }
  return PRESENCE_KINDS.filter((kind) => (totals.get(kind.key) || 0) > 0);
}

export function buildBarAria(item: ChartRow): string {
  const parts = [`${item.row.date}，账号总数 ${displayCount(item.total)}`];
  if (item.segments.length) {
    parts.push(
      ...item.segments.map(
        (segment) =>
          `${segment.label} ${displayCount(segment.count)} 个，占比 ${shareLabel(segment.percent)}`,
      ),
    );
    parts.push(`优惠占比 ${shareLabel(item.share)}`);
  } else {
    parts.push('优惠数据待查');
  }
  parts.push('点击选择日期');
  return parts.join('，');
}

export function buildDailySummary(data: DailyRegistrationStatsState['data']) {
  const value = data?.summary;
  if (!value) return null;
  const total = knownNumber(value.accounts_total);
  const values = presenceCounts(value.promotion_presence, total);
  const eligible = values?.find((item) => item.key === 'eligible')?.count ?? null;
  return { total, values, share: eligible !== null && total ? (eligible / total) * 100 : null };
}
