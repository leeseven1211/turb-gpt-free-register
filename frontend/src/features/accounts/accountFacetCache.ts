import type { AccountFacets } from '../../api/accounts';
import { copy } from './accountListModel';
import type { AccountQuerySpec } from './queryAdapter';

const FACET_TTL_MS = 30_000;
const facetKeys = [
  'source',
  'registration_driver',
  'token',
  'password',
  'plan',
  'quota',
  'promotion',
  'totp',
  'codex',
  'account_status',
  'email_status',
] as const;

export function keepSelectedFacets(query: AccountQuerySpec, incoming: AccountFacets): AccountFacets {
  const result = copy(incoming);
  for (const key of facetKeys) {
    const chosen = key === 'plan' ? query.plan : query.filters[key] || [];
    if (!chosen.length) continue;
    const entries = result[key] ?? [];
    result[key] = [
      ...entries,
      ...chosen
        .filter((value) => !entries.some((item) => item.value === value))
        .map((value) => ({ value, count: 0 })),
    ];
  }
  return result;
}

export function createAccountFacetCache() {
  let snapshot: { filter: string; readAt: number } | undefined;

  return {
    shouldFetch(reuseFacets: boolean, filter: string) {
      return !reuseFacets || snapshot?.filter !== filter || Date.now() - snapshot.readAt >= FACET_TTL_MS;
    },
    commit(filter: string, readAt: number) {
      snapshot = { filter, readAt };
    },
    reset() {
      snapshot = undefined;
    },
  };
}
