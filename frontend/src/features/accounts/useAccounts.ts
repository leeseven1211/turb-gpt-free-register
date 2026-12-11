import {computed, nextTick, onScopeDispose, readonly, ref, shallowRef} from 'vue';
import {ApiError, isAbort} from '../../api/client';
import type {AccountFacets, AccountQueueSettings, AccountRow, AccountSearchTerm, AccountsReadApi} from '../../api/accounts';
import {accountQuerySignature} from '../../api/accounts/query';
import type {AccountListView, AccountQueryAdapter, AccountQuerySpec} from './queryAdapter';

import { copy, type AccountViewRow } from './accountListModel';
import { useAccountSelection } from './useAccountSelection';
import { useAccountPlanDetails } from './useAccountPlanDetails';
export type { AccountViewRow, AccountSelectionSnapshot, AccountPlanDetailsSnapshot, AccountActionContext } from './accountListModel';

const FACET_TTL_MS = 30_000;
const facetKeys = ['source', 'registration_driver', 'token', 'password', 'plan', 'quota', 'promotion', 'totp',
  'risk', 'codex', 'account_status', 'email_status'] as const;

function mailRisk(row: Pick<AccountViewRow, 'deactivation_mail_detected' | 'deactivation_mail_scan_status'>) {
  // 与服务端风险分面的历史布尔值和分类顺序一致。
  if (['true', '1', 'yes'].includes(String(row.deactivation_mail_detected).toLowerCase())) return 'detected';
  return row.deactivation_mail_scan_status === 'success' ? 'clear' : 'pending';
}

