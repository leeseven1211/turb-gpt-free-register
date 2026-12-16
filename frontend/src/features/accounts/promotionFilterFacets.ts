import type { DeepReadonly } from 'vue';
import type { AccountFacets } from '../../api/accounts';
import metadata from '../../generated/account-filter-metadata.json';

export type AccountFacetLabel = (group: string, value: string) => string;
export interface AccountFacetOption {
  value: string;
  count?: number | null;
  label?: string;
  group?: string;
}
export interface AccountFacetOptionGroup {
  key: string;
  label: string;
  options: AccountFacetOption[];
}
export type FacetCollection =
  DeepReadonly<AccountFacets> | Readonly<Record<string, readonly AccountFacetOption[] | undefined>>;

const promotionGroups: Readonly<Record<string, string>> = {
  team: 'Team',
  plus: 'Plus',
  go: 'Go',
  status: '状态',
  legacy: '兼容条件',
};
const promotionGroupOrder = ['team', 'plus', 'go', 'status', 'legacy'] as const;
const promotionStatusOrder = metadata.promotion.status_order;
const legacyPromotionValues = new Set(metadata.promotion.legacy_values);
const promotionStatusValues = new Set(promotionStatusOrder);
export const dynamicPromotionPattern = new RegExp(metadata.promotion.pattern, 'i');

export function facetRows(facets: FacetCollection, key: string): readonly AccountFacetOption[] {
  const rows = (facets as Readonly<Record<string, unknown>>)[key];
  return Array.isArray(rows) ? (rows as readonly AccountFacetOption[]) : [];
}

function promotionGroup(value: string, group?: string, labelText = ''): string {
  if (group && Object.hasOwn(promotionGroups, group)) return group;
  if (promotionStatusValues.has(value)) return 'status';
  if (dynamicPromotionPattern.test(value)) {
    const normalized = labelText.toLowerCase();
    if (/^team(?:\s|·|：|:)/.test(normalized)) return 'team';
    if (/^plus(?:\s|·|：|:)/.test(normalized)) return 'plus';
    if (/^go(?:\s|·|：|:)/.test(normalized)) return 'go';
  }
  return 'legacy';
}

export function promotionFallbackLabel(value: string, selected = false): string {
  return dynamicPromotionPattern.test(value)
    ? selected
      ? '已选优惠（信息暂不可用）'
      : '优惠信息暂不可用'
    : value;
}

function promotionText(
  value: AccountFacetOption,
  resolveLabel: (group: string, value: string) => string,
  selected = false,
): string {
  const raw = String(value.value);
  if (value.label) return String(value.label);
  if (dynamicPromotionPattern.test(raw)) return promotionFallbackLabel(raw, selected);
  return resolveLabel('promotion', raw);
}

function promotionSortKey(
  option: AccountFacetOption,
  index: number,
): [number, number, number, string, number] {
  const text = String(option.label || '').toLowerCase();
  const free = /免费|free(?:\s+trial)?/.test(text);
  const half = /半价|五折|half[\s-]*price|50\s*%/.test(text);
  const percentageText = text.match(/(\d+(?:\.\d+)?)\s*%/);
  const percentage = percentageText ? Number(percentageText[1]) : half ? 50 : free ? 100 : null;
  const durationText = text.match(/(\d+(?:\.\d+)?)\s*(个?月|周|天|年|months?|weeks?|days?|years?)/);
  const durationValue = durationText ? Number(durationText[1]) : Number.POSITIVE_INFINITY;
  const durationUnit = durationText?.[2] || '';
  const durationDays =
    durationUnit.includes('年') || durationUnit.includes('year')
      ? durationValue * 365
      : durationUnit.includes('月') || durationUnit.includes('month')
        ? durationValue * 30
        : durationUnit.includes('周') || durationUnit.includes('week')
          ? durationValue * 7
          : durationUnit.includes('天') || durationUnit.includes('day')
            ? durationValue
            : durationValue;
  const kind = free ? 0 : percentage !== null ? 1 : 2;
  return [kind, percentage === null ? 0 : -percentage, durationDays, text, index];
}

function promotionOptions(
  selectedList: readonly string[],
  facets: FacetCollection,
  resolveLabel: (group: string, value: string) => string,
): AccountFacetOption[] {
  const selected = new Set(selectedList);
  const source = facetRows(facets, 'promotion');
  const hasDynamic = source.some((item) => dynamicPromotionPattern.test(String(item.value || '')));
  const found = new Map<string, AccountFacetOption>();
  for (const item of source) {
    const value = String(item.value || '');
    if (!value || (value !== 'all_none' && !(Number(item.count || 0) > 0) && !selected.has(value))) continue;
    const displayLabel = promotionText(item, resolveLabel, selected.has(value));
    found.set(value, {
      ...item,
      value,
      count: item.count == null ? 0 : Number(item.count),
      group: promotionGroup(value, item.group, displayLabel),
      label: displayLabel,
    });
  }
  if (!found.has('all_none')) {
    found.set('all_none', {
      value: 'all_none',
      count: 0,
      group: 'status',
      label: promotionText({ value: 'all_none' }, resolveLabel),
    });
  }
  for (const value of selected) {
    if (!found.has(value)) {
      const displayLabel = promotionText({ value }, resolveLabel, true);
      found.set(value, {
        value,
        count: 0,
        group: promotionGroup(value, undefined, displayLabel),
        label: displayLabel,
      });
    }
  }
  return [...found.values()].filter(
    (item) =>
      dynamicPromotionPattern.test(item.value) ||
      !hasDynamic ||
      selected.has(item.value) ||
      (item.group !== 'legacy' && !legacyPromotionValues.has(item.value)),
  );
}

export function promotionOptionGroups(
  selectedList: readonly string[],
  facets: FacetCollection,
  resolveLabel: (group: string, value: string) => string,
): AccountFacetOptionGroup[] {
  const groups = new Map<string, AccountFacetOption[]>();
  for (const option of promotionOptions(selectedList, facets, resolveLabel)) {
    const key = promotionGroup(option.value, option.group);
    const list = groups.get(key) || [];
    list.push({ ...option, group: key });
    groups.set(key, list);
  }
  for (const group of groups.values()) {
    const groupKey = group[0]?.group || 'legacy';
    group.sort((left, right) => {
      if (groupKey === 'status') {
        const rankLeft = promotionStatusOrder.indexOf(left.value),
          rankRight = promotionStatusOrder.indexOf(right.value);
        return (
          (rankLeft < 0 ? promotionStatusOrder.length : rankLeft) -
          (rankRight < 0 ? promotionStatusOrder.length : rankRight)
        );
      }
      if (groupKey === 'team' || groupKey === 'plus' || groupKey === 'go') {
        const leftKey = promotionSortKey(left, group.indexOf(left)),
          rightKey = promotionSortKey(right, group.indexOf(right));
        for (let index = 0; index < leftKey.length; index++) {
          if (leftKey[index] !== rightKey[index]) return leftKey[index] < rightKey[index] ? -1 : 1;
        }
      }
      return 0;
    });
  }
  return promotionGroupOrder
    .filter((key) => groups.has(key))
    .map((key) => ({ key, label: promotionGroups[key]!, options: groups.get(key)! }));
}
