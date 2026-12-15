import type { FacetOption } from '../../api/tasks';
import { label, labels, teamTaskTypeLabels } from './presentation';

const categories = [
  {
    key: 'registration',
    label: '注册与补全',
    types: ['registration', 'registration_resume', 'account_completion', 'account_setup_retry'],
  },
  {
    key: 'security',
    label: '账号安全',
    types: [
      'password_setup',
      'password_change',
      'password_reset_required',
      'twofa_setup',
      'twofa_change',
      'twofa_retry',
      'email_change',
    ],
  },
  { key: 'inspection', label: '账号检测', types: ['live_check', 'token_refresh'] },
  { key: 'commerce', label: '套餐与店铺', types: ['plan_check', 'sales_sync'] },
  {
    key: 'platform',
    label: 'Codex 与平台同步',
    types: [
      'codex_retry',
      'codex_token_refresh',
      'sub2api_sync',
      'sub2api_manual_upload',
      'sub2api_scan',
      'c2a_session_reimport',
      'c2a_scan',
    ],
  },
  { key: 'team', label: 'Team 管理', types: Object.keys(teamTaskTypeLabels) },
  {
    key: 'system',
    label: '批量与系统',
    types: ['bulk_mutation', 'task_terminate_bulk', 'bulk_terminate', 'sentinel_maintenance_check'],
  },
];

export function taskTypeLabel(value: string, facetLabel?: string): string {
  const title = label('task_type', value);
  return title === value && facetLabel ? facetLabel : title;
}

export function taskTypeGroups(
  facets: readonly FacetOption[],
  selected: readonly string[] = [],
  search = '',
) {
  const byValue = new Map(facets.map((option) => [option.value, option]));
  const available = new Set([
    ...Object.keys(labels.task_type),
    ...Object.keys(teamTaskTypeLabels),
    ...byValue.keys(),
    ...selected,
  ]);
  available.delete('');
  const query = search.trim().toLowerCase();
  const known = new Set(categories.flatMap((category) => category.types));
  const other = {
    key: 'other',
    label: '其他类型',
    types: [...available].filter((value) => !known.has(value)),
  };
  return [...categories, other]
    .map(({ key, label, types }) => {
      const options = types
        .filter((value) => available.has(value))
        .map((value) => {
          const facet = byValue.get(value);
          return { value, label: taskTypeLabel(value, facet?.label), count: facet?.count };
        })
        .filter((option) => `${label} ${option.label} ${option.value}`.toLowerCase().includes(query));
      return { key, label, options };
    })
    .filter((group) => group.options.length);
}