/** One owner for the committed query, current page, cross-page selection and detail reads. */
export function useAccounts(adapter: AccountQueryAdapter, api: AccountsReadApi) {
  const query = shallowRef(adapter.normalize());
  const items = shallowRef<AccountViewRow[]>([]), facets = shallowRef<AccountFacets>({});
  const searchTerms = shallowRef<AccountSearchTerm[]>([]), queue = shallowRef<AccountQueueSettings | null>(null);
  const total = ref(0), page = ref(1), size = ref(20), loading = ref(false), polling = ref(false);
  const visible = ref(false), error = ref(''), invalidSearch = ref(false), draftSearch = ref('');
  const renderedSignature = ref('');
  const pages = computed(() => Math.max(1, Math.ceil(total.value / size.value)));
  const signature = computed(() => accountQuerySignature(adapter, query.value, {page: page.value, pageSize: size.value}));
  const stale = computed(() => renderedSignature.value !== signature.value);
  let epoch = 0, refreshTicket = 0, disposed = false, composing = false;
  let listController: AbortController | undefined, statusController: AbortController | undefined;
  let pollTimer: ReturnType<typeof setTimeout> | undefined, searchTimer: ReturnType<typeof setTimeout> | undefined;
  let refreshTimer: ReturnType<typeof setTimeout> | undefined, statusRevision = '', invalidQuery: string | undefined;
  let facetSnapshot: {
    filter: string;
    readAt: number;
    mailRiskById: Map<string, ReturnType<typeof mailRisk>>;
    mailRiskDirty: boolean;
  } | undefined;
  const documentVisible = () => typeof document === 'undefined' || !document.hidden;
  const canRead = () => !disposed && visible.value && documentVisible();
  const current = (generation: number, key: string) => generation === epoch && key === signature.value && canRead();

  const selection = useAccountSelection({query, items, stale, invalidSearch, isDisposed: () => disposed});
  const {
    selected, selectedEmails, pageSelected, pageIndeterminate, clearSelection, toggle, togglePage,
    removeAcknowledgedSelection, getAccountSelectionSnapshot, getActionContext, getRowSnapshot,
  } = selection;
  const {
    pruneDetails, cancelDetails, acceptFullRow, applyStatus, hideConsumers, disposeDetails,
    openPlanDetailsConsumer, loadPlanDetails,
  } = useAccountPlanDetails(api, items, canRead);

  function invalidate() {
    ++epoch; ++refreshTicket;
    listController?.abort(); statusController?.abort(); listController = statusController = undefined;
    clearTimeout(pollTimer); clearTimeout(refreshTimer); pollTimer = refreshTimer = undefined;
    loading.value = polling.value = false;
  }
  function schedulePoll() {
    clearTimeout(pollTimer); pollTimer = undefined;
    if (canRead() && invalidQuery !== query.value.q) pollTimer = setTimeout(() => { void pollStatuses(); }, 5000);
  }
  function keepSelectedFacets(incoming: AccountFacets): AccountFacets {
    const result = copy(incoming);
    for (const key of facetKeys) {
      const chosen = key === 'plan' ? query.value.plan : query.value.filters[key]||[];
      if (!chosen.length) continue;
      const entries = result[key] ?? [];
      result[key] = [...entries, ...chosen.filter(value => !entries.some(item => item.value === value))
        .map(value => ({value, count: 0}))];
    }
    return result;
  }
  function acceptFullRows(rows: AccountRow[]) {
    items.value = copy(rows);
    for (const row of items.value) {
      const id = String(row.id);
      // 复用分面的分页读取只记录新见到的账号，保留本轮分面已有的分类基线。
      if (facetSnapshot && !facetSnapshot.mailRiskById.has(id)) facetSnapshot.mailRiskById.set(id, mailRisk(row));
      acceptFullRow(row);
    }
    pruneDetails();
  }
  async function readPage(reuseFacets: boolean): Promise<void> {
    invalidate();
    if (!canRead()) return;
    const generation = epoch, controller = new AbortController();
    const filter = accountQuerySignature(adapter, query.value);
    const includeFacets = !reuseFacets || facetSnapshot?.filter !== filter
      || facetSnapshot.mailRiskDirty || Date.now() - facetSnapshot.readAt >= FACET_TTL_MS;
    let freshFacets: {values: AccountFacets; readAt: number} | undefined;
    listController = controller; loading.value = true;
    try {
      for (let correction = 0; correction < 2; correction++) {
        const key = signature.value, spec = copy(query.value), requestedPage = page.value, requestedSize = size.value;
        const needsFacets = includeFacets && !freshFacets;
        const result = await api.list(spec, requestedPage, requestedSize, controller.signal, {includeFacets: needsFacets});
        if (!current(generation, key)) return;
        if (needsFacets) freshFacets = {values: result.facets, readAt: Date.now()};
        const lastPage = Math.max(1, Math.ceil(result.total / requestedSize));
        if (requestedPage > lastPage) {
          page.value = lastPage;
          if (!correction) continue;
          error.value = '列表范围已变化，请刷新后重试';
          return;
        }
        if (freshFacets) {
          facets.value = keepSelectedFacets(freshFacets.values);
          facetSnapshot = {filter, readAt: freshFacets.readAt, mailRiskById: new Map(), mailRiskDirty: false};
        }
        acceptFullRows(result.items);
        total.value = result.total; searchTerms.value = copy(result.search_terms);
        renderedSignature.value = key; statusRevision = ''; error.value = ''; invalidSearch.value = false; invalidQuery = undefined;
        return;
      }
    } catch (cause) {
      if (generation !== epoch || !canRead() || isAbort(cause)) return;
      error.value = cause instanceof Error ? cause.message : '加载账号失败';
      if (cause instanceof ApiError && cause.code === 'account_search_invalid') {
        invalidQuery = query.value.q; invalidSearch.value = true;
        facetSnapshot = undefined;
        items.value = []; total.value = 0; searchTerms.value = []; facets.value = {};
        pruneDetails();
      }
    } finally {
      if (generation === epoch) { loading.value = false; listController = undefined; schedulePoll(); }
    }
  }
  function refresh(): Promise<void> { return readPage(false); }
  // 仅当本轮已确认当前页状态时返回 true，供动作在读取后判断扫描结果。
  async function pollStatuses(): Promise<boolean> {
    clearTimeout(pollTimer); pollTimer = undefined;
    if (!canRead() || loading.value || polling.value || stale.value || invalidQuery === query.value.q) { schedulePoll(); return false; }
    const generation = epoch, key = signature.value, controller = new AbortController();
    statusController = controller; polling.value = true;
    try {
      const result = await api.statuses(copy(query.value), page.value, size.value, controller.signal);
      if (!current(generation, key)) return false;
      const byId = new Map(items.value.map(row => [String(row.id), row]));
      if (result.total !== total.value || result.items.length !== items.value.length
        || result.items.some((row,index) => String(row.id) !== String(items.value[index]?.id))
        || new Set(result.items.map(row => row.id)).size !== result.items.length) {
        await refresh(); return false;
      }
      queue.value = copy(result.queue);
      const active = (value: unknown) => value === 'queued' || value === 'running';
      let needsReload = false;
      if (statusRevision !== result.revision) {
        items.value = result.items.map(incoming => {
          const row = byId.get(String(incoming.id))!;
          if (active(row.plan_check_status) && !active(incoming.plan_check_status)) needsReload = true;
          return applyStatus(row, incoming, result.status_fields);
        });
        statusRevision = result.revision;
      }
      if (!current(generation, key)) return false;
      const cachedFacets = facetSnapshot;
      // 终态分类变化后，行先显示已确认的状态，分面单独补读并允许相同 revision 重试。
      if (cachedFacets && result.status_fields.includes('deactivation_mail_scan_status')
        && result.status_fields.includes('deactivation_mail_detected')
        && result.items.some(row => !active(row.deactivation_mail_scan_status)
          && cachedFacets.mailRiskById.get(String(row.id)) !== mailRisk(row))) cachedFacets.mailRiskDirty = true;
      if (needsReload) { await refresh(); return false; }
      if (cachedFacets?.mailRiskDirty) void refresh();
      return true;
    } catch (cause) {
      if (current(generation, key) && cause instanceof ApiError && cause.code === 'account_search_invalid') {
        invalidQuery = query.value.q; invalidSearch.value = true; error.value = cause instanceof Error ? cause.message : '筛选语法无效';
        facetSnapshot = undefined;
        items.value = []; total.value = 0; facets.value = {}; searchTerms.value = []; pruneDetails();
      }
      // 普通轮询失败时保留现有列表。
      return false;
    } finally {
      if (generation === epoch) { polling.value = false; statusController = undefined; schedulePoll(); }
    }
  }
  function requestRefresh(delay = 0, reuseFacets = false) {
    // Invalidate immediately, but read only the final synchronous page/size state.
    invalidate();
    if (!canRead()) return;
    const ticket = refreshTicket;
    const execute = () => {
      if (ticket === refreshTicket && canRead()) void readPage(reuseFacets);
    };
    if (delay) refreshTimer = setTimeout(execute, delay);
    else void nextTick(execute);
  }
  function commitQuery(raw: object, delay = 0) {
    if (disposed) return;
    const next = adapter.normalize(raw);
    clearTimeout(searchTimer); searchTimer = undefined;
    const sameFilters = accountQuerySignature(adapter, next) === accountQuerySignature(adapter, query.value);
    if (sameFilters && next.limit === query.value.limit) {
      draftSearch.value = next.q; return;
    }
    query.value = copy(next); draftSearch.value = next.q; page.value = 1; clearSelection();
    invalidSearch.value = false; error.value = ''; invalidQuery = undefined;
    requestRefresh(delay);
  }
  function updateQuery(patch: Partial<AccountQuerySpec>, delay = 0) { commitQuery({...copy(query.value), ...copy(patch)}, delay); }
  function updateFilters(patch: Partial<AccountQuerySpec['filters']>, delay = 0) {
    updateQuery({filters: {...copy(query.value.filters), ...copy(patch)}}, delay);
  }
  function setArchived(value: boolean) { setViewScope(value ? 'archived' : 'active'); }
  function setViewScope(view: AccountListView) {
    const scope = adapter.viewScope(view);
    const switchingPlus = (scope.plus_scope === 'plus') !== (query.value.plus_scope === 'plus');
    updateQuery(switchingPlus ? {...scope, plan: []} : scope);
  }
  function resetFilters() {
    const {archived, team_scope, plus_scope} = query.value;
    commitQuery(adapter.normalize({archived, team_scope, plus_scope}));
  }
  function setPage(value: number) {
    if (disposed || !Number.isFinite(value)) return;
    const next = Math.min(pages.value, Math.max(1, Math.floor(value)));
    if (next !== page.value) { page.value = next; requestRefresh(0, true); }
  }
  function setSize(value: number) {
    if (disposed || !Number.isFinite(value) || value < 1) return;
    const next = Math.min(500, Math.floor(value));
    if (next !== size.value) { size.value = next; page.value = 1; requestRefresh(0, true); }
  }
  function setSearchDraft(value: string) {
    draftSearch.value = value; clearTimeout(searchTimer); searchTimer = undefined;
    if (!composing && !disposed) searchTimer = setTimeout(() => { updateQuery({q: draftSearch.value}); }, 250);
  }
  function compositionStart() { composing = true; clearTimeout(searchTimer); searchTimer = undefined; }
  function compositionEnd(value: string) { composing = false; setSearchDraft(value); }
  function submitSearch() { if (!composing) { clearTimeout(searchTimer); updateQuery({q: draftSearch.value}); } }
  function clearSearch() { composing = false; clearTimeout(searchTimer); updateQuery({q: ''}); }
  function removeSearchTerm(term: AccountSearchTerm) { updateQuery({q: term.query_without}); }
  function setVisible(value: boolean) {
    if (disposed || value === visible.value) return;
    visible.value = value;
    if (value) requestRefresh();
    else { invalidate(); hideConsumers(); }
  }
  function visibilityChanged() {
    if (!documentVisible()) { invalidate(); cancelDetails(); }
    else if (visible.value) requestRefresh();
  }
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', visibilityChanged);
  onScopeDispose(() => {
    disposed = true; invalidate(); clearTimeout(searchTimer); disposeDetails();
    if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', visibilityChanged);
  });
  return {query: readonly(query), items: readonly(items), facets: readonly(facets), searchTerms: readonly(searchTerms),
    queue: readonly(queue), total: readonly(total), page: readonly(page), size: readonly(size), pages,
    selected: readonly(selected), selectedEmails: readonly(selectedEmails), loading: readonly(loading), polling: readonly(polling),
    visible: readonly(visible), error: readonly(error), invalidSearch: readonly(invalidSearch), draftSearch: readonly(draftSearch),
    renderedSignature: readonly(renderedSignature), signature, stale, pageSelected, pageIndeterminate,
    refresh, pollStatuses, setVisible, setPage, setSize, setArchived, setViewScope, commitQuery, updateQuery, updateFilters, resetFilters,
    setSearchDraft, compositionStart, compositionEnd, submitSearch, clearSearch, removeSearchTerm,
    toggle, togglePage, clearSelection, removeAcknowledgedSelection, getAccountSelectionSnapshot, getActionContext,
    getRowSnapshot, openPlanDetailsConsumer, loadPlanDetails};
}
