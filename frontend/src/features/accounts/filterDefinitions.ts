import type { DeepReadonly } from 'vue';
import metadata from '../../generated/account-filter-metadata.json';
import type { AccountQuerySpec } from './queryAdapter';
import {
  dynamicPromotionPattern,
  facetRows,
  promotionFallbackLabel,
  promotionOptionGroups,
  type AccountFacetLabel,
  type AccountFacetOption,
  type AccountFacetOptionGroup,
  type FacetCollection,
} from './promotionFilterFacets';

export type { AccountFacetLabel, AccountFacetOption, AccountFacetOptionGroup } from './promotionFilterFacets';

type QueryFilterKey = keyof typeof metadata.fields;
export type AccountFilterKey = QueryFilterKey | 'plan' | 'date';
export type AccountFilterField = Exclude<AccountFilterKey, 'date'> | 'date_from' | 'date_to';
export interface AccountColumn {
  key: AccountFilterKey;
  label: string;
  kind: 'text' | 'enum' | 'date-range';
  group?: string;
  placeholder?: string;
  order?: readonly string[];
}

function filterColumn(
  key: QueryFilterKey,
  presentation?: Partial<Pick<AccountColumn, 'label' | 'placeholder'>>,
): AccountColumn {
  const field = metadata.fields[key];
  const definition =
    field.type === 'text'
      ? { kind: 'text' as const }
      : { kind: 'enum' as const, group: field.group, order: field.order };
  return { key, label: field.label, ...definition, ...presentation };
}

// 列顺序、输入提示和页面专用标题由现代界面维护。
export const accountFilters: readonly AccountColumn[] = [
  filterColumn('id', { label: 'ID', placeholder: '#' }),
  filterColumn('email', { placeholder: '邮箱或姓名' }),
  filterColumn('source'),
  filterColumn('registration_driver'),
  filterColumn('token'),
  filterColumn('account_status'),
  filterColumn('password', { label: '账号密码' }),
  { key: 'plan', label: '套餐', kind: 'enum', group: 'plan' },
  filterColumn('quota'),
  filterColumn('promotion'),
  filterColumn('totp'),
  filterColumn('codex'),
  { key: 'date', label: '创建 / 更新', kind: 'date-range' },
  filterColumn('email_status'),
];

const facetLabels: Readonly<Record<string, Readonly<Record<string, string>>>> = Object.fromEntries(
  Object.values(metadata.fields).map((field) => [field.group, field.labels]),
);

function optionLabel(label: AccountFacetLabel, group: string, value: string): string {
  const custom = label(group, value);
  if (custom && custom !== value) return custom;
  const labels = facetLabels[group];
  return labels && Object.hasOwn(labels, value) ? labels[value]! : value;
}

export function selectedValues(
  query: DeepReadonly<AccountQuerySpec>,
  key: AccountFilterKey,
): readonly string[] {
  if (key === 'plan') return query.plan;
  if (key === 'id' || key === 'email' || key === 'date') return [];
  return query.filters[key] || [];
}

export function textValue(query: DeepReadonly<AccountQuerySpec>, key: AccountFilterField): string {
  if (key === 'date_from' || key === 'date_to') return query[key];
  if (key === 'id' || key === 'email') return query.filters[key];
  return '';
}

export function columnActive(query: DeepReadonly<AccountQuerySpec>, column: AccountColumn): boolean {
  if (column.kind === 'date-range') return !!(query.date_from || query.date_to);
  if (column.kind === 'text') return !!textValue(query, column.key as AccountFilterField);
  return selectedValues(query, column.key).length > 0;
}

export function facetOptionGroups(
  query: DeepReadonly<AccountQuerySpec>,
  facets: FacetCollection,
  column: AccountColumn,
  label: AccountFacetLabel,
): AccountFacetOptionGroup[] {
  const selected = selectedValues(query, column.key);
  if (column.key === 'promotion') {
    return promotionOptionGroups(selected, facets, (group, value) => optionLabel(label, group, value));
  }
  const source = column.kind === 'enum' ? facetRows(facets, column.key) : [];
  const values = source
    .filter((item) => item.value && (Number(item.count || 0) > 0 || selected.includes(item.value)))
    .map((item) => ({ ...item }));
  for (const value of selected)
    if (!values.some((item) => item.value === value)) values.push({ value, count: 0 });
  const order = column.order || [];
  values.sort((a, b) => {
    const left = order.indexOf(a.value),
      right = order.indexOf(b.value);
    return (left < 0 ? order.length : left) - (right < 0 ? order.length : right);
  });
  const group = column.group || column.key;
  return values.length
    ? [
        {
          key: group,
          label: '',
          options: values.map((item) => ({
            ...item,
            label: item.label || optionLabel(label, group, item.value),
          })),
        },
      ]
    : [];
}

export function facetOptions(
  query: DeepReadonly<AccountQuerySpec>,
  facets: FacetCollection,
  column: AccountColumn,
  label: AccountFacetLabel,
): AccountFacetOption[] {
  return facetOptionGroups(query, facets, column, label).flatMap((group) => group.options);
}

export function filterChips(
  query: DeepReadonly<AccountQuerySpec>,
  label: AccountFacetLabel,
  facets?: FacetCollection,
) {
  return accountFilters.flatMap((column) => {
    let value: string;
    if (column.kind === 'date-range')
      value =
        query.date_from && query.date_to
          ? `${query.date_from} 至 ${query.date_to}`
          : query.date_from
            ? `自 ${query.date_from}`
            : query.date_to
              ? `截至 ${query.date_to}`
              : '';
    else if (column.kind === 'text') value = textValue(query, column.key as AccountFilterField);
    else
      value = selectedValues(query, column.key)
        .map((itemValue) => {
          const itemMeta = facets && facetRows(facets, column.key).find((item) => item.value === itemValue);
          if (itemMeta?.label) return itemMeta.label;
          if (column.key === 'promotion' && dynamicPromotionPattern.test(itemValue))
            return promotionFallbackLabel(itemValue, true);
          return optionLabel(label, column.group || column.key, itemValue);
        })
        .join('、');
    const text = `${column.label}：${value}`;
    return value
      ? [{ key: column.key, label: text, title: text, removeLabel: `清除${column.label}筛选` }]
      : [];
  });
}
